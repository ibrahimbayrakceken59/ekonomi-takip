"""DENEYSEL kripto piyasa uyarısı — sürüm 3 (5 Aralık 2026). DOĞRULANMIŞ İŞLEM SİNYALİ DEĞİLDİR; AL/SAT tavsiyesi değildir.
Gerçek işlem yapmaz. v2 defteri (v2_defter.csv) DEĞİŞTİRİLMEZ; v2 5 Aralık'ta durduruldu. v3 ayrı defter tutar.

Deney adı: E-CANLI-SPOT. Soru: seçicinin avantajı, kullanıcı bildirimi aldıktan sonra gerçekçi koşullarda değerlendirilebilir mi?
Bu deney K-REJIM-1b-ILERI'den (vadeli arşiv verisiyle sonradan yapılan doğrulama, E-ARSIV-VADELI) AYRIDIR; sonuçları birleştirilmez.

Veri: mumlar spot (data-api.binance.vision; vadeli uç noktalar GitHub sunucularından 451). Fonlama: önce fapi; olmazsa karar anında
günlük premium endeksi vekili (yalnız modelin fon3g değişkeni için). Kapanmış işlemin fonlaması gerçek ödeme kayıtlarından (fapi ya da
aylık arşiv yayımlanınca) AYRI sütunda hesaplanır; gelene kadar "bekliyor".
Model: config/rejim_model_v2.json katsayıları (K-REJİM-1b, dondurulmuş 26002a3; JSON'daki "canlı v2 de vadeli veri kullanır" notu yanlıştır,
ön kayıt ek notunda düzeltildi).
Düzeltmeler (GPT incelemesi): girişten önceki fiyatlar sonuca girmez; ATR yoksa hesap durur; giriş = bildirim başarıyla gönderildikten
SONRAKİ ilk 1 dk açılışı (reddedilenler için aynı karar anı); kayma çift sayılmaz; R paydası gerçek girişe göre; sanal portföy saatlik MTM;
4 s'te bir çalıştığı için aradaki saatlerin tepki sinyalleri de kaydedilir ve gecikmeleri ayrı tutulur.
Defter: data/kripto_uyari/v3_defter.csv, v3_durum.json, v3_mtm.csv
v3.2 (5 Aralık 2026 ~16 TSİ): bosluk_var ilk/son eksik mumu da yakalar (4 s denetimi beklenen son muma kadar); eksik fiyatlı açık pozisyonda MTM = NaN;
kullanıcı gecikmesinde (1/5/15 dk) yeni girişe göre stop ve tüm yol yeniden simüle edilir.
v3.1 (5 Aralık 2026 ~15:30 TSİ, commit saati esas; yeni satırlar surum="v3.1"): gerçek girişe göre nominal ve tavan kontrolü; eksik mum varsa
sonuç yazılmaz ("veri_eksik"); fonlama değişkeni sinyal anından ÖNCEKİ veriden ve referans zamanıyla kaydedilir; kullanıcı 1/5/15 dk gecikmesiyle
giriş fiyatları ve sonuçları; ara raporlarda model seçimi ile portföyün aldıkları ayrı. v3 satırları v3 kurallarıyla izlenmeye devam eder."""
import io, json, os, time, zipfile, datetime as dt, numpy as np, pandas as pd, requests
import faulthandler, sys
faulthandler.dump_traceback_later(480, repeat=True, file=sys.stderr)   # teşhis (7 Ara): 10 dk sessiz takılma iki kez oldu; 8. dakikadan itibaren yığın dökümü (davranış değişmez)
from ekotakip import bildirim
from kripto_v3 import cekirdek as K

SURUM = "v3.2.1"
SEMBOL = ["BTC", "ETH", "BNB", "SOL", "XRP", "DOGE", "ADA", "AVAX", "LINK", "LTC", "DOT", "TRX", "BCH", "NEAR", "APT", "ARB", "OP", "SUI", "FIL", "ATOM"]
SP = "https://data-api.binance.vision/api/v3"; FA = "https://fapi.binance.com/fapi/v1"
KL = "data/kripto_uyari"; os.makedirs(KL, exist_ok=True)
DEF, DUR, MTM = f"{KL}/v3_defter.csv", f"{KL}/v3_durum.json", f"{KL}/v3_mtm.csv"
M = json.load(open("config/rejim_model_v2.json"))
S = requests.Session(); SIMDI = time.time()
ARSIV = {"kapali": False}   # 7 Ara: data.binance.vision yanıt vermeyince her istek 30 sn bekliyor, 20 coin × 6 gün → 10 dk zaman aşımı.
                            # İlk zaman aşımında bu çalışma boyunca arşiv atlanır; fonlama değişkeni tanımlı "yok" yoluna düşer (z=0, kaynak "yok").


def get(url, **p):
    for _ in range(3):
        try:
            r = S.get(url, params=p, timeout=(5, 10))   # 7 Ara: aralıklı yanıtsız istekler; kısa okuma süresi + 3 deneme
            if r.status_code == 200: return r.json()
            if r.status_code == 451: return None
        except Exception:
            pass
        time.sleep(2)
    return None


def kl(sembol, aralik, adet=None, bas=None, bit=None):
    """Tamamlanmış spot mumlar → DataFrame(index t, o,h,l,c,v,qv,bv). bas/bit ile ileri sayfalama, adet ile geriye."""
    satir = []
    if bas is not None:
        t = int(bas * 1000); son = int((bit or SIMDI) * 1000)
        while t < son:
            j = get(f"{SP}/klines", symbol=sembol + "USDT", interval=aralik, startTime=t, endTime=son, limit=1000)
            if not j: break
            satir += j; t = j[-1][0] + 1
            if len(j) < 1000: break
    else:
        son, kalan = None, adet
        while kalan > 0:
            p = dict(symbol=sembol + "USDT", interval=aralik, limit=min(1000, kalan))
            if son: p["endTime"] = son
            j = get(f"{SP}/klines", **p)
            if not j: break
            satir = j + satir; son = j[0][0] - 1; kalan -= len(j)
            if len(j) < p["limit"]: break
    if not satir: return None
    x = pd.DataFrame(satir).iloc[:, :11].astype(float)
    x.columns = ["t", "o", "h", "l", "c", "v", "tc", "qv", "n", "bv", "bqv"]
    x["t"] = (x.t // 1000).astype(int)
    return x[x.tc / 1000 < SIMDI].drop_duplicates("t").set_index("t").sort_index()


def atr_seri(g, n=14):
    pc = g.c.shift(1); tr = np.maximum(g.h - g.l, np.maximum((g.h - pc).abs(), (g.l - pc).abs()))
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def ema(x, n): return x.ewm(span=n, adjust=False).mean()


def isaret(g4):
    c, h, l = g4.c, g4.h, g4.l; s = {}
    for N, ad in ((20, "D20"), (55, "D55")):
        s[ad] = 1 if c.iloc[-1] > h.iloc[-N - 1:-1].max() else (-1 if c.iloc[-1] < l.iloc[-N - 1:-1].min() else 0)
    a, b = ema(c, 12), ema(c, 48)
    s["EMAX"] = 1 if (a.iloc[-1] > b.iloc[-1] and a.iloc[-2] <= b.iloc[-2]) else (-1 if (a.iloc[-1] < b.iloc[-1] and a.iloc[-2] >= b.iloc[-2]) else 0)
    e20, e50 = ema(c, 20), ema(c, 50)
    if e20.iloc[-1] > e50.iloc[-1] and c.iloc[-1] > e50.iloc[-1] and l.iloc[-1] <= e20.iloc[-1] and c.iloc[-1] > e20.iloc[-1]: s["PB"] = 1
    elif e20.iloc[-1] < e50.iloc[-1] and c.iloc[-1] < e50.iloc[-1] and h.iloc[-1] >= e20.iloc[-1] and c.iloc[-1] < e20.iloc[-1]: s["PB"] = -1
    else: s["PB"] = 0
    return s


def ozellik(g1):
    """k_rejim.py formüllerinin g1'in SON mumundaki değeri (g1 o ana kadar kesilmiş olmalı)."""
    c = g1.c; lr = np.log(c).diff(); v30 = lr.rolling(720).std(); v7 = lr.rolling(168).std()
    v30s = v30.iloc[-8760:].dropna(); am = (lr.abs() / g1.qv.replace(0, np.nan)).rolling(24).mean()
    return {"oyn_yuzdelik": float((v30s <= v30s.iloc[-1]).mean()) if len(v30s) >= 2000 else np.nan,
            "oyn_degisim": float(v7.iloc[-1] / v30.iloc[-1]),
            "trend_verim": float(abs(np.log(c.iloc[-1] / c.iloc[-721])) / lr.iloc[-720:].abs().sum()),
            "hacim24": float(g1.v.iloc[-24:].sum() / (g1.v.iloc[-720:].sum() / 30)),
            "likidite": float(am.iloc[-1] / am.iloc[-2160:].median()),
            "alici24": float(g1.bv.iloc[-24:].sum() / g1.v.iloc[-24:].sum() - 0.5),
            "r24": float(c.iloc[-1] / c.iloc[-25] - 1)}


def fon_karar(sembol, t_ust):
    """Model değişkeni fon3g için: t_ust'ten (sinyal anı) ÖNCEKİ son 9 ödeme (fapi) ya da son 72 saat premium vekili. Dönüş (değer, kaynak, referans_ts)."""
    j = get(f"{FA}/fundingRate", symbol=sembol + "USDT", endTime=int(t_ust * 1000) - 1, limit=9)
    if j: return float(np.mean([float(x["fundingRate"]) for x in j])), "fapi", int(j[-1]["fundingTime"]) // 1000
    v = []
    for gun in range(0, 6):
        d = (dt.datetime.fromtimestamp(t_ust, dt.timezone.utc) - dt.timedelta(days=gun)).strftime("%Y-%m-%d")
        if ARSIV["kapali"]: break
        try:
            r = S.get(f"https://data.binance.vision/data/futures/um/daily/premiumIndexKlines/{sembol}USDT/1h/{sembol}USDT-1h-{d}.zip", timeout=(5, 15))
            if r.status_code != 200: continue
            z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]), header=None)
            if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
            x = x.astype(float); x = x[x.iloc[:, 0] / 1000 + 3600 <= t_ust]  # yalnız sinyal anından önce kapanmış saatler
            v = list(zip((x.iloc[:, 0] // 1000).astype(int), x.iloc[:, 4])) + v
        except (requests.Timeout, requests.ConnectionError):
            ARSIV["kapali"] = True; print(f"arşiv (data.binance.vision) yanıt vermiyor; bu çalışmada atlanıyor ({sembol} {d})"); break
        except Exception:
            continue
        if len(v) >= 72: break
    if not v: return np.nan, "yok", None
    v = sorted(v)[-72:]; P = np.array([b for _, b in v])
    return float(np.mean(P + np.clip(0.0001 - P, -0.0005, 0.0005))), "premium_vekil", int(v[-1][0]) + 3600


def fon_gercek(sembol, t0, t1):
    """Pozisyon süresince GERÇEK fonlama ödemeleri (calc_time ∈ (t0, t1]). fapi ya da aylık arşiv; bulunamazsa None (bekliyor)."""
    j = get(f"{FA}/fundingRate", symbol=sembol + "USDT", startTime=int(t0 * 1000) + 1, endTime=int(t1 * 1000), limit=1000)
    if j is not None: return float(sum(float(x["fundingRate"]) for x in j)), "fapi"
    aylar = pd.period_range(pd.to_datetime(t0, unit="s"), pd.to_datetime(t1, unit="s"), freq="M")
    top = 0.0
    for ay in aylar:
        if ARSIV["kapali"]: return None, "bekliyor"
        try:
            r = S.get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{sembol}USDT/{sembol}USDT-fundingRate-{ay}.zip", timeout=(5, 15))
            if r.status_code != 200: return None, "bekliyor"
            z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]))
            ct = x.iloc[:, 0].astype("int64") / 1000
            top += float(x[(ct > t0) & (ct <= t1)].iloc[:, -1].astype(float).sum())
        except (requests.Timeout, requests.ConnectionError):
            ARSIV["kapali"] = True; return None, "bekliyor"
        except Exception:
            return None, "bekliyor"
    return top, "aylik_arsiv"


D = pd.read_csv(DEF) if os.path.exists(DEF) else pd.DataFrame()
for _k in ["gecikme_bekliyor", "durum", "portfoy", "giris_ts", "giris", "cikis_ts", "net_fiyat", "fon_gercek", "fon_durum", "risk", "nominal", "yon", "sembol",
           "aday", "sinyal_ts", "secildi", "gecikme_saat", "R_fiyat"]:
    if _k not in D: D[_k] = pd.Series(dtype=object if _k in ("durum", "portfoy", "fon_durum", "sembol", "aday") else float)
for _k in ("durum", "portfoy", "fon_durum", "sembol", "aday", "cikis_nedeni", "gecikme_bekliyor"):
    if _k in D: D[_k] = D[_k].astype(object)  # v3.2.1: tamamen boş okunan metin sütunu float64 olur → ilk kapanışta 'bekliyor' yazılamıyordu
durum = json.load(open(DUR)) if os.path.exists(DUR) else {"gerceklesen": 1000.0, "raporlanan": [], "son_tepki_saati": None, "son_mtm_saati": None}

# ---- 1) bekleyen girişler ve açık pozisyonlar ----
def pozisyon_simule(s, aday, yon, E, giris_ts, atr_giris):
    """Girişten (E, giris_ts) itibaren tüm pozisyon yolu; stop bu girişe göre. Dönüş sonuc dict ya da {"durum": "veri_eksik"} / None (veri alınamadı)."""
    if aday == "TEPKI-24s":
        m = kl(s, "1m", bas=giris_ts, bit=giris_ts + 86400 + 120)
        if m is None: return None
        if K.bosluk_var(m.index.to_numpy(), 60, int(giris_ts), int(min(giris_ts + 86400 + 60, (SIMDI // 60) * 60 - 60))):
            return {"durum": "veri_eksik"}
        return K.tepki_simule(int(yon), float(E), int(giris_ts), float(atr_giris),
                              {"t": m.index.to_numpy(), "o": m.o.to_numpy(), "h": m.h.to_numpy(), "l": m.l.to_numpy()})
    bas4 = int(giris_ts) // 14400 * 14400
    b4 = kl(s, "4h", bas=bas4 - 300 * 14400)
    m = kl(s, "1m", bas=giris_ts, bit=bas4 + 14400)
    if b4 is None or m is None: return None
    b4 = b4.assign(atr=atr_seri(b4))
    b4.loc[b4.index < bas4 - 200 * 14400, "atr"] = np.nan  # ısınmamış ATR kullanılmaz
    son_tam1 = int((SIMDI // 60) * 60 - 60); son_tam4 = int((SIMDI // 14400) * 14400)  # tamamlanmış son 1 dk / 4 s mum sınırı
    if K.bosluk_var(m.index.to_numpy(), 60, int(giris_ts), min(bas4 + 14400, son_tam1)) or \
       (son_tam4 > bas4 + 14400 and K.bosluk_var(b4.index.to_numpy(), 14400, bas4 + 14400, son_tam4)):
        return {"durum": "veri_eksik"}
    ml = K.mum_listesi(int(giris_ts), {"t": m.index.to_numpy(), "o": m.o.to_numpy(), "h": m.h.to_numpy(), "l": m.l.to_numpy(), "c": m.c.to_numpy()},
                       {"t": b4.index.to_numpy(), "o": b4.o.to_numpy(), "h": b4.h.to_numpy(), "l": b4.l.to_numpy(), "c": b4.c.to_numpy(), "atr": b4.atr.to_numpy()})
    sonuc = K.trend_simule(int(yon), float(E), float(atr_giris), ml)
    if sonuc["durum"] == "atr_eksik" and SIMDI - (ml[-1][1] if ml else SIMDI) < 14400 * 2:
        sonuc["durum"] = "acik"  # son mum henüz kapanmadı
    return sonuc


if len(D):
    for i, r in D[D.durum.isin(["giris_bekliyor", "acik", "atr_eksik", "veri_eksik"]) | (D.get("gecikme_bekliyor", pd.Series(False, index=D.index)) == True)].iterrows():
        s = r.sembol
        if r.durum == "giris_bekliyor":
            m = kl(s, "1m", bas=r.karar_ts, bit=r.karar_ts + 3600)
            if m is None: continue
            ts, E = K.giris_fiyati(m.index.to_numpy(), m.o.to_numpy(), r.karar_ts)
            if ts is None: continue
            D.loc[i, ["giris_ts", "giris", "stop_pct_gercek", "durum"]] = [ts, E, 2 * r.atr_giris / E, "acik"]
            if str(r.get("surum")).startswith("v3."):
                for d_, (tsd, Ed) in K.gecikmeli_giris(m.index.to_numpy(), m.o.to_numpy(), r.karar_ts).items():
                    D.loc[i, [f"giris_{d_//60}dk_ts", f"giris_{d_//60}dk"]] = [tsd, Ed]
                D.loc[i, "gecikme_bekliyor"] = True
                if r.portfoy == "alindi":
                    digger = D[(D.portfoy == "alindi") & D.durum.isin(["acik", "atr_eksik", "veri_eksik"]) & (D.index != i)]
                    nom, rk_g, sp_g, kuc = K.gercek_buyukluk(float(r.risk), float(r.atr_giris), E, float(digger.nominal.sum()), durum["gerceklesen"])
                    D.loc[i, ["nominal_karar", "nominal", "risk_gercek", "nominal_kucultuldu"]] = [r.nominal, nom, rk_g, kuc]
            r = D.loc[i]
        if r.durum in ("acik", "atr_eksik", "veri_eksik"):
            sonuc = pozisyon_simule(s, r.aday, r.yon, r.giris, r.giris_ts, r.atr_giris)
            if sonuc is not None:
                if sonuc["durum"] == "veri_eksik":
                    D.loc[i, "durum"] = "veri_eksik"
                else:
                    D.loc[i, ["stop_son", "uc_son"]] = [sonuc["stop"], sonuc["uc"]]
                    if sonuc["durum"] == "kapandi":
                        net = K.net_getiri(int(r.yon), float(r.giris), sonuc["X"], sonuc["neden"])
                        D.loc[i, ["durum", "cikis_ts", "cikis", "cikis_nedeni", "net_fiyat", "R_fiyat", "fon_durum"]] = [
                            "kapandi", int(sonuc["t_cikis"]), sonuc["X"], sonuc["neden"], net, K.r_degeri(net, float(r.atr_giris), float(r.giris)), "bekliyor"]
                        if r.portfoy == "alindi":
                            durum["gerceklesen"] += float(r.nominal) * net
                    else:
                        D.loc[i, "durum"] = sonuc["durum"]
        # v3.2: kullanıcı gecikmesi — her gecikme için girişe göre stop ve TÜM yol yeniden hesaplanır (eski çıkış kullanılmaz)
        if r.get("gecikme_bekliyor") == True:
            hepsi_bitti = True
            for d_ in (1, 5, 15):
                c_ = f"giris_{d_}dk"
                if pd.isna(r.get(c_)) or r.get(f"durum_{d_}dk") == "kapandi": continue
                so = pozisyon_simule(s, r.aday, r.yon, float(r[c_]), int(r[c_ + "_ts"]), r.atr_giris)
                if so is None or so["durum"] != "kapandi":
                    D.loc[i, f"durum_{d_}dk"] = (so or {"durum": "veri_alinamadi"})["durum"]; hepsi_bitti = False; continue
                nd_ = K.net_getiri(int(r.yon), float(r[c_]), so["X"], so["neden"])
                D.loc[i, [f"durum_{d_}dk", f"net_{d_}dk", f"R_{d_}dk", f"cikis_{d_}dk_ts"]] = ["kapandi", nd_, K.r_degeri(nd_, float(r.atr_giris), float(r[c_])), int(so["t_cikis"])]
            if hepsi_bitti: D.loc[i, "gecikme_bekliyor"] = False
    # gerçek fonlama (ayrı sütun; özkaynağa yalnız gelince eklenir)
    if True:
        for i, r in D[D.fon_durum == "bekliyor"].iterrows():
            f, kaynak = fon_gercek(r.sembol, r.giris_ts, r.cikis_ts)
            if f is None: continue
            netf = r.net_fiyat - r.yon * f
            D.loc[i, ["fon_gercek", "fon_durum", "net_toplam", "R_toplam"]] = [f, kaynak, netf, K.r_degeri(netf, r.atr_giris, r.giris)]
            if r.portfoy == "alindi": durum["gerceklesen"] += float(r.nominal) * (-r.yon * f)

# ---- 2) veri ve saatlik MTM ----
G1, G4 = {}, {}
for s in SEMBOL:
    G1[s] = kl(s, "1h", 10000); G4[s] = kl(s, "4h", 300)
son_saat = max(g.index.max() for g in G1.values() if g is not None) + 3600  # son tamamlanmış saatin kapanışı
P = D[(D.portfoy == "alindi") & D.giris_ts.notna()]
bas_saat = durum["son_mtm_saati"] or (int(P.giris_ts.min()) // 3600 * 3600 + 3600 if len(P) else son_saat)
satirlar = []
for h in range(int(bas_saat), int(son_saat) + 1, 3600):
    gerc = 1000.0 + sum(float(r.nominal) * (r.net_fiyat - (r.yon * r.fon_gercek if pd.notna(r.fon_gercek) else 0))
                        for r in P.itertuples() if r.durum == "kapandi" and r.cikis_ts <= h)
    acik = [(r.sembol, int(r.yon), float(r.nominal), float(r.giris)) for r in P.itertuples()
            if r.giris_ts < h and not (r.durum == "kapandi" and r.cikis_ts <= h)]
    fiy = {s_: float(G1[s_].c.get(h - 3600, np.nan)) for s_, _, _, _ in acik if G1.get(s_) is not None}
    satirlar.append((h, gerc, K.mtm_ozkaynak(gerc, acik, fiy)))
if satirlar:
    eski = pd.read_csv(MTM) if os.path.exists(MTM) else pd.DataFrame(columns=["saat", "gerceklesen", "mtm"])
    yeni_m = pd.DataFrame(satirlar, columns=["saat", "gerceklesen", "mtm"])
    pd.concat([eski[eski.saat < yeni_m.saat.min()], yeni_m]).to_csv(MTM, index=False)
    durum["son_mtm_saati"] = int(son_saat)
_sonlu = [x[2] for x in satirlar if np.isfinite(x[2])]
eq_mtm = _sonlu[-1] if _sonlu else durum["gerceklesen"]  # v3.2: eksik fiyatlı saatler NaN kalır; boyutlandırma son güvenilir değerle
durum["mtm_eksik_saat"] = int(sum(1 for x in satirlar if not np.isfinite(x[2])))

# ---- 3) yeni sinyaller ----
btc = G1["BTC"]
acikP = D[(D.portfoy == "alindi") & D.durum.isin(["giris_bekliyor", "acik", "atr_eksik"])]
risk_top = float(acikP.risk.sum()) if len(acikP) else 0.0
yon_risk = {d_: float(acikP[acikP.yon == d_].risk.sum()) if len(acikP) else 0.0 for d_ in (1, -1)}
nom_top = float(acikP.nominal.sum()) if len(acikP) else 0.0
acik_sem = set(acikP.sembol) if len(acikP) else set()
son_tepki = durum["son_tepki_saati"] or (son_saat - 3600)
yeni, bilgi = [], []
for s in SEMBOL:
    g1, g4 = G1[s], G4[s]
    if g1 is None or g4 is None or len(g1) < 2900 or len(g4) < 120: continue
    fon_onbellek = {}
    a4s = atr_seri(g4)
    t4 = int(g4.index[-1] + 14400)
    adaylar = [(f"{k_}-4s-A-TR", d_, t4, g1[g1.index < t4]) for k_, d_ in isaret(g4).items() if d_ != 0]  # özellikler sinyal anına göre
    for h in range(int(son_tepki) + 3600, int(son_saat) + 1, 3600):  # aradaki TÜM saatlerin tepki sinyalleri
        gk = g1[g1.index < h]
        if len(gk) < 2900: continue
        r24 = gk.c.iloc[-1] / gk.c.iloc[-25] - 1
        if abs(r24) >= 0.05: adaylar.append(("TEPKI-24s", -int(np.sign(r24)), h, gk))
    for ad, yon, tsig, gk in adaylar:
        if len(D) and ((D.sembol == s) & (D.aday == ad) & (D.sinyal_ts == tsig)).any(): continue
        if tsig not in fon_onbellek: fon_onbellek[tsig] = fon_karar(s, tsig)
        fon, fon_kay, fon_ref = fon_onbellek[tsig]
        oz = ozellik(gk); btc30 = float(btc.c[btc.index < tsig].iloc[-1] / btc.c[btc.index < tsig].iloc[-721] - 1)
        a4 = float(a4s[a4s.index + 14400 <= tsig].iloc[-1])  # sinyal anında kapanmış son 4 s mumun ATR'si
        x = {"btc30_y": btc30 * yon, "oyn_yuzdelik": oz["oyn_yuzdelik"], "oyn_degisim": oz["oyn_degisim"], "trend_verim": oz["trend_verim"],
             "fon3g_y": fon * yon, "hacim24": oz["hacim24"], "alici24_y": oz["alici24"] * yon, "likidite": oz["likidite"], "r24_y": oz["r24"] * yon}
        m = M["aday"][ad]
        z = [0.0 if not np.isfinite(x[k_]) else (x[k_] - mu) / sd for k_, mu, sd in zip(M["ozellikler"], m["mu"], m["sd"])]
        skor = float(m["b"][0] + np.dot(m["b"][1:], z)); secildi = skor > 0
        fiyat = float(gk.c.iloc[-1]); sp = 2 * a4 / fiyat
        pdur, nom, rk = ("reddedildi_model" if not secildi else None), 0.0, 0.0
        if secildi:
            rk = 0.01 * eq_mtm; nom = rk / sp
            if s in acik_sem: pdur = "atlandi_sembol_acik"
            elif risk_top + rk > 0.05 * eq_mtm: pdur = "atlandi_toplam_risk"
            elif yon_risk[yon] + rk > 0.03 * eq_mtm: pdur = "atlandi_yon_riski"
            elif nom_top + nom > 3 * eq_mtm: pdur = "atlandi_nominal"
            else:
                pdur = "alindi"; acik_sem.add(s); risk_top += rk; yon_risk[yon] += rk; nom_top += nom
        yeni.append({"surum": SURUM, "deney": "E-CANLI-SPOT", "sinyal_ts": tsig, "sinyal_utc": dt.datetime.fromtimestamp(tsig, dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
                     "sembol": s, "aday": ad, "yon": yon, "skor": round(skor, 4), "secildi": secildi, "portfoy": pdur, "fiyat_tespit": fiyat,
                     "atr_giris": a4, "stop_pct_tahmini": sp, "nominal": nom if pdur == "alindi" else 0.0, "risk": rk if pdur == "alindi" else 0.0,
                     "ozkaynak_mtm_karar": eq_mtm, "fon_kaynak_karar": fon_kay, "fon_ref_ts": fon_ref,
                     "fon_ref_gecikme_saat": round((tsig - fon_ref) / 3600, 2) if fon_ref else None, "durum": "giris_bekliyor",
                     **{f"oz_{k_}": (round(v, 6) if np.isfinite(v) else None) for k_, v in x.items()}})
    g4c = g4.c.iloc[-1] / g4.o.iloc[-1] - 1
    if s in ("BTC", "ETH") and (abs(g1.c.iloc[-1] / g1.c.iloc[-25] - 1) >= 0.05 or abs(g4c) >= 2.5 * float(a4s.iloc[-1]) / g4.c.iloc[-1]):
        bilgi.append(f"• {s}: son 24 s %{(g1.c.iloc[-1] / g1.c.iloc[-25] - 1)*100:+.1f} (spot {g1.c.iloc[-1]:,.0f})")
durum["son_tepki_saati"] = int(son_saat)

# ---- 4) bildirim, karar anı ----
satir = []
for r in yeni:
    if r["portfoy"] == "alindi":
        gm = M["aday"][r["aday"]]["gecmis"]
        satir.append(f"• {r['sembol']} {r['aday']} {'LONG' if r['yon'] > 0 else 'SHORT'} koşulu: tespit {r['fiyat_tespit']:,.4g}, stop mesafesi "
                     f"%{r['stop_pct_tahmini']*100:.1f}, skor {r['skor']:+.2f} R (tarihsel seçilen ort. {gm['secilen_R']:+.2f} R)")
gonderildi = False
if bilgi and durum.get("son_bilgi_mumu") == int(G4['BTC'].index[-1]) and not satir: bilgi = []  # aynı 4 s mumu için tekrar etme
if bilgi: durum["son_bilgi_mumu"] = int(G4['BTC'].index[-1])
if satir or bilgi:
    red = sum(1 for r in yeni if not r["secildi"]); atl = sum(1 for r in yeni if r["secildi"] and r["portfoy"] != "alindi")
    gonderildi = bildirim.gonder("🧪 DENEYSEL piyasa uyarısı v3 — doğrulanmış işlem sinyali DEĞİL, AL/SAT tavsiyesi değil.\n"
                                 f"Bu turda {len(yeni)} sinyal: {len(satir)} sanal portföye alındı, {atl} portföy sınırıyla atlandı, {red} model tarafından reddedildi.\n\n"
                                 + "\n".join((bilgi + satir)[:15]))
karar_ts = time.time()  # mesaj (varsa) başarıyla gönderildikten SONRA; tüm yeni sinyaller için ortak karar anı
for r in yeni:
    r["karar_ts"] = karar_ts
    r["gecikme_saat"] = round((karar_ts - r["sinyal_ts"]) / 3600, 2)
    if r["portfoy"] == "alindi":
        r["bildirim"] = "gonderildi" if gonderildi else "gonderilemedi"
        if not gonderildi: r["portfoy"] = "alindi_bildirimsiz"  # kullanıcı haberdar olmadı: gerçekleştirilebilir portföye girmez
    else:
        r["bildirim"] = "mesaj_yok"
if yeni: D = pd.concat([D, pd.DataFrame(yeni)], ignore_index=True)
D.to_csv(DEF, index=False)

# ---- 5) betimleyici ara raporlar ----
if len(D) and "durum" in D:
    Kp = D[D.durum == "kapandi"]; sec = Kp[Kp.secildi == True]
    for esik in (10, 30, 100):
        if len(sec) >= esik and esik not in durum["raporlanan"]:
            ez = sec[sec.gecikme_saat <= 1.0]; gc = sec[sec.gecikme_saat > 1.0]; red = Kp[Kp.secildi == False]
            fon_ok = sec.fon_durum.ne("bekliyor").mean()
            mt = pd.read_csv(MTM) if os.path.exists(MTM) else None
            dd = float((mt.mtm / mt.mtm.cummax() - 1).min()) if mt is not None and len(mt) else float("nan")
            al_ = Kp[Kp.portfoy == "alindi"]
            gec = "; ".join(f"{d_} dk: ort {sec[f'R_{d_}dk'].mean():+.2f} R" for d_ in (1, 5, 15) if f"R_{d_}dk" in sec and sec[f'R_{d_}dk'].notna().any())
            bildirim.gonder(f"📋 E-CANLI-SPOT BETİMLEYİCİ ara rapor ({esik} tamamlanmış seçilmiş işlem) — kesin doğrulama değil; karar kuralları değişmez.\n"
                            f"Seçilen: {len(sec)} işlem, isabet %{(sec.net_fiyat > 0).mean()*100:.0f}, ort. {sec.R_fiyat.mean():+.2f} R (fonlama hariç; fonlaması gelen %{fon_ok*100:.0f})\n"
                            f"  tarihsel evrenle eş zamanlı (gecikme ≤ 1 s): {len(ez)} işlem, ort. {ez.R_fiyat.mean() if len(ez) else float('nan'):+.2f} R | "
                            f"gecikmeli tepki: {len(gc)} işlem, ort. {gc.R_fiyat.mean() if len(gc) else float('nan'):+.2f} R\n"
                            f"Portföyün gerçekten aldığı: {len(al_)} işlem, ort. {al_.R_fiyat.mean() if len(al_) else float('nan'):+.2f} R (model seçip portföy sınırıyla atlananlar: {int((sec.portfoy != 'alindi').sum())})\n"
                            f"Kullanıcı gecikmesiyle (seçilen): {gec or 'veri yok'}\n"
                            f"Reddedilen: {len(red)} işlem, ort. {red.R_fiyat.mean() if len(red) else float('nan'):+.2f} R\n"
                            f"Sanal portföy: MTM özkaynak {eq_mtm:,.0f} $ (başlangıç 1.000), en derin MTM düşüş %{dd*100:.0f}")
            durum["raporlanan"].append(esik)
json.dump(durum, open(DUR, "w"))
print(f"v3: yeni {len(yeni)}, alınan {sum(1 for r in yeni if r['portfoy']=='alindi')}, mesaj {'gönderildi' if gonderildi else 'yok/başarısız'}, MTM {eq_mtm:,.1f}")

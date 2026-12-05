"""DENEYSEL kripto piyasa uyarısı — sürüm 2 (K-REJİM-1b; ön kayıt docs/on_kayit_trend_2026_12.md §K-REJİM-1b).
DOĞRULANMIŞ İŞLEM SİNYALİ DEĞİLDİR; AL/SAT tavsiyesi değildir. Gerçek işlem yapmaz.
v1'den farkları: (vadeli mum verisi GitHub sunucularından bölge kısıtıyla 451 döndüğü için mumlar spot, fonlama vadeli), 365 günlük oynaklık penceresi (eğitimle aynı formüller), seçilen VE reddedilen tüm sinyaller
deftere yazılır, giriş fiyatı bildirim anından sonraki ilk 1 dk vadeli mumun açılışı + %0,02, sonuç strateji kurallarıyla izlenir,
1b portföy kuralı (1.000 $, %1 risk, sembol başına tek pozisyon, toplam risk ≤ %5, yön riski ≤ %3, nominal ≤ 3×) canlı uygulanır,
10/30/100 tamamlanmış seçilmiş işlemde BETİMLEYİCİ ara rapor (kesin doğrulama değil).
Defter: data/kripto_uyari/v2_defter.csv, data/kripto_uyari/v2_durum.json"""
import json, os, time, datetime as dt, numpy as np, pandas as pd, requests
from ekotakip import bildirim

SEMBOL = ["BTC", "ETH", "BNB", "SOL", "XRP", "DOGE", "ADA", "AVAX", "LINK", "LTC", "DOT", "TRX", "BCH", "NEAR", "APT", "ARB", "OP", "SUI", "FIL", "ATOM"]
FA = "https://fapi.binance.com/fapi/v1"  # yalnız fonlama (fundingRate erişilebilir)
SP = "https://data-api.binance.vision/api/v3"  # mumlar: vadeli klines GitHub sunucularından 451 (bölge kısıtı) → spot
KL = "data/kripto_uyari"; os.makedirs(KL, exist_ok=True)
DEF, DUR = f"{KL}/v2_defter.csv", f"{KL}/v2_durum.json"
M = json.load(open("config/rejim_model_v2.json"))
YON_MAL, STOP_EK, KAYMA = 0.0008, 0.0005, 0.0002
S = requests.Session(); SIMDI = time.time()


def get(yol, taban=None, **p):
    for d in range(3):
        try:
            r = S.get(f"{taban or FA}/{yol}", params=p, timeout=20)
            if r.status_code == 200: return r.json()
            print("fapi", yol, r.status_code, r.text[:150])
        except Exception as e:
            print("fapi hata", yol, str(e)[:150])
        time.sleep(2)
    return None


def mum(sembol, aralik, adet=None, bas=None):
    """Tamamlanmış vadeli mumlar. adet > 1500 ise geriye doğru sayfalar."""
    if bas is not None:
        j = get("klines", taban=SP, symbol=sembol + "USDT", interval=aralik, startTime=int(bas * 1000), limit=1000)
        parca = [j] if j else []
    else:
        parca, son = [], None
        kalan = adet
        while kalan > 0:
            p = dict(symbol=sembol + "USDT", interval=aralik, limit=min(1000, kalan))
            if son: p["endTime"] = son
            j = get("klines", taban=SP, **p)
            if not j: break
            parca.insert(0, j); son = j[0][0] - 1; kalan -= len(j)
            if len(j) < p["limit"]: break
    if not parca: return None
    x = pd.DataFrame([r for pp in parca for r in pp]).iloc[:, :11].astype(float)
    x.columns = ["t", "o", "h", "l", "c", "v", "tc", "qv", "n", "bv", "bqv"]
    x["t"] = (x.t // 1000).astype(int)
    return x[x.tc / 1000 < SIMDI].drop_duplicates("t").set_index("t").sort_index()


def ema(x, n): return x.ewm(span=n, adjust=False).mean()


def atr(g, n=14):
    pc = g.c.shift(1); tr = np.maximum(g.h - g.l, np.maximum((g.h - pc).abs(), (g.l - pc).abs()))
    return tr.ewm(alpha=1 / n, adjust=False).mean()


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
    """Eğitimdeki (k_rejim.py) formüllerin son değeri."""
    c = g1.c; lr = np.log(c).diff(); v30 = lr.rolling(720).std(); v7 = lr.rolling(168).std()
    v30s = v30.iloc[-8760:].dropna()
    am = (lr.abs() / g1.qv.replace(0, np.nan)).rolling(24).mean()
    return {"oyn_yuzdelik": float((v30s <= v30s.iloc[-1]).mean()) if len(v30s) >= 2000 else np.nan,
            "oyn_degisim": float(v7.iloc[-1] / v30.iloc[-1]),
            "trend_verim": float(abs(np.log(c.iloc[-1] / c.iloc[-721])) / lr.iloc[-720:].abs().sum()),
            "hacim24": float(g1.v.iloc[-24:].sum() / (g1.v.iloc[-720:].sum() / 30)),
            "likidite": float(am.iloc[-1] / am.iloc[-2160:].median()),
            "alici24": float(g1.bv.iloc[-24:].sum() / g1.v.iloc[-24:].sum() - 0.5),
            "r24": float(c.iloc[-1] / c.iloc[-25] - 1)}


def fon_ort(sembol):
    j = get("fundingRate", symbol=sembol + "USDT", limit=9)
    if j: return float(np.mean([float(x["fundingRate"]) for x in j]))
    return fon_vekil(sembol)


def fon_vekil(sembol):
    """fapi bölge kısıtıyla (451) erişilemezse: data.binance.vision günlük premium endeksi (1 gün gecikmeli) ile Binance formülü
    fonlama ≈ P + clamp(%0,01 − P, ±%0,05), son 3 günün ortalaması."""
    import io, zipfile
    v = []
    for gun in range(1, 6):
        d = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=gun)).strftime("%Y-%m-%d")
        u = f"https://data.binance.vision/data/futures/um/daily/premiumIndexKlines/{sembol}USDT/1h/{sembol}USDT-1h-{d}.zip"
        try:
            r = S.get(u, timeout=30)
            if r.status_code != 200: continue
            z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]), header=None)
            if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
            v.extend(x.iloc[:, 4].astype(float).tolist())
        except Exception:
            continue
        if len(v) >= 72: break
    if not v: return None
    P = np.array(v[-72:]); return float(np.mean(P + np.clip(0.0001 - P, -0.0005, 0.0005)))


def fon_toplam(sembol, t0, t1):
    j = get("fundingRate", symbol=sembol + "USDT", startTime=int(t0 * 1000), endTime=int(t1 * 1000), limit=1000)
    if j: return float(sum(float(x["fundingRate"]) for x in j))
    f = fon_vekil(sembol)  # erişilemezse vekil × ödeme sayısı (8 saatte bir)
    return (f or 0.0) * max(1, int((t1 - t0) // 28800))


D = pd.read_csv(DEF) if os.path.exists(DEF) else pd.DataFrame()
durum = json.load(open(DUR)) if os.path.exists(DUR) else {"ozkaynak": 1000.0, "raporlanan": []}

# ---- 1) bekleyen girişleri doldur, açık işlemleri izle ----
if len(D):
    for i, r in D[D.durum.isin(["giris_bekliyor", "acik"])].iterrows():
        s = r.sembol
        if r.durum == "giris_bekliyor":
            m1 = mum(s, "1m", bas=r.bildirim_ts)
            if m1 is None or not len(m1): continue
            E = float(m1.o.iloc[0]) * (1 + r.yon * KAYMA)
            a = float(r.atr_giris)
            D.loc[i, ["giris_ts", "giris", "stop", "uc", "durum"]] = [int(m1.index[0]), E, E - r.yon * 2 * a, E, "acik"]
            r = D.loc[i]
        tf = "1h" if r.aday == "TEPKI-24s" else "4h"; adim = 3600 if tf == "1h" else 14400
        g = mum(s, tf, bas=r.giris_ts - adim)
        if g is None: continue
        g = g[g.index + adim > r.giris_ts]  # girişten sonra kapanan mumlar
        if not len(g): continue
        atr_ser = atr(mum(s, "4h", 300)) if tf == "4h" else None
        st = float(r.giris) - r.yon * 2 * float(r.atr_giris); uc = float(r.giris); X = nd = tcik = None  # her turda baştan simüle
        for t, b in g.iterrows():
            ilk = t <= r.giris_ts
            if not ilk and ((r.yon > 0 and b.o <= st) or (r.yon < 0 and b.o >= st)): X, nd, tcik = b.o, "stop-boşluk", t; break
            if (r.yon > 0 and b.l <= st) or (r.yon < 0 and b.h >= st): X, nd, tcik = st, "stop", t + adim; break
            if r.aday != "TEPKI-24s":
                uc = max(uc, b.h) if r.yon > 0 else min(uc, b.l)
                at_ = float(atr_ser.get(t, atr_ser.iloc[-1]))
                st = max(st, uc - 3 * at_) if r.yon > 0 else min(st, uc + 3 * at_)
            elif t + adim - r.giris_ts >= 24 * 3600:
                X, nd, tcik = b.c, "süre", t + adim; break
        D.loc[i, ["stop", "uc"]] = [st, uc]
        if X is not None:
            net = r.yon * (X / r.giris - 1) - 2 * YON_MAL - (STOP_EK if nd.startswith("stop") else 0) - r.yon * fon_toplam(s, r.giris_ts, tcik)
            D.loc[i, ["durum", "cikis_ts", "cikis", "cikis_nedeni", "net", "R"]] = ["kapandi", int(tcik), X, nd, net, net / r.stop_pct]
            if r.portfoy == "alindi":
                durum["ozkaynak"] += float(r.nominal) * net

# ---- 2) yeni sinyaller ----
g1b = mum("BTC", "1h", 10000)
btc30 = float(g1b.c.iloc[-1] / g1b.c.iloc[-721] - 1)
yeni, bilgi = [], []
acik = D[(D.get("durum", pd.Series(dtype=str)).isin(["giris_bekliyor", "acik"])) & (D.get("portfoy", pd.Series(dtype=str)) == "alindi")] if len(D) else pd.DataFrame()
eq = durum["ozkaynak"]
risk_top = float(acik.risk.sum()) if len(acik) else 0.0
yon_risk = {1: float(acik[acik.yon > 0].risk.sum()) if len(acik) else 0.0, -1: float(acik[acik.yon < 0].risk.sum()) if len(acik) else 0.0}
nom_top = float(acik.nominal.sum()) if len(acik) else 0.0
acik_sem = set(acik.sembol) if len(acik) else set()
for s in SEMBOL:
    g1 = g1b if s == "BTC" else mum(s, "1h", 10000)
    g4 = mum(s, "4h", 300)
    if g1 is None or g4 is None or len(g1) < 2900 or len(g4) < 120: continue
    oz = ozellik(g1); fon = fon_ort(s)
    sig = isaret(g4); a4 = float(atr(g4).iloc[-1])
    adaylar = [(f"{k}-4s-A-TR", d, int(g4.index[-1] + 14400)) for k, d in sig.items() if d != 0]
    if abs(oz["r24"]) >= 0.05: adaylar.append(("TEPKI-24s", -int(np.sign(oz["r24"])), int(g1.index[-1] + 3600)))
    for ad, yon, tsig in adaylar:
        if len(D) and ((D.sembol == s) & (D.aday == ad) & (D.sinyal_ts == tsig)).any(): continue
        m = M["aday"][ad]
        x = {"btc30_y": btc30 * yon, "oyn_yuzdelik": oz["oyn_yuzdelik"], "oyn_degisim": oz["oyn_degisim"], "trend_verim": oz["trend_verim"],
             "fon3g_y": fon * yon if fon is not None else np.nan, "hacim24": oz["hacim24"], "alici24_y": oz["alici24"] * yon,
             "likidite": oz["likidite"], "r24_y": oz["r24"] * yon}
        z = [0.0 if not np.isfinite(x[k]) else (x[k] - mu) / sd for k, mu, sd in zip(M["ozellikler"], m["mu"], m["sd"])]
        skor = float(m["b"][0] + np.dot(m["b"][1:], z)); secildi = skor > 0
        fiyat = float(g1.c.iloc[-1]); sp = 2 * a4 / fiyat
        # 1b portföy kuralı (yalnız seçilenler)
        pdur, nom, rk = ("reddedildi_model" if not secildi else None), 0.0, 0.0
        if secildi:
            rk = 0.01 * eq; nom = rk / sp
            if s in acik_sem: pdur = "atlandi_sembol_acik"
            elif risk_top + rk > 0.05 * eq: pdur = "atlandi_toplam_risk"
            elif yon_risk[yon] + rk > 0.03 * eq: pdur = "atlandi_yon_riski"
            elif nom_top + nom > 3 * eq: pdur = "atlandi_nominal"
            else:
                pdur = "alindi"; acik_sem.add(s); risk_top += rk; yon_risk[yon] += rk; nom_top += nom
        yeni.append({"surum": "v2", "sinyal_ts": tsig, "sinyal_utc": dt.datetime.fromtimestamp(tsig, dt.timezone.utc).strftime("%Y-%m-%d %H:%M"),
                     "bildirim_ts": int(time.time()), "sembol": s, "aday": ad, "yon": yon, "skor": round(skor, 4), "secildi": secildi,
                     "portfoy": pdur, "fiyat_tespit": fiyat, "atr_giris": a4, "stop_pct": sp, "nominal": nom if pdur == "alindi" else 0.0,
                     "risk": rk if pdur == "alindi" else 0.0, "fonlama_canli": fon is not None, "durum": "giris_bekliyor",
                     **{f"oz_{k}": round(v, 6) if np.isfinite(v) else None for k, v in x.items()}})
    if s in ("BTC", "ETH") and (abs(oz["r24"]) >= 0.05 or abs(g4.c.iloc[-1] / g4.o.iloc[-1] - 1) >= 2.5 * a4 / g4.c.iloc[-1]):
        bilgi.append(f"• {s}: son 24 s %{oz['r24']*100:+.1f} (vadeli {g1.c.iloc[-1]:,.0f})")

if yeni:
    D = pd.concat([D, pd.DataFrame(yeni)], ignore_index=True)
D.to_csv(DEF, index=False)

# ---- 3) mesaj (yalnız portföye alınan seçilmiş sinyaller + BTC/ETH büyük hareket) ----
satir = []
for r in yeni:
    if r["portfoy"] == "alindi":
        g = M["aday"][r["aday"]]["gecmis"]
        satir.append(f"• {r['sembol']} {r['aday']} {'LONG' if r['yon'] > 0 else 'SHORT'} koşulu: tespit {r['fiyat_tespit']:,.4g}, "
                     f"stop mesafesi %{r['stop_pct']*100:.1f}, skor {r['skor']:+.2f} R (geçmiş seçilen ort. {g['secilen_R']:+.2f} R, isabet %{g['secilen_isabet']*100:.0f})")
red = sum(1 for r in yeni if not r["secildi"]); atl = sum(1 for r in yeni if r["secildi"] and r["portfoy"] != "alindi")
if satir or bilgi:
    bildirim.gonder("🧪 DENEYSEL piyasa uyarısı v2 — doğrulanmış işlem sinyali DEĞİL, AL/SAT tavsiyesi değil.\n"
                    f"Bu turda {len(yeni)} sinyal: {len(satir)} sanal portföye alındı, {atl} portföy sınırı nedeniyle atlandı, {red} model tarafından reddedildi (hepsi kayıtlı).\n\n"
                    + "\n".join((bilgi + satir)[:15]))

# ---- 4) betimleyici ara raporlar (10/30/100 tamamlanmış seçilmiş işlem) ----
K = D[(D.durum == "kapandi")] if len(D) and "durum" in D else pd.DataFrame()
if len(K):
    sec = K[K.secildi == True]; redd = K[K.secildi == False]; alin = K[K.portfoy == "alindi"]
    for esik in (10, 30, 100):
        if len(sec) >= esik and esik not in durum["raporlanan"]:
            bildirim.gonder(f"📋 K-REJİM-1b canlı BETİMLEYİCİ ara rapor ({esik} tamamlanmış seçilmiş işlem) — kesin doğrulama değil, karar kuralı değişmez.\n"
                            f"Seçilen: {len(sec)} işlem, isabet %{(sec.net > 0).mean()*100:.0f}, ort. {sec.R.mean():+.2f} R, ort. net %{sec.net.mean()*100:+.2f}\n"
                            f"Reddedilen: {len(redd)} işlem, ort. {redd.R.mean() if len(redd) else float('nan'):+.2f} R\n"
                            f"Sanal portföy (1b kuralı): {len(alin)} kapanmış işlem, 1.000 $ → {durum['ozkaynak']:,.0f} $")
            durum["raporlanan"].append(esik)
json.dump(durum, open(DUR, "w"))
print(f"yeni {len(yeni)}, mesaj satırı {len(satir)}, kapanan toplam {len(K)}")

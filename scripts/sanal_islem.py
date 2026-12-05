"""E-SANAL-1 otomatik sanal işlem (ön kayıt: docs/on_kayit_sanal_2026_12.md, s1.1 eki). Gerçek emir YOK.
Sinyal: canlı v3'ün trend adayları (D20/D55/EMAX/PB, model seçti) — v3 defterinden okunur, v3 değiştirilmez.
Yürütme: OKX USDT perpetual gerçek emir defteri (giriş: anlık defterde taker yürüyüşü) ve 1 dk / 4 s perp mumları; gerçek OKX fonlaması.
Portföyler (aynı sinyaller, ayrı defterler):
  P1  — ön kayıtlı: k = 1, risk %1 × cüzdan bakiyesi (karar kuralları bu portföye uygulanır)
  P2  — oynaklık hedefi %30, üst 1,4×, risk %1·k × MTM özkaynak (K-BOYUT-1 v1.1 kuralı; yalnız izleme, ayrı)
s1.1 (5 Ara 2026, canlı veri öncesi): çıkış dolumu TAHMİNDİR (tetik anının defteri ölçülemez; sembolün kayıtlı defter görüntülerinin medyan etkisi)
ve kötümser sınır (tetik dakikasının aleyhe ucu) ayrıca kaydedilir; girişten önceki dakikalar iz süren stopa girmez; girişten sonraki boşlukta
stoptan dolum varsayılmaz; kısmi dolum, eksik dakika verisi, başarısız fiyat/fonlama sorguları ayrı yönetilir."""
import hashlib, hmac, json, os, sys, time, urllib.parse, numpy as np, pandas as pd, requests
from sanal import motor as M
try:
    from ekotakip import bildirim
except Exception:
    bildirim = None

SURUM = "s1.1"; DENEY = "E-SANAL-1"; UCRET = 0.0005; KILL = -0.35; KAPSAMA = 0.95; YEDEK_SN = 24 * 3600
TREND = ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"]
KOK = os.environ.get("SANAL_DIZIN", "data/sanal_islem"); os.makedirs(KOK, exist_ok=True)
KIT, TNL = f"{KOK}/kitap.csv", f"{KOK}/testnet.csv"
V3 = os.environ.get("V3_DEFTER", "/tmp/kuv/data/kripto_uyari/v3_defter.csv")
TOHUM = json.load(open("config/sanal_oyn_tohum.json"))["sigma_yillik_son60g"]
PORTFOYLER = [dict(ad="P1", dizin=KOK, kural="sabit", k=1.0, ozkaynak="cuzdan"),
              dict(ad="P2-OYN30", dizin=f"{KOK}/oyn30", kural="oyn", hedef=0.30, ust=1.4, ozkaynak="mtm")]
OKX = "https://www.okx.com/api/v5"; BTN = "https://testnet.binancefuture.com"
S = requests.Session(); SIMDI = time.time(); SON_DK = int(SIMDI // 60 * 60)
OLAY = []  # veri sorunları


def get(url, **p):
    for _ in range(3):
        try:
            r = S.get(url, params=p, timeout=20)
            if r.status_code == 200:
                j = r.json()
                if isinstance(j, dict) and j.get("code") not in (None, "0"): return None
                return j
        except Exception:
            pass
        time.sleep(1.5)
    return None


def okx_mum(inst, bar, bas, bit):
    """[bas, bit) aralığındaki TAMAMLANMIŞ mumlar → ([(t, o, h, l, c)], basarili)"""
    sat = {}; once = None; ok = False
    for _ in range(60):
        p = dict(instId=inst, bar=bar, limit=300 if once is None else 100)
        if once: p["after"] = str(once)
        j = get(f"{OKX}/market/{'candles' if once is None else 'history-candles'}", **p)
        if j is None: return [(t, *sat[t]) for t in sorted(sat) if bas <= t < bit], False
        if not j.get("data"): ok = True; break
        for x in j["data"]:
            if x[8] == "1": sat[int(x[0]) // 1000] = tuple(float(v) for v in x[1:5])
        ok = True; once = int(j["data"][-1][0])
        if once // 1000 <= bas: break
    return [(t, *sat[t]) for t in sorted(sat) if bas <= t < bit], ok


def okx_fon(inst, t0, t1):
    """(t0, t1] fonlama oranları toplamı; sorgu başarısız ya da geçmiş yetersizse None"""
    top = 0.0; once = None
    for _ in range(20):
        p = dict(instId=inst, limit=100)
        if once: p["after"] = str(once)
        j = get(f"{OKX}/public/funding-rate-history", **p)
        if j is None: return None
        if not j.get("data"): return None if once is None or once // 1000 > t0 else top
        for x in j["data"]:
            ft = int(x["fundingTime"]) // 1000
            if t0 < ft <= t1: top += float(x.get("realizedRate") or x["fundingRate"])
        once = int(j["data"][-1]["fundingTime"])
        if once // 1000 <= t0: return top
    return None


def ok_csv(yol): return pd.read_csv(yol) if os.path.exists(yol) and os.path.getsize(yol) > 0 else pd.DataFrame()


# ---------- ortak: enstrümanlar, Binance filtreleri, defter görüntüleri ----------
inst = {}
j = get(f"{OKX}/public/instruments", instType="SWAP")
for x in (j or {}).get("data", []):
    if x["instId"].endswith("-USDT-SWAP") and x["state"] == "live": inst[x["instId"].split("-")[0]] = (x["instId"], float(x["ctVal"]))
if not inst: print("OKX enstrüman listesi alınamadı; çalışma atlandı (pozisyonlar sonraki çalışmada işlenir)"); sys.exit(0)
bfilt = {}
j = get(f"{BTN}/fapi/v1/exchangeInfo")
for x in (j or {}).get("symbols", []):
    f = {g["filterType"]: g for g in x["filters"]}
    if "MARKET_LOT_SIZE" in f:
        bfilt[x["symbol"]] = (float(f["MARKET_LOT_SIZE"]["stepSize"]), float(f["MARKET_LOT_SIZE"]["minQty"]), float(f.get("MIN_NOTIONAL", {}).get("notional", 5)),
                              float(f.get("PRICE_FILTER", {}).get("tickSize", 0)))
KITAP = {}; kitap_satir = []; KGEC = ok_csv(KIT)
BOYLAR = (300, 1000, 3000, 10000)


def kitap(s):
    if s not in KITAP:
        j = get(f"{OKX}/market/books", instId=inst[s][0], sz=400); k_ = None
        if j and j.get("data"):
            d = j["data"][0]; cv = inst[s][1]
            k_ = {"ask": [(float(a[0]), float(a[1]) * cv) for a in d["asks"]], "bid": [(float(b[0]), float(b[1]) * cv) for b in d["bids"]]}
            if k_["ask"] and k_["bid"]:
                a, b = k_["ask"][0][0], k_["bid"][0][0]; orta = (a + b) / 2
                kitap_satir.append({"ts": SIMDI, "sembol": s, "orta": orta, "makas_bp": (a - b) / orta * 1e4,
                                    **{f"etki_al_{n}": M.etki_bp(k_["ask"], n, orta) for n in BOYLAR}, **{f"etki_sat_{n}": M.etki_bp(k_["bid"], n, orta) for n in BOYLAR}})
            else: k_ = None
        if k_ is None: OLAY.append(f"kitap_yok:{s}")
        KITAP[s] = k_
    return KITAP[s]


def cikis_etki_tahmini(s, yon_islem, nominal):
    """tetik anının defteri ölçülemez → sembolün kayıtlı görüntülerinin medyanı (yoksa bu çalışmanın görüntüsü). Dönüş (bp, kaynak)"""
    taraf = "al" if yon_islem > 0 else "sat"
    g = KGEC[KGEC.sembol == s] if len(KGEC) and f"etki_{taraf}_300" in KGEC else pd.DataFrame()
    if len(g) >= 3:
        return M.etki_tahmini([(n, g[f"etki_{taraf}_{n}"].median()) for n in BOYLAR], nominal), "tahmin_kitap_medyan"
    k_ = kitap(s)
    if k_:
        orta = (k_["ask"][0][0] + k_["bid"][0][0]) / 2
        return M.etki_bp(k_["ask"] if yon_islem > 0 else k_["bid"], nominal, orta), "tahmin_anlik_kitap"
    return 2.0, "tahmin_varsayilan_2bp"


# ---------- testnet aynası (isteğe bağlı, sahte para; yalnız P1) ----------
TK, TS_ = os.environ.get("BINANCE_TESTNET_KEY"), os.environ.get("BINANCE_TESTNET_SECRET"); tnl = []


def fyt(s, p):
    tk = bfilt.get(s + "USDT", (0, 0, 0, 0))[3]
    return f"{round(p / tk) * tk:.10f}".rstrip("0").rstrip(".") if tk > 0 else f"{p:.6g}"


def tn(yontem, yol, **p):
    if not (TK and TS_): return None
    p["timestamp"] = int(time.time() * 1000); p["recvWindow"] = 10000
    q = urllib.parse.urlencode(p); q += "&signature=" + hmac.new(TS_.encode(), q.encode(), hashlib.sha256).hexdigest()
    try:
        sonuc = S.request(yontem, f"{BTN}{yol}?{q}", headers={"X-MBX-APIKEY": TK}, timeout=20).json()
    except Exception as e:
        sonuc = {"hata": str(e)}
    tnl.append({"ts": time.time(), "yontem": yontem, "yol": yol, "param": json.dumps({k: v for k, v in p.items() if k not in ("timestamp", "recvWindow")}),
                "sonuc": json.dumps(sonuc)[:500]})
    return sonuc


# ---------- v3 sinyalleri ----------
V = ok_csv(V3)
if len(V):
    V = V[V.aday.isin(TREND) & V.secildi.astype(str).isin(["True", "1", "1.0"])].copy()
    V["_sira"] = range(len(V)); V = V.sort_values(["sinyal_ts", "aday", "_sira"], kind="stable")
MUM4 = {}


def mum4(s, bas, bit):
    k = (s, bas, bit)
    if k not in MUM4: MUM4[k] = okx_mum(inst[s][0], "4H", bas, bit)
    return MUM4[k]


def gunluk_sigma():
    """P1'in (k=1 temel strateji) günlük MTM getirisinin son 60 gün yıllık oynaklığı; 20 günden azsa tohum (backtest)"""
    a = ok_csv(f"{KOK}/anlik.csv")
    if len(a) and "mtm" in a:
        g = a.dropna(subset=["mtm"]).assign(t=lambda x: pd.to_datetime(x.ts, unit="s")).set_index("t").mtm.resample("D").last().dropna().pct_change().dropna()
        if len(g) >= 20: return float(g.iloc[-60:].std() * np.sqrt(365)), "canli_P1"
    return TOHUM, "tohum_backtest"


def calistir(P):
    d = P["dizin"]; os.makedirs(d, exist_ok=True)
    DEF, DUR, ANL = f"{d}/defter.csv", f"{d}/durum.json", f"{d}/anlik.csv"
    D = ok_csv(DEF)
    for c in ("durum", "sembol", "aday", "neden", "cikis_tip", "deney", "surum", "fon_durum", "veri", "cikis_maliyet_kaynak", "portfoy"):
        D[c] = D[c].astype(object) if c in D else pd.Series(dtype=object)
    ilk = not os.path.exists(DUR)
    durum = json.load(open(DUR)) if not ilk else {"baslangic_ts": SIMDI, "cuzdan": 1000.0, "tepe_mtm": 1000.0, "durduruldu": False,
                                                    "son_sinyal_ts": None, "raporlanan": [], "son_mtm": 1000.0}
    durum.setdefault("son_mtm", durum["cuzdan"]); veri_sorun = 0

    # ---- 1) açık pozisyonlar ----
    for i in D.index[D.durum == "acik"]:
        r = D.loc[i]; s = r.sembol; yon = int(r.yon); ins = inst.get(s, (None,))[0]
        if ins is None: veri_sorun += 1; OLAY.append(f"{P['ad']}:enstruman_yok:{s}"); continue
        bas = int(r.son_kontrol_ts); st = float(r.stop); uc = float(r.uc); son4 = int(r.son_mum4); gt = int(r.giris_ts)
        m4, ok4 = mum4(s, son4 - 14400 * 120, SON_DK)
        if not ok4 or not m4: veri_sorun += 1; OLAY.append(f"{P['ad']}:4s_mum_yok:{s}"); continue
        atr = M.atr_seri(*zip(*[x[1:] for x in m4]))
        dk, okd = okx_mum(ins, "1m", bas, SON_DK)
        if not okd: veri_sorun += 1; OLAY.append(f"{P['ad']}:1dk_sorgu_basarisiz:{s}"); continue
        cikis = None; yedek = False; son_tarama = bas; tamam = True
        for q, (tb, o_, h_, l_, c_) in enumerate(m4):
            if tb < son4: continue
            w0, w1 = max(tb, bas), tb + 14400
            dmum = [x for x in dk if w0 <= x[0] < w1]
            if M.kapsama(dk, w0, w1) < KAPSAMA:
                if SIMDI - w1 < YEDEK_SN: tamam = False; break  # eksik dakika: bu mumdan itibaren bekle, sonraki çalışmada yeniden dene
                yedek = True; OLAY.append(f"{P['ad']}:4s_yedek:{s}:{tb}")  # 24 saattir eksik: backtest gibi 4 s mumla denetim
                if not (tb <= gt < w1) and ((yon > 0 and o_ <= st) or (yon < 0 and o_ >= st)): cikis = (tb, o_, True, o_, st); break
                if (yon > 0 and l_ <= st) or (yon < 0 and h_ >= st): cikis = (tb, st, False, l_ if yon > 0 else h_, st); break
            else:
                z = M.stop_tara(st, yon, dmum)
                if z: cikis = z + (st,); break
            if tb <= gt < w1:  # giriş mumu: iz süren stop yalnız giriş SONRASI dakikaların uçlarıyla
                sonra = [x for x in dmum if x[0] >= gt // 60 * 60 + 60]
                if not sonra: tamam = False; break
                h_, l_ = max(x[2] for x in sonra), min(x[3] for x in sonra)
            uc, st = M.iz_guncelle(uc, st, yon, h_, l_, float(atr[q])); son4 = w1; son_tarama = w1
        if cikis is None and tamam:  # tüm tamamlanmış mumlar işlendi → oluşmakta olan mumun dakikaları
            dmum = [x for x in dk if x[0] >= max(son4, bas)]
            z = M.stop_tara(st, yon, dmum)
            if z: cikis = z + (st,)
            elif dmum: son_tarama = dmum[-1][0] + 60
        if cikis:
            t_, temel, bosluk, enkotu, st_ = cikis
            etki, kaynak = cikis_etki_tahmini(s, -yon, float(r.nominal))
            f_ = temel * (1 - yon * etki / 1e4); f_k = enkotu * (1 - yon * etki / 1e4)
            fon = okx_fon(ins, gt, t_)
            fon_d = "tamam" if fon is not None else "bekliyor"; fon_ = fon or 0.0
            net = M.net_getiri(yon, float(r.giris), f_, UCRET, fon_); net_k = M.net_getiri(yon, float(r.giris), f_k, UCRET, fon_)
            pnl = float(r.nominal) * net; durum["cuzdan"] += pnl
            mal = float(r.nominal) * (2 * UCRET + float(r.giris_etki_bp) / 1e4 + etki / 1e4)
            D.loc[i, ["durum", "cikis_ts", "cikis_temel", "cikis", "cikis_kotumser", "cikis_etki_bp", "cikis_maliyet_kaynak", "cikis_tip", "fon_okx", "fon_durum",
                      "net", "pnl", "R", "R_kotumser", "maliyet_usd", "cuzdan_sonra", "veri", "stop_son"]] = [
                "kapandi", t_, temel, f_, f_k, etki, kaynak, "bosluk" if bosluk else "stop", fon_, fon_d, net, pnl, net / float(r.stop_pct),
                net_k / float(r.stop_pct), mal, durum["cuzdan"], "4s_yedek" if yedek else "1dk", st_]
            if P["ad"] == "P1" and TK: tn("POST", "/fapi/v1/order", symbol=s + "USDT", side="SELL" if yon > 0 else "BUY", type="MARKET", quantity=f"{float(r.miktar):.10g}", reduceOnly="true")
        else:
            if P["ad"] == "P1" and TK and st != float(r.stop):
                tn("DELETE", "/fapi/v1/allOpenOrders", symbol=s + "USDT")
                tn("POST", "/fapi/v1/order", symbol=s + "USDT", side="SELL" if yon > 0 else "BUY", type="STOP_MARKET", stopPrice=fyt(s, st), closePosition="true")
            if not tamam: OLAY.append(f"{P['ad']}:dakika_eksik_bekleniyor:{s}")
            D.loc[i, ["stop", "uc", "son_mum4", "son_kontrol_ts"]] = [st, uc, son4, max(int(son_tarama), bas)]

    # ---- 2) bekleyen fonlamalar ----
    for i in D.index[(D.durum == "kapandi") & (D.fon_durum == "bekliyor")]:
        r = D.loc[i]; fon = okx_fon(inst[r.sembol][0], int(r.giris_ts), int(r.cikis_ts)) if r.sembol in inst else None
        if fon is None: continue
        ek = -int(r.yon) * fon * float(r.nominal); durum["cuzdan"] += ek
        D.loc[i, ["fon_okx", "fon_durum", "net", "pnl", "R", "R_kotumser"]] = [fon, "tamam", r.net - int(r.yon) * fon, r.pnl + ek,
                                                                             (r.net - int(r.yon) * fon) / r.stop_pct, r.R_kotumser - int(r.yon) * fon / r.stop_pct]

    # ---- 3) MTM ve durdurma ----
    acr = 0.0; acr_uc = 0.0; eksik = 0
    for i in D.index[D.durum == "acik"]:
        r = D.loc[i]; ins = inst.get(r.sembol, (None,))[0]; mk = np.nan; kotu = np.nan
        if ins:
            j = get(f"{OKX}/public/mark-price", instType="SWAP", instId=ins)
            mk = float(j["data"][0]["markPx"]) if j and j.get("data") else np.nan
            dk, _ = okx_mum(ins, "1m", max(int(SIMDI) - 4 * 3600, int(r.giris_ts) // 60 * 60 + 60), SON_DK)
            if not np.isfinite(mk) and dk: mk = dk[-1][4]
            kotu = (min(x[3] for x in dk) if int(r.yon) > 0 else max(x[2] for x in dk)) if dk else mk
        if not np.isfinite(mk): eksik += 1; continue
        acr += float(r.nominal) * int(r.yon) * (mk / float(r.giris) - 1); acr_uc += float(r.nominal) * int(r.yon) * (kotu / float(r.giris) - 1)
    mtm = durum["cuzdan"] + acr if eksik == 0 else np.nan
    if np.isfinite(mtm): durum["tepe_mtm"] = max(durum["tepe_mtm"], mtm); durum["son_mtm"] = mtm
    anl = {"ts": SIMDI, "cuzdan": durum["cuzdan"], "mtm": mtm, "mtm_uc": durum["cuzdan"] + acr_uc if eksik == 0 else np.nan,
           "dd": mtm / durum["tepe_mtm"] - 1 if np.isfinite(mtm) else np.nan, "acik": int((D.durum == "acik").sum()) if len(D) else 0,
           "fiyat_eksik": eksik, "veri_sorun": veri_sorun}
    if np.isfinite(anl["dd"]) and anl["dd"] <= KILL and not durum["durduruldu"]:
        durum["durduruldu"] = True
        if bildirim: bildirim.gonder(f"⛔ E-SANAL-1 {P['ad']} durdurma sınırı: MTM düşüş %{anl['dd']*100:.0f}. Yeni sanal işlem alınmıyor.")

    # ---- 4) yeni sinyaller ----
    yeni = []
    if len(V):
        if ilk or durum["son_sinyal_ts"] is None: durum["son_sinyal_ts"] = float(V.sinyal_ts.max())
        W = V[V.sinyal_ts > durum["son_sinyal_ts"]]
        acik = [dict(sembol=r.sembol, yon=int(r.yon), risk=float(r.risk), nominal=float(r.nominal)) for r in D[D.durum == "acik"].itertuples()] if len(D) else []
        if P["kural"] == "sabit": k, sig, sig_k = P["k"], np.nan, "—"
        else:
            sig, sig_k = gunluk_sigma(); k = float(np.clip(P["hedef"] / sig, 0, P["ust"]))
        oz = durum["cuzdan"] if P["ozkaynak"] == "cuzdan" else durum["son_mtm"]
        for r in W.itertuples():
            s = r.sembol; yon = int(r.yon); tsig = int(r.sinyal_ts)
            sat = dict(surum=SURUM, deney=DENEY, portfoy=P["ad"], sinyal_ts=tsig, sembol=s, aday=r.aday, yon=yon, skor=r.skor, v3_fiyat=r.fiyat_tespit,
                       v3_atr=r.atr_giris, gecikme_dk=round((SIMDI - tsig) / 60, 1), k=k, sigma=sig, sigma_kaynak=sig_k, ozkaynak_karar=oz, durum="reddedildi")
            if durum["durduruldu"]: sat["neden"] = "durduruldu"; yeni.append(sat); continue
            if SIMDI - tsig > float(os.environ.get("SANAL_BAYAT_SN", 3600)): sat["neden"] = "bayat_sinyal"; yeni.append(sat); continue
            if s not in inst: sat["neden"] = "okx_enstruman_yok"; yeni.append(sat); continue
            m4, ok4 = mum4(s, tsig - 14400 * 150, tsig)
            if not ok4 or len(m4) < 30 or m4[-1][0] != tsig - 14400: sat["neden"] = "okx_mum_eksik"; yeni.append(sat); continue
            atr = float(M.atr_seri(*zip(*[x[1:] for x in m4]))[-1])
            k_ = kitap(s)
            if not k_: sat["neden"] = "kitap_yok"; yeni.append(sat); continue
            orta = (k_["ask"][0][0] + k_["bid"][0][0]) / 2; dist = 2 * atr
            risk = 0.01 * k * oz; nom = risk / (dist / orta)
            adim, enaz, minnot, _ = bfilt.get(s + "USDT", (0.0, 0.0, 5.0, 0.0))
            miktar = M.miktar_yuvarla(nom / orta, adim, enaz)
            if miktar <= 0 or miktar * orta < minnot: sat["neden"] = "binance_en_az_buyukluk"; yeni.append(sat); continue
            nom = miktar * orta; risk = nom * dist / orta
            ok, neden = M.portfoy_kabul(acik, s, yon, risk, nom, oz, k)
            if not ok: sat["neden"] = neden; yeni.append(sat); continue
            f_, dol = M.defter_yuru(k_["ask"] if yon > 0 else k_["bid"], nom)
            if not np.isfinite(f_) or dol < 0.5: sat["neden"] = "kismi_dolum_yetersiz"; sat["doluluk"] = dol; yeni.append(sat); continue
            if dol < 0.999:  # kısmi dolum: yalnız dolan kısımla devam
                miktar = M.miktar_yuvarla(miktar * dol, adim, enaz)
                if miktar <= 0: sat["neden"] = "kismi_dolum_yetersiz"; yeni.append(sat); continue
                nom = miktar * f_; risk = nom * dist / f_
            st = f_ - yon * dist
            sat.update(durum="acik", neden="alindi", giris_ts=int(SIMDI), giris=f_, giris_orta=orta, giris_etki_bp=abs(f_ / orta - 1) * 1e4,
                       makas_bp=(k_["ask"][0][0] - k_["bid"][0][0]) / orta * 1e4,
                       v3_fark_bp=(f_ / float(r.fiyat_tespit) - 1) * 1e4 * yon if r.fiyat_tespit == r.fiyat_tespit else np.nan,
                       okx_sinyal_kapanis=m4[-1][4], atr_okx=atr, stop=st, stop_pct=dist / f_, uc=f_, nominal=nom, miktar=miktar, risk=risk, risk_usd=risk,
                       cuzdan_karar=durum["cuzdan"], son_mum4=tsig, son_kontrol_ts=int(SIMDI) // 60 * 60, doluluk=dol, kismi=dol < 0.999)
            acik.append(dict(sembol=s, yon=yon, risk=risk, nominal=nom)); yeni.append(sat)
            if P["ad"] == "P1" and TK:
                tn("POST", "/fapi/v1/order", symbol=s + "USDT", side="BUY" if yon > 0 else "SELL", type="MARKET", quantity=f"{miktar:.10g}")
                tn("POST", "/fapi/v1/order", symbol=s + "USDT", side="SELL" if yon > 0 else "BUY", type="STOP_MARKET", stopPrice=fyt(s, st), closePosition="true")
        if len(W): durum["son_sinyal_ts"] = float(max(durum["son_sinyal_ts"], W.sinyal_ts.max()))
    if yeni: D = pd.concat([D, pd.DataFrame(yeni)], ignore_index=True)

    D.to_csv(DEF, index=False)
    pd.concat([ok_csv(ANL), pd.DataFrame([anl])]).to_csv(ANL, index=False)
    durum["son_calisma"] = SIMDI; durum["surum"] = SURUM; json.dump(durum, open(DUR, "w"))
    print(f"{DENEY} {SURUM} {P['ad']}: yeni {len(yeni)}, alınan {sum(1 for x in yeni if x.get('durum') == 'acik')}, açık {anl['acik']}, "
          f"kapanan {int((D.durum == 'kapandi').sum()) if len(D) else 0}, cüzdan {durum['cuzdan']:,.2f}, MTM {mtm:,.2f}, veri sorunu {veri_sorun}, fiyat eksik {eksik}")


for P in PORTFOYLER: calistir(P)
if kitap_satir: pd.concat([KGEC, pd.DataFrame(kitap_satir)]).to_csv(KIT, index=False)
if tnl: pd.concat([ok_csv(TNL), pd.DataFrame(tnl)]).to_csv(TNL, index=False)
if OLAY:
    pd.concat([ok_csv(f"{KOK}/olaylar.csv"), pd.DataFrame({"ts": SIMDI, "olay": OLAY})]).to_csv(f"{KOK}/olaylar.csv", index=False)
print(f"testnet aynası {'açık' if TK else 'kapalı'}; olay {len(OLAY)}")

"""E-SANAL-1 otomatik sanal işlem (ön kayıt: docs/on_kayit_sanal_2026_12.md). Gerçek emir YOK.
Sinyal: canlı v3'ün trend adayları (D20/D55/EMAX/PB, model seçti) — v3 defterinden okunur, v3 değiştirilmez.
Yürütme: OKX USDT perpetual GERÇEK emir defteri (yürüyerek taker dolumu) ve 1 dk / 4 s perp mumları; gerçek OKX fonlaması.
Boyut: 1b kuralları, k = 1, işlem riski %1 × CÜZDAN bakiyesi (gerçekleşen; ön kayıtlı 1b kuralı), Binance miktar adımı/en az nominal.
Stop: ilk 2×ATR, her tamamlanmış 4 s mumdan sonra 3×ATR iz süren (backtest ile aynı); tetik 1 dk mumlarla.
İsteğe bağlı: BINANCE_TESTNET_KEY/SECRET varsa aynı emirler Binance Futures TESTNET'e (sahte para) aynalanır — yalnız emir mekaniği testi."""
import hashlib, hmac, json, os, sys, time, urllib.parse, datetime as dt, numpy as np, pandas as pd, requests
from sanal import motor as M
try:
    from ekotakip import bildirim
except Exception:
    bildirim = None

SURUM = "s1.0"; DENEY = "E-SANAL-1"; K = 1.0; UCRET = 0.0005; KILL = -0.35
TREND = ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"]
KL = os.environ.get("SANAL_DIZIN", "data/sanal_islem"); os.makedirs(KL, exist_ok=True)
DEF, DUR, ANL, KIT, TNL = (f"{KL}/{a}" for a in ("defter.csv", "durum.json", "anlik.csv", "kitap.csv", "testnet.csv"))
V3 = os.environ.get("V3_DEFTER", "/tmp/kuv/data/kripto_uyari/v3_defter.csv")
OKX = "https://www.okx.com/api/v5"; BTN = "https://testnet.binancefuture.com"
S = requests.Session(); SIMDI = time.time()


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
    """[bas, bit) aralığındaki TAMAMLANMIŞ mumlar → [(t, o, h, l, c)] (t sn, artan)."""
    sat = {}; once = None
    for _ in range(40):
        p = dict(instId=inst, bar=bar, limit=300 if once is None else 100)
        if once: p["after"] = str(once)
        j = get(f"{OKX}/market/{'candles' if once is None else 'history-candles'}", **p)
        if not j or not j.get("data"): break
        for x in j["data"]:
            if x[8] == "1": sat[int(x[0]) // 1000] = tuple(float(v) for v in x[1:5])
        once = int(j["data"][-1][0])
        if once // 1000 <= bas: break
    return [(t, *sat[t]) for t in sorted(sat) if bas <= t < bit]


def okx_kitap(inst, ctval):
    j = get(f"{OKX}/market/books", instId=inst, sz=400)
    if not j or not j.get("data"): return None
    d = j["data"][0]
    return {"ask": [(float(a[0]), float(a[1]) * ctval) for a in d["asks"]], "bid": [(float(b[0]), float(b[1]) * ctval) for b in d["bids"]]}


def okx_fon(inst, t0, t1):
    top = 0.0; once = None
    for _ in range(10):
        p = dict(instId=inst, limit=100)
        if once: p["after"] = str(once)
        j = get(f"{OKX}/public/funding-rate-history", **p)
        if not j or not j.get("data"): break
        for x in j["data"]:
            ft = int(x["fundingTime"]) // 1000
            if t0 < ft <= t1: top += float(x.get("realizedRate") or x["fundingRate"])
        once = int(j["data"][-1]["fundingTime"])
        if once // 1000 <= t0: break
    return top


# ---------- durum ----------
D = pd.read_csv(DEF) if os.path.exists(DEF) else pd.DataFrame()
durum = json.load(open(DUR)) if os.path.exists(DUR) else {"baslangic_ts": SIMDI, "cuzdan": 1000.0, "tepe_mtm": 1000.0, "durduruldu": False,
                                                          "son_sinyal_ts": None, "raporlanan": [], "surum": SURUM}
yeni_durum_ilk = not os.path.exists(DUR)
inst = {}
j = get(f"{OKX}/public/instruments", instType="SWAP")
for x in (j or {}).get("data", []):
    if x["instId"].endswith("-USDT-SWAP") and x["state"] == "live": inst[x["instId"].split("-")[0]] = (x["instId"], float(x["ctVal"]))
if not inst: print("OKX enstrüman listesi alınamadı; çalışma atlandı"); sys.exit(0)
bfilt = {}
j = get(f"{BTN}/fapi/v1/exchangeInfo")
for x in (j or {}).get("symbols", []):
    f = {g["filterType"]: g for g in x["filters"]}
    if "MARKET_LOT_SIZE" in f:
        bfilt[x["symbol"]] = (float(f["MARKET_LOT_SIZE"]["stepSize"]), float(f["MARKET_LOT_SIZE"]["minQty"]), float(f.get("MIN_NOTIONAL", {}).get("notional", 5)),
                              float(f.get("PRICE_FILTER", {}).get("tickSize", 0)))
KITAP = {}; kitap_satir = []


def kitap(s):
    if s not in KITAP:
        k_ = okx_kitap(*inst[s]); KITAP[s] = k_
        if k_ and k_["ask"] and k_["bid"]:
            a, b = k_["ask"][0][0], k_["bid"][0][0]; orta = (a + b) / 2
            kitap_satir.append({"ts": SIMDI, "sembol": s, "orta": orta, "makas_bp": (a - b) / orta * 1e4,
                                **{f"etki_{n}": M.etki_bp(k_["ask"], n, orta) for n in (300, 1000, 3000, 10000)}})
    return KITAP[s]


def dolum(s, yon_islem, nominal, temel=None):
    """yon_islem: +1 alım, −1 satım. temel verilirse (stop tetik fiyatı) defter etkisi o fiyata göreli uygulanır."""
    k_ = kitap(s)
    if not k_: return np.nan, np.nan
    sev = k_["ask"] if yon_islem > 0 else k_["bid"]; orta = (k_["ask"][0][0] + k_["bid"][0][0]) / 2
    v, dol = M.defter_yuru(sev, nominal)
    if temel is None: return v, dol
    return temel * (v / orta), dol


# ---------- testnet aynası (isteğe bağlı, sahte para) ----------
TK, TS_ = os.environ.get("BINANCE_TESTNET_KEY"), os.environ.get("BINANCE_TESTNET_SECRET")
tnl = []


def fyt(s, p):
    """testnet fiyat adımına yuvarla"""
    tk = bfilt.get(s + "USDT", (0, 0, 0, 0))[3]
    return f"{round(p / tk) * tk:.10f}".rstrip("0").rstrip(".") if tk > 0 else f"{p:.6g}"


def tn(yontem, yol, **p):
    if not (TK and TS_): return None
    p["timestamp"] = int(time.time() * 1000); p["recvWindow"] = 10000
    q = urllib.parse.urlencode(p); q += "&signature=" + hmac.new(TS_.encode(), q.encode(), hashlib.sha256).hexdigest()
    try:
        r = S.request(yontem, f"{BTN}{yol}?{q}", headers={"X-MBX-APIKEY": TK}, timeout=20); sonuc = r.json()
    except Exception as e:
        sonuc = {"hata": str(e)}
    tnl.append({"ts": time.time(), "yontem": yontem, "yol": yol, "param": json.dumps({k: v for k, v in p.items() if k not in ("timestamp", "recvWindow")}),
                "sonuc": json.dumps(sonuc)[:500]})
    return sonuc


# ---------- 1) açık pozisyonlar: stop tarama, iz süren güncelleme, çıkış ----------
for c in ("durum", "sembol", "aday", "neden", "cikis_tip", "deney", "surum"):
    D[c] = D[c].astype(object) if c in D else pd.Series(dtype=object)
son_dk = int(SIMDI // 60 * 60)
for i in D.index[D.durum == "acik"]:
    r = D.loc[i]; s = r.sembol; yon = int(r.yon); ins = inst[s][0]
    bas = int(r.son_kontrol_ts); st = float(r.stop); uc = float(r.uc); son4 = int(r.son_mum4)
    m4 = okx_mum(ins, "4H", son4 - 14400 * 120, son_dk)  # ATR için geçmiş
    if not m4: continue
    t4 = np.array([x[0] for x in m4]); atr = M.atr_seri(*zip(*[x[1:] for x in m4]))
    dk = okx_mum(ins, "1m", bas, son_dk)
    cikis = None
    for q, (tb, o_, h_, l_, c_) in enumerate(m4):
        if tb < son4: continue  # yalnız işlenmemiş tamamlanmış 4 s mumlar
        dmum = [x for x in dk if tb <= x[0] < tb + 14400]
        z = M.stop_tara(st, yon, dmum, giris_mumu_bitis=int(r.giris_mumu_bitis))
        if z: cikis = z + (st,); break
        uc, st = M.iz_guncelle(uc, st, yon, h_, l_, float(atr[q])); son4 = tb + 14400
    if cikis is None:  # henüz tamamlanmamış mevcut 4 s mumun dakikaları
        dmum = [x for x in dk if x[0] >= son4]
        z = M.stop_tara(st, yon, dmum, giris_mumu_bitis=int(r.giris_mumu_bitis))
        if z: cikis = z + (st,)
    if cikis:
        t_, temel, bosluk, st_ = cikis
        f_, dol = dolum(s, -yon, float(r.nominal), temel=temel)
        fon = okx_fon(ins, int(r.giris_ts), t_)
        net = M.net_getiri(yon, float(r.giris), f_, UCRET, fon)
        D.loc[i, ["durum", "cikis_ts", "cikis_temel", "cikis", "cikis_tip", "fon_okx", "net", "pnl", "R"]] = [
            "kapandi", t_, temel, f_, "bosluk" if bosluk else "stop", fon, net, float(r.nominal) * net, net / float(r.stop_pct)]
        durum["cuzdan"] += float(r.nominal) * net
        if TK: tn("POST", "/fapi/v1/order", symbol=s + "USDT", side="SELL" if yon > 0 else "BUY", type="MARKET", quantity=f"{float(r.miktar):.10g}", reduceOnly="true")
    else:
        if TK and st != float(r.stop):
            tn("DELETE", "/fapi/v1/allOpenOrders", symbol=s + "USDT")
            tn("POST", "/fapi/v1/order", symbol=s + "USDT", side="SELL" if yon > 0 else "BUY", type="STOP_MARKET", stopPrice=fyt(s, st), closePosition="true")
        D.loc[i, ["stop", "uc", "son_mum4", "son_kontrol_ts"]] = [st, uc, son4, son_dk]

# ---------- 2) MTM anlık görüntü ve durdurma ----------
gerc = durum["cuzdan"]; acr = 0.0; acr_uc = 0.0
for i in D.index[D.durum == "acik"]:
    r = D.loc[i]; ins = inst[r.sembol][0]
    j = get(f"{OKX}/public/mark-price", instType="SWAP", instId=ins)
    mk = float(j["data"][0]["markPx"]) if j and j.get("data") else np.nan
    dk = okx_mum(ins, "1m", max(int(SIMDI) - 4 * 3600, int(r.giris_ts) // 60 * 60 + 60), son_dk)
    kotu = (min(x[3] for x in dk) if int(r.yon) > 0 else max(x[2] for x in dk)) if dk else mk
    acr += float(r.nominal) * int(r.yon) * (mk / float(r.giris) - 1); acr_uc += float(r.nominal) * int(r.yon) * (kotu / float(r.giris) - 1)
mtm = gerc + acr; durum["tepe_mtm"] = max(durum["tepe_mtm"], mtm)
anl = {"ts": SIMDI, "cuzdan": gerc, "mtm": mtm, "mtm_uc": gerc + acr_uc, "dd": mtm / durum["tepe_mtm"] - 1, "acik": int((D.durum == "acik").sum()) if len(D) else 0}
if anl["dd"] <= KILL and not durum["durduruldu"]:
    durum["durduruldu"] = True
    if bildirim: bildirim.gonder(f"⛔ E-SANAL-1 durdurma sınırı: MTM düşüş %{anl['dd']*100:.0f} ≤ %{KILL*100:.0f}. Sanal portföy yeni işlem almıyor.")

# ---------- 3) yeni sinyaller ----------
yeni = []
if os.path.exists(V3):
    V = pd.read_csv(V3)
    V = V[V.aday.isin(TREND) & (V.secildi.astype(str).isin(["True", "1", "1.0"]))].copy()
    if yeni_durum_ilk or durum["son_sinyal_ts"] is None:
        durum["son_sinyal_ts"] = float(V.sinyal_ts.max()) if len(V) else SIMDI  # başlangıçtan önceki sinyaller alınmaz
    V = V[V.sinyal_ts > durum["son_sinyal_ts"]]
    V["_sira"] = range(len(V)); V = V.sort_values(["sinyal_ts", "aday", "_sira"], kind="stable")
    acik = [dict(sembol=r.sembol, yon=int(r.yon), risk=float(r.risk), nominal=float(r.nominal)) for r in D[D.durum == "acik"].itertuples()] if len(D) else []
    for r in V.itertuples():
        s = r.sembol; yon = int(r.yon); tsig = int(r.sinyal_ts)
        sat = dict(surum=SURUM, deney=DENEY, sinyal_ts=tsig, sembol=s, aday=r.aday, yon=yon, skor=r.skor, v3_fiyat=r.fiyat_tespit, v3_atr=r.atr_giris,
                   gecikme_dk=round((SIMDI - tsig) / 60, 1), durum="reddedildi")
        if durum["durduruldu"]: sat["neden"] = "durduruldu"; yeni.append(sat); continue
        if SIMDI - tsig > float(os.environ.get("SANAL_BAYAT_SN", 3600)): sat["neden"] = "bayat_sinyal"; yeni.append(sat); continue
        if s not in inst: sat["neden"] = "okx_enstruman_yok"; yeni.append(sat); continue
        ins, ctv = inst[s]
        m4 = okx_mum(ins, "4H", tsig - 14400 * 150, tsig)
        if len(m4) < 30 or m4[-1][0] != tsig - 14400: sat["neden"] = "okx_mum_eksik"; yeni.append(sat); continue
        atr = float(M.atr_seri(*zip(*[x[1:] for x in m4]))[-1])
        k_ = kitap(s)
        if not k_: sat["neden"] = "kitap_yok"; yeni.append(sat); continue
        orta = (k_["ask"][0][0] + k_["bid"][0][0]) / 2; dist = 2 * atr
        risk = 0.01 * K * durum["cuzdan"]; nom = risk / (dist / orta)
        adim, enaz, minnot, _ = bfilt.get(s + "USDT", (0.0, 0.0, 5.0, 0.0))
        miktar = M.miktar_yuvarla(nom / orta, adim, enaz)
        if miktar * orta < minnot or miktar <= 0: sat["neden"] = "binance_en_az_buyukluk"; yeni.append(sat); continue
        nom = miktar * orta; risk = nom * dist / orta
        ok, neden = M.portfoy_kabul(acik, s, yon, risk, nom, durum["cuzdan"], K)
        if not ok: sat["neden"] = neden; yeni.append(sat); continue
        f_, dol = dolum(s, yon, nom)
        st = f_ - yon * dist
        sat.update(durum="acik", neden="alindi", giris_ts=int(SIMDI), giris=f_, giris_orta=orta, giris_etki_bp=abs(f_ / orta - 1) * 1e4,
                   makas_bp=(k_["ask"][0][0] - k_["bid"][0][0]) / orta * 1e4, v3_fark_bp=(f_ / float(r.fiyat_tespit) - 1) * 1e4 * yon,
                   okx_sinyal_kapanis=m4[-1][4], atr_okx=atr, stop=st, stop_pct=dist / f_, uc=f_, nominal=nom, miktar=miktar, risk=risk,
                   cuzdan_karar=durum["cuzdan"], son_mum4=tsig, son_kontrol_ts=int(SIMDI), giris_mumu_bitis=tsig + 14400, doluluk=dol)
        acik.append(dict(sembol=s, yon=yon, risk=risk, nominal=nom)); yeni.append(sat)
        if TK:
            tn("POST", "/fapi/v1/order", symbol=s + "USDT", side="BUY" if yon > 0 else "SELL", type="MARKET", quantity=f"{miktar:.10g}")
            tn("POST", "/fapi/v1/order", symbol=s + "USDT", side="SELL" if yon > 0 else "BUY", type="STOP_MARKET", stopPrice=fyt(s, st), closePosition="true")
    if len(V): durum["son_sinyal_ts"] = float(max(durum["son_sinyal_ts"], V.sinyal_ts.max()))
if yeni: D = pd.concat([D, pd.DataFrame(yeni)], ignore_index=True)

# ---------- 4) yaz ----------
D.to_csv(DEF, index=False)
pd.concat([pd.read_csv(ANL) if os.path.exists(ANL) else pd.DataFrame(), pd.DataFrame([anl])]).to_csv(ANL, index=False)
if kitap_satir: pd.concat([pd.read_csv(KIT) if os.path.exists(KIT) else pd.DataFrame(), pd.DataFrame(kitap_satir)]).to_csv(KIT, index=False)
if tnl: pd.concat([pd.read_csv(TNL) if os.path.exists(TNL) else pd.DataFrame(), pd.DataFrame(tnl)]).to_csv(TNL, index=False)
durum["son_calisma"] = SIMDI; json.dump(durum, open(DUR, "w"))
print(f"{DENEY} {SURUM}: yeni sinyal {len(yeni)}, alınan {sum(1 for x in yeni if x.get('durum') == 'acik')}, açık {anl['acik']}, "
      f"kapanan toplam {int((D.durum == 'kapandi').sum()) if len(D) else 0}, cüzdan {gerc:,.2f}, MTM {mtm:,.2f}, testnet {'açık' if TK else 'kapalı'}")

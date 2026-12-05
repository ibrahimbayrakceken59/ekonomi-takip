"""K-NÖTR-1 verisi (ön kayıt: docs/on_kayit_notr_2026_12.md). Herkese açık uç noktalar; Binance/Bybit canlı kullanılmaz (engelli), Binance yalnız arşiv.
Çıktı (sonuc/notr/): vade_*.json (A), kitap_goruntu.csv (B), fon_<borsa>.csv + mum_<borsa>.csv (C), log.txt"""
import io, json, os, time, zipfile, warnings, datetime as dt, numpy as np, pandas as pd, requests
warnings.filterwarnings("ignore")
O = "sonuc/notr"; os.makedirs(O, exist_ok=True); S = requests.Session(); LOG = []
def log(x): LOG.append(str(x)); print(x, flush=True)
def get(u, **p):
    for k in range(4):
        try:
            r = S.get(u, params=p, timeout=30)
            if r.status_code == 429: time.sleep(5 * (k + 1)); continue
            if r.status_code == 200: return r.json()
            return None
        except Exception:
            time.sleep(2)
    return None
COIN = ["BTC", "ETH", "BNB", "SOL", "XRP", "DOGE", "ADA", "AVAX", "LINK", "LTC", "DOT", "TRX", "BCH", "NEAR", "APT", "ARB", "OP", "SUI", "FIL", "ATOM"]
NOM = 1000.0
def yuru(sev, nom):
    kal = nom; mal = 0.0; adet = 0.0
    for p, q in sev:
        al = min(q, kal / p); mal += al * p; adet += al; kal -= al * p
        if kal <= 1e-9: break
    return (mal / adet if adet else np.nan), 1 - max(kal, 0) / nom

# ---------- A: vade bazı ----------
A = []
okx_spot = {}
for c in ("BTC", "ETH", "SOL", "XRP", "DOGE", "LTC", "BCH", "ADA", "LINK", "DOT"):
    j = get("https://www.okx.com/api/v5/market/books", instId=f"{c}-USDT", sz=200)
    if j and j.get("data"):
        d = j["data"][0]; okx_spot[c] = ([(float(a[0]), float(a[1])) for a in d["asks"]], [(float(b[0]), float(b[1])) for b in d["bids"]])
j = get("https://www.okx.com/api/v5/public/instruments", instType="FUTURES")
for x in (j or {}).get("data", []):
    if x.get("settleCcy") != "USDT" or x.get("state") != "live": continue
    c = x["uly"].split("-")[0]
    if c not in okx_spot: continue
    b = get("https://www.okx.com/api/v5/market/books", instId=x["instId"], sz=200)
    if not b or not b.get("data"): continue
    cv = float(x["ctVal"]); bd = b["data"][0]
    fb, fdol = yuru([(float(q[0]), float(q[1]) * cv) for q in bd["bids"]], NOM); fa, _ = yuru([(float(q[0]), float(q[1]) * cv) for q in bd["asks"]], NOM)
    sa, sdol = yuru(okx_spot[c][0], NOM); sb, _ = yuru(okx_spot[c][1], NOM)
    gun = (int(x["expTime"]) / 1000 - time.time()) / 86400
    A.append(dict(mekan="OKX", sozlesme=x["instId"], coin=c, gun=gun, spot_ask=sa, spot_bid=sb, fut_bid=fb, fut_ask=fa, doluluk=min(fdol, sdol)))
for cur in ("BTC", "ETH"):
    j = get("https://www.deribit.com/api/v2/public/get_instruments", currency=cur, kind="future", expired="false")
    for x in (j or {}).get("result", []):
        if x["settlement_period"] == "perpetual" or x.get("quote_currency") != "USD": continue
        b = get("https://www.deribit.com/api/v2/public/get_order_book", instrument_name=x["instrument_name"], depth=50)
        if not b: continue
        r = b["result"]; fb, fdol = yuru([(p, q / p) for p, q in r["bids"]], NOM); fa, _ = yuru([(p, q / p) for p, q in r["asks"]], NOM)
        sa, sdol = yuru(okx_spot[cur][0], NOM); sb, _ = yuru(okx_spot[cur][1], NOM)
        A.append(dict(mekan="Deribit", sozlesme=x["instrument_name"], coin=cur, gun=(x["expiration_timestamp"] / 1000 - time.time()) / 86400,
                      spot_ask=sa, spot_bid=sb, fut_bid=fb, fut_ask=fa, doluluk=min(fdol, sdol)))
pd.DataFrame(A).to_csv(f"{O}/vade.csv", index=False); log(f"A: {len(A)} vadeli sözleşme")

# ---------- B: çapraz borsa perp defter görüntüleri ----------
gate_c = {x["name"]: float(x["quanto_multiplier"]) for x in (get("https://api.gateio.ws/api/v4/futures/usdt/contracts") or [])}
okx_c = {x["instId"]: float(x["ctVal"]) for x in (get("https://www.okx.com/api/v5/public/instruments", instType="SWAP") or {}).get("data", [])}
mexc_c = {x["symbol"]: float(x["contractSize"]) for x in ((get("https://contract.mexc.com/api/v1/contract/detail") or {}).get("data") or [])}
def kitaplar(c):
    k = {}
    j = get("https://www.okx.com/api/v5/market/books", instId=f"{c}-USDT-SWAP", sz=50); cv = okx_c.get(f"{c}-USDT-SWAP")
    if j and j.get("data") and cv: d = j["data"][0]; k["OKX"] = ([(float(a[0]), float(a[1]) * cv) for a in d["asks"]], [(float(b[0]), float(b[1]) * cv) for b in d["bids"]])
    j = get("https://api.gateio.ws/api/v4/futures/usdt/order_book", contract=f"{c}_USDT", limit=50); cv = gate_c.get(f"{c}_USDT")
    if j and cv: k["Gate"] = ([(float(a["p"]), float(a["s"]) * cv) for a in j["asks"]], [(float(b["p"]), float(b["s"]) * cv) for b in j["bids"]])
    j = get("https://api.bitget.com/api/v2/mix/market/merge-depth", symbol=f"{c}USDT", productType="usdt-futures", limit="50")
    if j and j.get("data"): d = j["data"]; k["Bitget"] = ([(float(a[0]), float(a[1])) for a in d["asks"]], [(float(b[0]), float(b[1])) for b in d["bids"]])
    j = get(f"https://contract.mexc.com/api/v1/contract/depth/{c}_USDT"); cv = mexc_c.get(f"{c}_USDT")
    if j and j.get("data") and cv: d = j["data"]; k["MEXC"] = ([(float(a[0]), float(a[1]) * cv) for a in d["asks"]], [(float(b[0]), float(b[1]) * cv) for b in d["bids"]])
    return k
B = []
for g in range(20):
    t = time.time()
    for c in COIN:
        k = kitaplar(c)
        for m, (asks, bids) in k.items():
            a, da = yuru(asks, NOM); b, db = yuru(bids, NOM)
            B.append(dict(goruntu=g, ts=t, coin=c, mekan=m, al=a, sat=b, al_dol=da, sat_dol=db, en_iyi_al=asks[0][0] if asks else np.nan, en_iyi_sat=bids[0][0] if bids else np.nan))
    time.sleep(max(0, 30 - (time.time() - t)))
pd.DataFrame(B).to_csv(f"{O}/kitap_goruntu.csv", index=False); log(f"B: {len(B)} satır")

# ---------- C: fonlama geçmişi + 1 s kapanışlar ----------
T0 = int(pd.Timestamp("2026-09-01", tz="UTC").timestamp()); T1 = int(pd.Timestamp("2026-12-01", tz="UTC").timestamp())
F = []; K = []
for c in COIN:
    once = None
    for _ in range(30):  # OKX fonlama
        p = dict(instId=f"{c}-USDT-SWAP", limit=100)
        if once: p["after"] = str(once)
        j = get("https://www.okx.com/api/v5/public/funding-rate-history", **p)
        if not j or not j.get("data"): break
        for x in j["data"]: F.append(dict(mekan="OKX", coin=c, t=int(x["fundingTime"]) // 1000, oran=float(x.get("realizedRate") or x["fundingRate"])))
        once = int(j["data"][-1]["fundingTime"])
        if once // 1000 <= T0: break
    j = get("https://api.gateio.ws/api/v4/futures/usdt/funding_rate", contract=f"{c}_USDT", limit=1000, **{"from": T0, "to": T1})
    for x in (j or []): F.append(dict(mekan="Gate", coin=c, t=int(x["t"]), oran=float(x["r"])))
    for ay in ("2026-09", "2026-10", "2026-11"):
        r = S.get(f"https://data.binance.vision/data/futures/um/monthly/fundingRate/{c}USDT/{c}USDT-fundingRate-{ay}.zip", timeout=60)
        if r.status_code == 200:
            z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]))
            for _, y in x.iterrows(): F.append(dict(mekan="Binance", coin=c, t=int(y["calc_time"]) // 1000, oran=float(y["last_funding_rate"])))
        r = S.get(f"https://data.binance.vision/data/futures/um/monthly/klines/{c}USDT/1h/{c}USDT-1h-{ay}.zip", timeout=60)
        if r.status_code == 200:
            z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]), header=None)
            if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
            for t_, cl in zip(x[0].astype("int64") // 1000, x[4].astype(float)): K.append(dict(mekan="Binance", coin=c, t=int(t_), c=cl))
    once = None
    for _ in range(40):  # OKX 1 s
        p = dict(instId=f"{c}-USDT-SWAP", bar="1H", limit=100)
        if once: p["after"] = str(once)
        j = get("https://www.okx.com/api/v5/market/history-candles", **p)
        if not j or not j.get("data"): break
        for x in j["data"]: K.append(dict(mekan="OKX", coin=c, t=int(x[0]) // 1000, c=float(x[4])))
        once = int(j["data"][-1][0])
        if once // 1000 <= T0: break
    t = T0
    while t < T1:  # Gate 1 s
        j = get("https://api.gateio.ws/api/v4/futures/usdt/candlesticks", contract=f"{c}_USDT", interval="1h", **{"from": t, "to": min(t + 1999 * 3600, T1)})
        for x in (j or []): K.append(dict(mekan="Gate", coin=c, t=int(x["t"]), c=float(x["c"])))
        t += 2000 * 3600
    log(f"C {c}: fonlama {sum(1 for f in F if f['coin'] == c)}, mum {sum(1 for k in K if k['coin'] == c)}")
pd.DataFrame(F).drop_duplicates().to_csv(f"{O}/fon.csv", index=False); pd.DataFrame(K).drop_duplicates().to_csv(f"{O}/mum.csv", index=False)
open(f"{O}/log.txt", "w").write("\n".join(LOG))

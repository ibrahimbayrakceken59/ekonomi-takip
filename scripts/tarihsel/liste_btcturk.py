"""K-LİSTE-1 verisi: BtcTurk yeni TRY listelemeleri (2023-01 – 2026-11), ilk 72 saat 1 dk; Binance XXXUSDT ve BtcTurk USDTTRY aynı dakikalar.
Çıktı: sonuc/liste/olay_<COIN>.parquet, sonuc/liste/olaylar.csv, sonuc/liste/log.txt"""
import io, os, time, zipfile, warnings, datetime as dt, pandas as pd, requests
warnings.filterwarnings("ignore")
O = "sonuc/liste"; os.makedirs(O, exist_ok=True); S = requests.Session(); LOG = []
def log(x): LOG.append(x); print(x, flush=True)
HARIC = {"USDT", "USDC", "BUSD", "FDUSD", "TUSD", "DAI", "EUR", "BTC", "ETH", "TRY"}
def bt_klines(sym, res, t0, t1):
    out = []; t = int(t0); adim = 86400 if res == 1 else 86400 * 300
    while t < t1:
        son = min(t + adim - 60, int(t1)); j = {}
        for k in range(8):
            try:
                r = S.get("https://graph-api.btcturk.com/v1/klines/history", params={"symbol": sym, "resolution": res, "from": t, "to": son}, timeout=60)
                if r.status_code in (429, 503): time.sleep(15 * (k + 1)); continue
                j = r.json(); break
            except Exception:
                time.sleep(3); j = {}
        if j.get("s") == "ok" and j.get("t"):
            out.append(pd.DataFrame({k: j[k] for k in ("t", "o", "h", "l", "c", "v")}).astype(float))
        t = son + 60; time.sleep(0.25)
    if not out: return None
    d = pd.concat(out).drop_duplicates("t").sort_values("t"); d["t"] = d.t.astype("int64"); return d.set_index("t")
def bn_gun(sym, gun):
    u = f"https://data.binance.vision/data/spot/daily/klines/{sym}/1m/{sym}-1m-{gun:%Y-%m-%d}.zip"
    r = S.get(u, timeout=60)
    if r.status_code != 200: return None
    z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]), header=None).iloc[:, :6]
    x.columns = ["t", "o", "h", "l", "c", "v"]; x["t"] = x.t.astype("int64"); x["t"] = x.t // (1000 if x.t.iloc[0] < 1e14 else 1000000)
    return x.set_index("t").astype(float)
ex = S.get("https://api.btcturk.com/api/v2/server/exchangeinfo", timeout=60).json()["data"]["symbols"]
ciftler = sorted({s["numerator"] for s in ex if s.get("denominator") == "TRY" and s["numerator"] not in HARIC})
log(f"BtcTurk TRY çiftleri: {len(ciftler)}")
T0 = int(pd.Timestamp("2022-12-01", tz="UTC").timestamp()); T1 = int(time.time())
olay = []
for c in ciftler:
    g = bt_klines(f"{c}TRY", 1440, T0, T1)
    if g is None or not len(g): continue
    ilk = pd.to_datetime(g.index.min(), unit="s")
    if not (pd.Timestamp("2023-01-01") <= ilk <= pd.Timestamp("2026-11-15")) or g.index.min() <= T0 + 86400 * 2: continue
    onceki = bn_gun(f"{c}USDT", (ilk - pd.Timedelta(days=1)).date())  # listelemeden 1 gün önce Binance verisi
    if onceki is None: log(f"{c}: Binance'te listelemeden önce yok"); olay.append(dict(coin=c, ilk_gun=ilk, binance_once=0)); continue
    m = bt_klines(f"{c}TRY", 1, int(ilk.timestamp()), int(ilk.timestamp()) + 4 * 86400)
    if m is None: continue
    t0 = int(m[m.v > 0].index.min()); son = t0 + 72 * 3600
    gunler = pd.date_range(pd.to_datetime(t0, unit="s").floor("D"), pd.to_datetime(son, unit="s").floor("D"))
    B = pd.concat([x for x in (bn_gun(f"{c}USDT", gg.date()) for gg in gunler) if x is not None])
    U = bt_klines("USDTTRY", 1, t0 - 3600, son + 3600)
    d = m.loc[t0:son].join(B.add_prefix("bn_"), how="left").join(U[["o", "h", "l", "c"]].add_prefix("ut_"), how="left")
    d.to_parquet(f"{O}/olay_{c}.parquet")
    olay.append(dict(coin=c, ilk_gun=ilk, t0=t0, binance_once=1, dakika=len(d), bn_eksik=int(d.bn_c.isna().sum()), ut_eksik=int(d.ut_c.isna().sum())))
    log(f"{c}: t0 {pd.to_datetime(t0, unit='s')} dakika {len(d)} bn eksik {olay[-1]['bn_eksik']}")
    pd.DataFrame(olay).to_csv(f"{O}/olaylar.csv", index=False)
pd.DataFrame(olay).to_csv(f"{O}/olaylar.csv", index=False); open(f"{O}/log.txt", "w").write("\n".join(LOG))

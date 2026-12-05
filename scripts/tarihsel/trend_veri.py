"""K-TREND-3 ek verisi (ön kayıt: docs/on_kayit_trend_2026_12.md). Kaynak: data.binance.vision.
(a) USDT-M metrik arşivi (5 dk: açık pozisyon, üst trader / tüm hesap long-short oranı, taker alış/satış oranı), 6 sembol,
    2021-12-01 – 2026-12-04. (b) BTCUSDT perp ve spot 1 dk, 2026-11-25 – 2026-12-04. (c) 20 perp 1 s, 2026-12-01 – 12-04 (günlük dosyalar).
Çıktı: sonuc/trend/{metrik.parquet, btc_1m_perp.parquet, btc_1m_spot.parquet, perp_1h_aralik.parquet, log.txt}"""
import io, os, time, zipfile, datetime as dt, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor

K = "https://data.binance.vision/data"
os.makedirs("sonuc/trend", exist_ok=True)
log = []
S = requests.Session()
KL = ["acilis_zamani", "acilis", "yuksek", "dusuk", "kapanis", "hacim", "kapanis_zamani", "quote_hacim", "islem_sayisi",
      "alici_hacim", "alici_quote_hacim", "yoksay"]
SEMBOL20 = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT", "LTCUSDT",
            "DOTUSDT", "TRXUSDT", "BCHUSDT", "NEARUSDT", "APTUSDT", "ARBUSDT", "OPUSDT", "SUIUSDT", "FILUSDT", "ATOMUSDT"]


def zip_df(url, kolon=None):
    for deneme in range(4):
        try:
            r = S.get(url, timeout=60)
            if r.status_code == 404: return None
            r.raise_for_status()
            z = zipfile.ZipFile(io.BytesIO(r.content))
            ham = z.read(z.namelist()[0]).decode()
            ilk = ham.split("\n", 1)[0]
            if kolon is not None and ilk[:1].isdigit():
                d = pd.read_csv(io.StringIO(ham), header=None); d.columns = kolon[:d.shape[1]]
            else:
                d = pd.read_csv(io.StringIO(ham))
                if kolon is not None: d.columns = kolon[:d.shape[1]]
            return d
        except Exception as e:
            if deneme == 3: log.append(f"hata {url}: {str(e)[:80]}")
            time.sleep(2 * (deneme + 1))
    return None


def gunler(a, b):
    d = a
    while d <= b:
        yield d; d += dt.timedelta(days=1)


# (a) metrik
M = []
for s in ["BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT", "DOGEUSDT"]:
    urls = [f"{K}/futures/um/daily/metrics/{s}/{s}-metrics-{g}.zip" for g in gunler(dt.date(2021, 12, 1), dt.date(2026, 12, 4))]
    with ThreadPoolExecutor(16) as ex:
        P = [x for x in ex.map(zip_df, urls) if x is not None]
    if P:
        d = pd.concat(P, ignore_index=True)
        d["t"] = (pd.to_datetime(d["create_time"]).astype("int64") // 10**9).astype("int64")
        for c in d.columns:
            if c not in ("t", "create_time", "symbol"): d[c] = pd.to_numeric(d[c], errors="coerce").astype("float32")
        d.drop(columns=["create_time"]).to_parquet(f"sonuc/trend/metrik_{s}.parquet", index=False, compression="zstd")
    log.append(f"metrik {s}: {len(P)}/{len(urls)} gün"); print(log[-1], flush=True)

# (b) BTC 1 dk
for pazar, ad in (("futures/um", "perp"), ("spot", "spot")):
    P = [zip_df(f"{K}/{pazar}/daily/klines/BTCUSDT/1m/BTCUSDT-1m-{g}.zip", KL) for g in gunler(dt.date(2026, 11, 25), dt.date(2026, 12, 4))]
    P = [x for x in P if x is not None]
    log.append(f"btc 1m {ad}: {len(P)} gün")
    if P: pd.concat(P, ignore_index=True).drop(columns=["yoksay"], errors="ignore").to_parquet(f"sonuc/trend/btc_1m_{ad}.parquet", index=False)

# (c) 20 perp 1 s, Aralık başı
P = []
for s in SEMBOL20:
    for g in gunler(dt.date(2026, 12, 1), dt.date(2026, 12, 4)):
        x = zip_df(f"{K}/futures/um/daily/klines/{s}/1h/{s}-1h-{g}.zip", KL)
        if x is not None: x["sembol"] = s; P.append(x)
log.append(f"aralık 1 s: {len(P)} dosya")
if P: pd.concat(P, ignore_index=True).drop(columns=["yoksay"], errors="ignore").to_parquet("sonuc/trend/perp_1h_aralik.parquet", index=False)
open("sonuc/trend/log.txt", "w").write("\n".join(log))
print("\n".join(log))

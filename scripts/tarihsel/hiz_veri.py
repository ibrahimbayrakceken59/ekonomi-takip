"""K-HIZ-1 verisi: Binance arşivi — perp 1 dk (6 OI'li coin) ve premiumIndexKlines 1 dk (20 coin), 2022-01 – 2026-11. Çıktı: sonuc/hiz/"""
import io, os, zipfile, warnings, pandas as pd, requests
warnings.filterwarnings("ignore")
O = "sonuc/hiz"; os.makedirs(O, exist_ok=True); S = requests.Session(); K = "https://data.binance.vision/data/futures/um/monthly"
AYLAR = [f"{y}-{m:02d}" for y in range(2022, 2027) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-11"]
COIN6 = ["BTC", "ETH", "BNB", "SOL", "XRP", "DOGE"]
COIN20 = COIN6 + ["ADA", "AVAX", "LINK", "LTC", "DOT", "TRX", "BCH", "NEAR", "APT", "ARB", "OP", "SUI", "FIL", "ATOM"]
def zipcsv(u):
    r = S.get(u, timeout=120)
    if r.status_code != 200: return None
    z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]), header=None)
    if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
    x = x.iloc[:, :5].astype(float); x.columns = ["t", "o", "h", "l", "c"]; x["t"] = (x.t // 1000).astype("int64"); return x
log = []
for c in COIN6:
    P = [x for x in (zipcsv(f"{K}/klines/{c}USDT/1m/{c}USDT-1m-{a}.zip") for a in AYLAR) if x is not None]
    pd.concat(P).drop_duplicates("t").to_parquet(f"{O}/perp1m_{c}.parquet", index=False, compression="zstd"); log.append(f"perp1m {c}: {sum(len(p) for p in P)}")
    print(log[-1], flush=True)
for c in COIN20:
    P = [x for x in (zipcsv(f"{K}/premiumIndexKlines/{c}USDT/1m/{c}USDT-1m-{a}.zip") for a in AYLAR) if x is not None]
    if P: pd.concat(P).drop_duplicates("t").to_parquet(f"{O}/prim1m_{c}.parquet", index=False, compression="zstd")
    log.append(f"prim1m {c}: {sum(len(p) for p in P)}"); print(log[-1], flush=True)
open(f"{O}/log.txt", "w").write("\n".join(log))

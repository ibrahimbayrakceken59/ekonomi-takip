"""K-AKIS-2 verisi: Binance USDT-M 1 dk mumlar (taker alış hacmi dahil = gerçek agresif akış, dakika toplu), BTC/ETH/SOL, 2023-01 – 2026-11.
Çıktı: sonuc/dakika/<SEMBOL>_<YIL>.parquet (t,o,h,l,c,v,bv; float32), log.txt"""
import io, os, time, zipfile, requests, numpy as np, pandas as pd
O = "sonuc/dakika"; os.makedirs(O, exist_ok=True); S = requests.Session(); log = []
AYLAR = [f"{y}-{m:02d}" for y in range(2023, 2027) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-11"]
for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
    P = []
    for a in AYLAR:
        u = f"https://data.binance.vision/data/futures/um/monthly/klines/{s}/1m/{s}-1m-{a}.zip"
        for d in range(3):
            try:
                r = S.get(u, timeout=180)
                if r.status_code == 404: log.append(f"yok {s} {a}"); break
                r.raise_for_status()
                z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5, 9])
                if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
                x = x.astype(float); x.columns = ["t", "o", "h", "l", "c", "v", "bv"]
                t = x.t.astype("int64").to_numpy(); x["t"] = np.where(t > 1e14, t // 10**6, t // 1000)
                P.append(x); break
            except Exception as e:
                if d == 2: log.append(f"hata {s} {a}: {str(e)[:80]}")
                time.sleep(3)
    D = pd.concat(P).drop_duplicates("t").sort_values("t")
    D["yil"] = pd.to_datetime(D.t, unit="s").dt.year
    for y, x in D.groupby("yil"):
        x = x.drop(columns="yil"); x[["o", "h", "l", "c", "v", "bv"]] = x[["o", "h", "l", "c", "v", "bv"]].astype("float32")
        x.to_parquet(f"{O}/{s}_{y}.parquet", index=False, compression="zstd")
    log.append(f"{s}: {len(D):,} dk, {len(P)} ay"); print(log[-1], flush=True)
open(f"{O}/log.txt", "w").write("\n".join(log))

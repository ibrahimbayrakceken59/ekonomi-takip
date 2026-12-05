"""K-AKIS-1 yöntem 16 verisi: Binance USDT-M bookDepth günlük arşivi (gerçek defter derinliği), BTCUSDT ve ETHUSDT, 2023-01-01 – 2026-11-30.
±%1 içindeki alış/satış derinliğinden saatlik dengesizlik. Çıktı: sonuc/defter/{defter_saatlik.parquet, log.txt}"""
import io, os, time, zipfile, datetime as dt, requests, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
O = "sonuc/defter"; os.makedirs(O, exist_ok=True); S = requests.Session(); log = []


def gun(arg):
    s, g = arg
    u = f"https://data.binance.vision/data/futures/um/daily/bookDepth/{s}/{s}-bookDepth-{g}.zip"
    for d in range(3):
        try:
            r = S.get(u, timeout=60)
            if r.status_code == 404: return None
            r.raise_for_status()
            z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]))
            x.columns = [c.strip().lower() for c in x.columns]
            x["t"] = pd.to_datetime(x["timestamp"]).astype("int64") // 10**9
            p = x.pivot_table(index="t", columns="percentage", values="depth", aggfunc="last")
            if -1 not in p.columns or 1 not in p.columns: return ("kolon", s, g, list(p.columns)[:12])
            imb = (p[-1] - p[1]) / (p[-1] + p[1])
            h = imb.groupby(imb.index // 3600 * 3600).agg(["last", "mean", "size"])
            h.columns = ["imb_son", "imb_ort", "n"]; h["sembol"] = s
            return h.reset_index()
        except Exception as e:
            if d == 2: return ("hata", s, g, str(e)[:80])
            time.sleep(2)


isler = [(s, str(dt.date(2023, 1, 1) + dt.timedelta(days=i))) for s in ("BTCUSDT", "ETHUSDT") for i in range((dt.date(2026, 11, 30) - dt.date(2023, 1, 1)).days + 1)]
with ThreadPoolExecutor(12) as ex:
    R = list(ex.map(gun, isler))
ok = [r for r in R if isinstance(r, pd.DataFrame)]
log.append(f"gün dosyası {len(isler)}, okunan {len(ok)}, yok {sum(r is None for r in R)}, sorunlu {sum(isinstance(r, tuple) for r in R)}")
log += [str(r) for r in R if isinstance(r, tuple)][:10]
if ok: pd.concat(ok, ignore_index=True).to_parquet(f"{O}/defter_saatlik.parquet", index=False)
open(f"{O}/log.txt", "w").write("\n".join(log)); print("\n".join(log))

"""Deribit DVOL günlük (BTC, ETH) 2021-04 → bugün. Çıktı: sonuc/deribit/dvol.csv"""
import os, time, requests, pandas as pd
O = "sonuc/deribit"; os.makedirs(O, exist_ok=True); S = requests.Session(); rows = []
for cur in ("BTC", "ETH"):
    t0 = int(pd.Timestamp("2021-04-01").value // 10**6); t1 = int(time.time() * 1000)
    while t0 < t1:
        e = min(t1, t0 + 900 * 86400000)
        r = S.get("https://www.deribit.com/api/v2/public/get_volatility_index_data", params=dict(currency=cur, start_timestamp=t0, end_timestamp=e, resolution="1D"), timeout=30).json()
        for x in r["result"]["data"]: rows.append((cur, x[0], x[1], x[2], x[3], x[4]))
        t0 = e; time.sleep(0.5)
d = pd.DataFrame(rows, columns=["para", "t", "acilis", "yuksek", "dusuk", "kapanis"]).drop_duplicates(["para", "t"]).sort_values(["para", "t"])
d.to_csv(f"{O}/dvol.csv", index=False); print(d.groupby("para").agg(n=("t", "size"), ilk=("t", "min"), son=("t", "max")))

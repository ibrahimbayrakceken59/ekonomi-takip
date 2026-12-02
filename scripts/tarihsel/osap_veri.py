"""Mekanizma meta-analizi verisi: Open Source Asset Pricing (Chen–Zimmermann) orijinal-makale yapısında uzun-kısa aylık getiriler + belge.
Çıktı: sonuc/osap/port_op.csv.gz, sonuc/osap/SignalDoc.csv"""
import os, requests, pandas as pd
O = "sonuc/osap"; os.makedirs(O, exist_ok=True)
open(f"{O}/SignalDoc.csv", "wb").write(requests.get("https://raw.githubusercontent.com/OpenSourceAP/CrossSection/master/SignalDoc.csv", timeout=60).content)
import openassetpricing as oap
o = oap.OpenAP()
try:
    print(o.list_port() if hasattr(o, "list_port") else "")
except Exception as e:
    print("list_port", e)
d = o.dl_port("op", "pandas")
print(d.shape, d.columns.tolist()[:10]); d.to_csv(f"{O}/port_op.csv.gz", index=False, compression="gzip")

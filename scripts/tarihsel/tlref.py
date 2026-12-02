"""Nakit: TLREF (BIST gecelik referans faiz) ve 1 aya kadar mevduat faizi, EVDS -> sonuc/nakit/"""
import os, pandas as pd
from ekotakip.connectors.evds import evds_cek
os.makedirs("sonuc/nakit", exist_ok=True)
for kod in ("TP.BISTTLREF.ORAN", "TP.TRY.MT01", "TP.TRY.MT02", "TP.TRY.MT03", "TP.APIFON4"):
    try:
        s = evds_cek(kod, "2019-01-01")
        s.to_csv(f"sonuc/nakit/{kod}.csv"); print(kod, len(s), s.tail(2).to_dict() if hasattr(s, "tail") else "")
    except Exception as e:
        print(kod, "hata", type(e).__name__, str(e)[:200])

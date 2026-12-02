"""FRED Brent (DCOILBRENTEU) günlük → sonuc/brent.csv (F21)."""
import os, requests, pandas as pd
r = requests.get("https://api.stlouisfed.org/fred/series/observations", params={"series_id": "DCOILBRENTEU", "api_key": os.environ["FRED_API_KEY"],
                 "file_type": "json", "observation_start": "2007-01-01"}, timeout=60)
o = pd.DataFrame(r.json()["observations"])[["date", "value"]]
o = o[o.value != "."]; os.makedirs("sonuc", exist_ok=True); o.to_csv("sonuc/brent.csv", index=False); print(len(o), o.tail(2))

"""USGS deprem servisi (anahtarsız): Türkiye ve çevresinde M≥6 depremlerin günlük sayısı."""
import requests, pandas as pd

def usgs_cek(baslangic):
    p = {"format": "geojson", "starttime": baslangic, "minmagnitude": 6,
         "minlatitude": 35, "maxlatitude": 43, "minlongitude": 25, "maxlongitude": 45}
    r = requests.get("https://earthquake.usgs.gov/fdsnws/event/1/query", params=p, timeout=60)
    r.raise_for_status()
    gunler = [pd.to_datetime(f["properties"]["time"], unit="ms").normalize() for f in r.json()["features"]]
    idx = pd.date_range(baslangic, pd.Timestamp.utcnow().tz_localize(None).normalize(), freq="D")
    s = pd.Series(0.0, index=idx)
    for g in gunler:
        if g in s.index:
            s[g] += 1
    return s

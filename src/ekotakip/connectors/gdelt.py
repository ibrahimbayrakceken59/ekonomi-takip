"""GDELT DOC 2.0 API (ücretsiz, anahtarsız): bir konunun haber hacmi ya da ortalama tonu (günlük)."""
import time, requests, pandas as pd

def gdelt_cek(sorgu, tur="vol", gun=180):
    mod = "timelinevolraw" if tur in ("vol",) else "timelinetone"
    params = {"query": sorgu, "mode": mod, "format": "json", "timespan": f"{gun}d", "timelinesmooth": 0}
    r = requests.get("https://api.gdeltproject.org/api/v2/doc/doc", params=params, timeout=60,
                     headers={"User-Agent": "ekotakip/1.0"})
    time.sleep(6)                                    # GDELT hız sınırı
    r.raise_for_status()
    js = r.json()
    tl = js.get("timeline", [])
    if not tl:
        return pd.Series(dtype=float)
    data = tl[0].get("data", [])
    s = pd.Series({pd.to_datetime(d["date"][:8]): float(d["value"]) for d in data})
    return s.sort_index()

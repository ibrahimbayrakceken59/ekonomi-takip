"""GDELT DOC 2.0 API (ücretsiz, anahtarsız): bir konunun haber hacmi ya da ortalama tonu (günlük).
GDELT sık isteklerde boş ya da JSON olmayan yanıt döndürür; bu yüzden bekleyerek 4 kez, artan beklemeyle denenir."""
import time, requests, pandas as pd


def gdelt_cek(sorgu, tur="vol", gun=90):
    mod = "timelinevolraw" if tur == "vol" else "timelinetone"
    params = {"query": sorgu, "mode": mod, "format": "json", "timespan": f"{gun}d", "timelinesmooth": 0}
    son = None
    for deneme in range(4):
        time.sleep(20 + 40 * deneme)                   # GDELT paylaşılan bulut IP'lerini sıkı sınırlıyor
        try:
            r = requests.get("https://api.gdeltproject.org/api/v2/doc/doc", params=params, timeout=(15, 60),
                             headers={"User-Agent": "Mozilla/5.0 (ekotakip)"})
            if r.status_code != 200:
                son = f"HTTP {r.status_code}"; continue
            try:
                js = r.json()
            except ValueError:
                son = "JSON olmayan yanıt (hız sınırı)"; continue
            tl = js.get("timeline", [])
            if not tl:
                return pd.Series(dtype=float)
            data = tl[0].get("data", [])
            return pd.Series({pd.to_datetime(d["date"][:8]): float(d["value"]) for d in data}).sort_index()
        except requests.RequestException as e:
            son = type(e).__name__
    raise RuntimeError(f"GDELT yanıt vermedi ({son})")

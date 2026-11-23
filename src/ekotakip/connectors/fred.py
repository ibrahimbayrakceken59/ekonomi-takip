"""FRED (St. Louis Fed).
Öncelik: resmi API (FRED_API_KEY ücretsiz anahtarı tanımlıysa). Yoksa anahtarsız CSV indirme denenir.
Her istek 3 kez denenir; FRED bazen bulut sunucularına yavaş yanıt verir."""
import io, os, time, requests, pandas as pd

UA = {"User-Agent": "Mozilla/5.0 (ekotakip; +https://github.com)"}


def _istek(url, params=None):
    son = None
    for deneme in range(3):
        try:
            r = requests.get(url, params=params, headers=UA, timeout=(15, 90))
            if r.status_code == 200:
                return r
            son = f"HTTP {r.status_code}"
            if r.status_code in (400, 401, 403, 404):
                break
        except requests.RequestException as e:
            son = f"{type(e).__name__}"
        time.sleep(5 * (deneme + 1))
    raise RuntimeError(f"FRED yanıt vermedi ({son})")


def fred_cek(seri_id, baslangic):
    anahtar = os.environ.get("FRED_API_KEY", "").strip()
    if anahtar:
        r = _istek("https://api.stlouisfed.org/fred/series/observations",
                   {"series_id": seri_id, "api_key": anahtar, "file_type": "json", "observation_start": baslangic})
        gozlem = r.json().get("observations", [])
        s = pd.Series({pd.Timestamp(o["date"]): pd.to_numeric(o["value"], errors="coerce") for o in gozlem}, dtype=float)
        return s.dropna().sort_index()
    r = _istek(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={seri_id}&cosd={baslangic}")
    df = pd.read_csv(io.StringIO(r.text))
    df.columns = ["tarih", "deger"]
    df["deger"] = pd.to_numeric(df["deger"], errors="coerce")
    df = df.dropna()
    return pd.Series(df["deger"].values, index=pd.to_datetime(df["tarih"]))

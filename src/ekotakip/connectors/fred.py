"""FRED: anahtarsız CSV indirme (fredgraph.csv). Günlük/haftalık/aylık ABD serileri."""
import io, requests, pandas as pd

def fred_cek(seri_id, baslangic):
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={seri_id}&cosd={baslangic}"
    r = requests.get(url, timeout=60, headers={"User-Agent": "ekotakip/1.0"})
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text))
    df.columns = ["tarih", "deger"]
    df["deger"] = pd.to_numeric(df["deger"], errors="coerce")
    s = df.dropna().set_index(pd.to_datetime(df.dropna()["tarih"]))["deger"]
    return s

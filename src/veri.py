"""Veri toplama: Yahoo fiyatları ve Google News haftalık haber sayıları.
Hata sistemi durdurmaz: alınamayan sembol ya da arama boş döner ve raporda belirtilir."""
import time
import urllib.parse
import xml.etree.ElementTree as ET

import pandas as pd
import requests

BASLANGIC = "2012-01-01"


def fiyat_cek(sembol, baslangic=BASLANGIC):
    try:
        import yfinance as yf
        df = yf.download(sembol, start=baslangic, progress=False, auto_adjust=True, threads=False)
    except Exception as e:                                   # ağ, sembol, kütüphane hatası
        print(f"UYARI: {sembol} alınamadı: {type(e).__name__}")
        return pd.Series(dtype=float)
    if df is None or df.empty:
        return pd.Series(dtype=float)
    c = df["Close"]
    if isinstance(c, pd.DataFrame):
        c = c.iloc[:, 0]
    c.index = pd.to_datetime(c.index).tz_localize(None)
    c = c[~c.index.duplicated(keep="last")].sort_index()
    return c.dropna().astype(float)


def haber_say(sorgu, dil="en", gun=7):
    """Google News RSS'te son `gun` gündeki haber sayısı (en fazla ~100). Alınamazsa None."""
    hl, gl, ceid = ("tr", "TR", "TR:tr") if dil == "tr" else ("en-US", "US", "US:en")
    q = urllib.parse.quote(f'"{sorgu}" when:{gun}d')
    url = f"https://news.google.com/rss/search?q={q}&hl={hl}&gl={gl}&ceid={ceid}"
    for deneme in range(2):
        try:
            r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0 (firsat-radari)"})
            if r.status_code == 200:
                return len(ET.fromstring(r.content).findall(".//item"))
        except (requests.RequestException, ET.ParseError):
            pass
        time.sleep(3 * (deneme + 1))
    return None

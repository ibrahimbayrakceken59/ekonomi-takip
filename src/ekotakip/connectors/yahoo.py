"""Yahoo Finance (yfinance, resmi olmayan ücretsiz erişim). Günlük kapanışlar; gün içi veri gecikmelidir."""
import pandas as pd

def yahoo_cek(sembol, baslangic):
    import yfinance as yf
    df = yf.download(sembol, start=baslangic, progress=False, auto_adjust=False, threads=False)
    if df is None or df.empty:
        return pd.Series(dtype=float)
    c = df["Close"]
    if isinstance(c, pd.DataFrame):
        c = c.iloc[:, 0]
    c.index = pd.to_datetime(c.index).tz_localize(None)
    return c.dropna().astype(float)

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
    return sicrama_ayikla(c.dropna().astype(float))


def sicrama_ayikla(s, esik=0.15):
    """Bir gün %15'ten fazla sıçrayıp ertesi gün geri dönen değerler veri hatasıdır, çıkarılır."""
    import numpy as np
    if len(s) < 3:
        return s
    r = np.log(s).diff()
    hatali = (r.abs() > esik) & (r.shift(-1).abs() > esik) & (np.sign(r) != np.sign(r.shift(-1)))
    return s[~hatali]

"""Eş zamanlı sinyallerde öncelik anahtarı (GPT 5 Ara: metin sıralama hatası düzeltmesi). Sayısal sıralama; yüksek skor önce."""
import numpy as np, pandas as pd


def sira_anahtari(df, skor, grup="t_giris"):
    """Her grup (aynı giriş anı) içinde skora göre AZALAN sıra numarası; portföy fonksiyonunun metin sıralamasıyla uyumlu sıfır dolgulu metin."""
    r = df.groupby(grup)[skor].rank(method="first", ascending=False).astype(int)
    return r.map(lambda v: f"{v:06d}")


def gecmis_olcek(df, skor="tahmin", strat="strat", ay="ay"):
    """Strateji içi ölçek: her ay için yalnız ÖNCEKİ aylardaki tahminlerin standart sapması (o anda bilinen)."""
    out = pd.Series(np.nan, index=df.index)
    for a, x in df.groupby(strat):
        aylar = sorted(x[ay].unique())
        for m in aylar:
            onceki = x.loc[x[ay] < m, skor]
            if len(onceki) >= 50:
                out.loc[x.index[x[ay] == m]] = df.loc[x.index[x[ay] == m], skor] / onceki.std()
    return out

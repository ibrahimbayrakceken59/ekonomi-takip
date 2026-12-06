"""K-REJIM-1b-ILERI (ii) için çift sayımsız MTM (eleştiri 2026-12-05-2 önemli 4; 6 Aralık 2026 otonom oturum, ileri veri okunmadan).

Dondurulmuş 1b motoru (`scripts/kazanc/k_rejim_1b.py` @ 26002a3, `portfoy(..., mtm=True)`) işlem SEÇİMİ ve BOYUTU için aynen kullanılır;
bu dosya yalnız seçilmiş işlemler tablosundan (`portfoy(...)["islem"]`) saatlik özkaynak eğrisini yeniden kurar.
Dondurulmuş motordaki hata: çıkış saatinin saat diliminde hem gerçekleşen getiri (nom × net) hem son açık işaretleme eklenir.
Düzeltme: gerçekleşen getiri çıkışı içeren saat diliminden itibaren; açık işaretleme yalnız o dilimden ÖNCEKİ dilimlerde.
Dondurulmuş motor değiştirilmez.
"""
import numpy as np
import pandas as pd


def mtm_cift_sayimsiz(A, E_giris, CL, SAAT, yon_mal, mal_kat=1.0, baslangic=1000.0):
    """A: seçilmiş işlemler (sütunlar: j, tg, tc, sembol, yon, nom, net; zamanlar UNIX saniye).
    E_giris: j → giriş fiyatı (dondurulmuşta x.E.iloc[j]). CL: sembol → (mum açılış zamanları [s], kapanışlar).
    SAAT: saatlik ızgara (UNIX s, artan). yon_mal: dondurulmuş motorun YON_MAL sabiti. Dönüş: saatlik özkaynak pd.Series."""
    SAAT = np.asarray(SAAT)
    gercek = np.zeros(len(SAAT)); acikd = np.zeros(len(SAAT))
    for r in A.itertuples():
        ti, cc = CL[r.sembol]
        i0 = np.searchsorted(SAAT, r.tc)          # çıkışı içeren/izleyen ilk ızgara dilimi
        gercek[i0:] += r.nom * r.net
        a, b = np.searchsorted(ti, r.tg), np.searchsorted(ti, r.tc)
        if b > a:
            E0 = E_giris[int(r.j)]
            u = r.nom * (r.yon * (cc[a:b] / E0 - 1) - yon_mal * mal_kat)
            k = np.searchsorted(SAAT, ti[a:b] + 3600)
            m = k < i0                              # düzeltme: çıkış dilimi ve sonrası açık işaretleme almaz
            np.add.at(acikd, k[m], u[m])
    return pd.Series(baslangic + gercek + acikd, index=pd.to_datetime(SAAT, unit="s"))


def haftalik_log_getiri(e, baslangic, bitis, baslangic_ozk=1000.0):
    """Takvim haftası (pazartesi 00:00 – pazar 23:00 UTC) son saatlik değerleri; ilk hafta dönem başlangıç özkaynağına göre.
    baslangic/bitis: pd.Timestamp (UTC, saf). Yalnız [baslangic, bitis] içindeki saatler."""
    e = e[(e.index >= baslangic) & (e.index <= bitis)]
    h = e.resample("W-SUN").last().dropna()
    onceki = pd.concat([pd.Series([baslangic_ozk]), pd.Series(h.values[:-1])], ignore_index=True)
    return pd.Series(np.log(h.values / onceki.values), index=h.index)

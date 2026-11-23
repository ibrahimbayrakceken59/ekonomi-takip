"""Simüle veri üretici. Gerçek veri değildir; sadece sistemin uçtan uca çalıştığını sınamak içindir.
Gizli iki etken (küresel stres, yerel sıkılık) değişkenleri ve fiyatları birlikte sürer."""
import numpy as np, pandas as pd
from .ayarlar import ayarlar, degiskenler
from .topla import seri_adi

FREK = {"Sn": "B", "G": "B", "H": "W-FRI", "A": "MS", "Ç": "QS", "Y": "YS", "O": "B"}


def demo_veri(depo, tohum=7):
    rng = np.random.default_rng(tohum)
    a = ayarlar(); idx = pd.bdate_range(a["baslangic_tarihi"], pd.Timestamp.today().normalize())
    n = len(idx)
    stres = pd.Series(np.zeros(n), index=idx); sikilik = stres.copy()
    for i in range(1, n):
        stres.iloc[i] = 0.995 * stres.iloc[i - 1] + rng.normal(0, 0.08) + (rng.random() < 0.002) * 2.5
        sikilik.iloc[i] = 0.998 * sikilik.iloc[i - 1] + rng.normal(0, 0.04)
    faktor_etken = {"F1": -0.5 * stres, "F2": stres, "F3": 0.3 * stres, "F4": sikilik, "F5": -0.4 * sikilik,
                    "F6": sikilik - 0.5 * stres, "F7": sikilik - stres, "F8": 0.6 * sikilik, "F9": -sikilik,
                    "F10": 0.8 * stres, "F11": -0.5 * sikilik, "F12": stres}
    for v in degiskenler():
        if v["durum"] not in ("aktif", "aktif-kod-kesfi") or not v["faktor"]:
            continue
        et = faktor_etken.get(v["faktor"], stres * 0) * (v["isaret"] or 1)
        s = 10 + 3 * et + rng.normal(0, 1, n).cumsum() * 0.05 + rng.normal(0, 0.6, n)
        s = pd.Series(s, index=idx).resample(FREK.get(v["siklik"], "B")).last().dropna()
        if v["donusum"] in ("yoy", "mom", "chg20"):
            s = 100 * np.exp(s.cumsum() * 0.0005 + (s - 10) * 0.02)
        depo.yaz(seri_adi(v["no"]), s, "demo")
    # fiyatlar: stres ve gevşeklik kuru yükseltir
    r_usd = 0.0006 + 0.004 * stres.diff().fillna(0) - 0.0003 * sikilik + rng.normal(0, 0.006, n)
    usd = 2.6 * np.exp(r_usd.cumsum()); depo.yaz("a_usdtry", usd, "demo")
    r_bist = 0.0008 - 0.006 * stres.diff().fillna(0) + 0.0002 * sikilik + rng.normal(0, 0.013, n)
    depo.yaz("a_xu100", pd.Series(80 * np.exp(r_bist.cumsum()), index=idx), "demo")
    depo.yaz("v401", pd.Series(120 * np.exp((r_bist * 1.3).cumsum()), index=idx), "demo")
    r_gold = 0.0003 + 0.002 * stres.diff().fillna(0) + rng.normal(0, 0.009, n)
    depo.yaz("v81", pd.Series(1200 * np.exp(r_gold.cumsum()), index=idx), "demo")
    depo.yaz("v161", pd.Series(15 + 25 * (sikilik - sikilik.min()) / (sikilik.max() - sikilik.min() + 1e-9), index=idx)
             .resample("B").last(), "demo")

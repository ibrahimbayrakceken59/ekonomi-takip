import os, sys, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts", "kazanc"))
from sira import sira_anahtari, gecmis_olcek


def test_yuksek_skor_once():
    df = pd.DataFrame({"t_giris": [1, 1, 1], "tahmin": [0.10, 0.30, 0.90]})
    k = sira_anahtari(df, "tahmin")
    assert list(df.assign(k=k).sort_values("k").tahmin) == [0.90, 0.30, 0.10]


def test_eski_metin_siralama_hatasi_yeniden_uretilir():
    df = pd.DataFrame({"tahmin": [0.10, 0.30, 0.90]})
    eski = (-df.tahmin).map(lambda v: f"{v:+012.6f}")
    assert list(df.assign(k=eski).sort_values("k").tahmin) == [0.10, 0.30, 0.90]  # hata: küçük skor önce


def test_olcek_yalniz_gecmis():
    df = pd.DataFrame({"strat": ["a"] * 120, "ay": [1] * 60 + [2] * 60, "tahmin": list(range(60)) + [1000] * 60})
    o = gecmis_olcek(df)
    assert o[:60].isna().all() and abs(o.iloc[60] - 1000 / pd.Series(range(60)).std()) < 1e-9

import json, numpy as np, pandas as pd
from sanal import metin as T


def test_bicimler():
    assert T.para(1234.5) == "1.234,50 $" and T.para(-3.2, True) == "−3,20 $" and T.para(5, True) == "+5,00 $"
    assert T.yuzde(0.0123) == "+%1,23" and T.fiyat(43154.9) == "43.154,90" and T.fiyat(0.2588) == "0,2588"


def test_acilis_kapanis():
    a = T.acilis("P1", "BTC", 1, 43154.9, 86.31, 0.002, 1000, 200, 38321.6, 9.67)
    assert "BTC LONG" in a and "pozisyon 0,09×" in a and "hesap toplam 0,20×" in a and "riske edilen 9,67 $" in a and "−%11,20" in a
    k = T.kapanis("P1", "BTC", 1, 100, 98, -3.2, 200, 1000, -1.6, 12, "bosluk", True, True)
    assert "−3,20 $" in k and "pozisyona göre −%1,60" in k and "sermayeye göre −%0,32" in k and "fonlama bekleniyor" in k and "boşluk" in k


def test_gunluk_ozet():
    simdi = 1_800_000_000
    D = pd.DataFrame([dict(durum="acik", sembol="BTC", yon=1, giris=100.0, nominal=200.0, stop=95.0, giris_ts=simdi - 3600),
                      dict(durum="kapandi", sembol="ETH", yon=-1, giris=50.0, nominal=100.0, stop=52.0, giris_ts=simdi - 90000, cikis_ts=simdi - 7200, pnl=4.0, R=0.8, maliyet_usd=0.2)])
    A = pd.DataFrame({"ts": [simdi - 100000, simdi - 90000, simdi - 3600], "mtm": [1000.0, 1001.0, 1003.0]})
    o = T.portfoy_ozet("P1", "k=1", D, {"cuzdan": 1004.0, "raporlanan": [], "bekleyen": {}}, A, {"BTC": 110.0}, simdi)
    assert abs(o["mtm"] - 1024.0) < 1e-9 and abs(o["gunluk"] - 23.0) < 1e-9 and o["kapanan"] == 1 and o["son24_acilan"] == 1 and o["son24_kapanan"] == 1
    m = T.gunluk_metin([o, o], "05.12.2026 21:00")
    assert "Sermaye: 1.024,00 $" in m and "BTC L" in m and "sonraki eşik 30" in m
    o2 = T.portfoy_ozet("P1", "k=1", D, {"cuzdan": 1004.0}, A, {}, simdi)   # fiyat yok → son kayıt
    assert o2["mtm"] == 1003.0 and o2["fiyat_eksik"] == 1

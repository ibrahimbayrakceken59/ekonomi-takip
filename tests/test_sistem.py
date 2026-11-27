import json, pandas as pd, numpy as np, pytest
from ekotakip.ayarlar import degiskenler, ayarlar
from ekotakip.depo import Depo
from ekotakip.demo import demo_veri
from ekotakip import analiz, sinyal, uyari, test_motoru


def test_500_degisken_tam():
    v = degiskenler()
    assert len(v) == 500
    assert sorted(x["no"] for x in v) == list(range(1, 501))
    assert {x["katman"] for x in v} == {1, 2, 3}


@pytest.fixture(scope="module")
def sonuc(tmp_path_factory):
    d = Depo(tmp_path_factory.mktemp("db") / "t.db")
    demo_veri(d)
    return d, analiz.analiz_et(d)


def test_yayin_gecikmesi_gelecek_veri_yok(sonuc):
    d, s = sonuc
    # aylık TÜFE (no 181) panelde, ait olduğu tarihten en az 45 gün sonra görünmeli
    ham = s["ham"][181]
    ilk_ham = ham.index[1]
    gorunur = s["P"][181].first_valid_index()
    assert (gorunur - ilk_ham).days >= 45


def test_zskor_sadece_gecmis(sonuc):
    d, s = sonuc
    P = s["P"].copy()
    Z1 = analiz.zskor(P)
    P2 = P.copy(); P2.iloc[-50:] = P2.iloc[-50:] * 10     # geleceği boz
    Z2 = analiz.zskor(P2)
    pd.testing.assert_frame_equal(Z1.iloc[:-50], Z2.iloc[:-50])


def test_rejim_olasiliklari_toplam_bir(sonuc):
    d, s = sonuc
    assert np.allclose(s["R"].sum(axis=1).dropna(), 1.0)


def test_sinyal_12_alan(sonuc):
    d, s = sonuc
    for x in sinyal.sinyaller(s, {}):
        for alan in ["varlik_adi", "zaman", "degiskenler", "neden", "rejim_adi", "yon", "ufuk_aciklama",
                     "hedef", "gecersizlik", "risk_getiri", "tarihsel_olasilik", "oznel_guven", "gecersiz_kilar"]:
            assert alan in x
        assert x["sinif"] in ("ÇOK GÜÇLÜ FIRSAT", "GÜÇLÜ FIRSAT", "İZLEME", "RİSK UYARISI", "SİNYAL YOK")
        assert "Yetersiz veri" in x["hedef"]        # istatistik yoksa hedef uydurulmaz


def test_tek_faktorle_guclu_sinyal_olmaz():
    a = ayarlar()
    sinif, _ = sinyal.siniflandir(3.0, {"F2": 3.0, "F4": 0.0}, a)
    assert sinif not in ("GÜÇLÜ FIRSAT", "ÇOK GÜÇLÜ FIRSAT")


def test_backtest_maliyet_ve_ciktilar(sonuc):
    d, s = sonuc
    ist, rap = test_motoru.calistir(s)
    assert rap and all("kacirma_orani" in r for r in rap)
    assert any(k.endswith("GÜÇLÜ FIRSAT") for k in ist)


def test_uyari_ve_iliski(sonuc):
    d, s = sonuc
    assert isinstance(uyari.erken_uyarilar(s), list)
    il = uyari.iliski_analizi(s)
    assert len(il) == len(uyari.ILISKILER)


def test_backtest_sakli_donemi_hesaplamaz_ve_islem_kaydi_verir(sonuc):
    d, s = sonuc
    L = []
    test_motoru.calistir(s, islemler=L)
    assert L, "işlem düzeyi kayıt üretilmeli"
    assert all(x["donem"] == "gelistirme" and x["tarih"] < pd.Timestamp("2022-01-01") for x in L)
    x = L[0]
    for alan in ("ham_getiri", "mevduat", "fazla_getiri", "maliyet", "net", "yon", "sinif"):
        assert alan in x
    assert abs(x["fazla_getiri"] - (x["ham_getiri"] - x["mevduat"])) < 1e-9


def test_backtest_cikis_gunu_sakli_sinirdan_once(sonuc):
    d, s = sonuc
    L = []
    test_motoru.calistir(s, islemler=L)
    fidx = s["fiyat"]["a_xu100"].index
    for x in L:
        if x["varlik"] == "xu100":
            i = fidx.searchsorted(x["tarih"]) + 1 + (20 if x["ufuk"] == "haftalik" else 5)
            assert fidx[min(i, len(fidx) - 1)] < pd.Timestamp("2022-01-01")

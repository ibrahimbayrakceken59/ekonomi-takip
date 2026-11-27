"""Tam Maliyet Tarayıcısı testleri (internetsiz)."""
import pandas as pd
import pytest

from ithalat import analiz, comtrade


CFG = {"turkiye": 792, "kaynaklar": {156: "Çin", 276: "Almanya"}, "ithalat_ortaklari": {156: "Çin", 368: "Irak"},
       "navlun_usd_kg": {156: 0.3, 276: 0.2}, "sigorta_orani": 0.0,
       "filtre": {"tr_ithalat_min_usd": 1_000_000, "kaynak_ihracat_min_usd": 1_000_000, "min_kg": 1000, "kisa_liste": 10},
       "duzenlemeye_tabi_fasillar": {"87": "taşıtlar"}, "duzenlemeye_tabi_kodlar": {}}


def _df(rows, partner=0, flow="M"):
    return pd.DataFrame([{"reporterCode": 0, "partnerCode": partner, "flowCode": flow, "cmdCode": k, "cmdDesc": k,
                          "primaryValue": v, "netWgt": w, "qty": w, "qtyUnitAbbr": "kg", "period": 2025} for k, v, w in rows])


def test_vergi_payi_ve_en_ucuz_kaynak():
    tr = _df([("392690", 10_000_000, 1_000_000), ("870899", 10_000_000, 1_000_000)])          # TR 10 $/kg
    cin = _df([("392690", 50_000_000, 10_000_000), ("870899", 50_000_000, 10_000_000)], flow="X")  # Çin 5 $/kg
    alm = _df([("392690", 90_000_000, 10_000_000)], flow="X")                                 # Almanya 9 $/kg
    T = analiz.tablo(tr, pd.DataFrame(), {156: cin, 276: alm}, CFG)
    r = T.loc["392690"]
    assert r["en_ucuz_kaynak"] == "156"
    assert r["inis"] == pytest.approx(5.3)
    assert r["vergi_payi"] == pytest.approx(10 / 5.3 - 1)
    K = analiz.kisa_liste(T, CFG)
    assert "392690" in K.index and "870899" not in K.index        # 87: düzenlemeye tabi, listeye girmez


def test_kucuk_pazar_elenir():
    tr = _df([("392690", 500_000, 100_000)])
    cin = _df([("392690", 50_000_000, 10_000_000)], flow="X")
    assert analiz.tablo(tr, pd.DataFrame(), {156: cin}, CFG).empty


def test_araci_orani():
    tr = _df([("940540", 20_000_000, 1_000_000)])
    ortak = _df([("940540", 8_000_000, 400_000)], partner=156)                               # TR Çin'den 20 $/kg
    cin = _df([("940540", 100_000_000, 10_000_000)], flow="X")                                 # Çin dünyaya 10 $/kg
    T = analiz.tablo(tr, ortak, {156: cin}, CFG)
    assert T.loc["940540", "araci_orani"] == pytest.approx(2.0)
    assert "940540" in analiz.araci_listesi(T).index


def test_anahtar_yoksa_hata(monkeypatch):
    monkeypatch.delenv("COMTRADE_KEY", raising=False)
    with pytest.raises(comtrade.AnahtarYok):
        comtrade.cek(792, [0], "M", 2025)


def test_uctan_uca_demo(tmp_path, monkeypatch):
    import ithalat.__main__ as m
    monkeypatch.setattr(m, "DATA", tmp_path / "d"); monkeypatch.setattr(m, "RAPOR", tmp_path / "r")
    rapor, mesaj = m.calistir(m._demo_cek, bildir=False)
    assert rapor["taranan_kod"] > 1000 and len(rapor["kisa_liste"]) > 0
    assert "TAM MALİYET" in mesaj

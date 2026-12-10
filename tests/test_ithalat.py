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
    ortak = _df([("392690", 2_000_000, 200_000), ("870899", 2_000_000, 200_000)], partner=156)   # Türkiye Çin'den %20 alıyor
    T = analiz.tablo(tr, ortak, {156: cin, 276: alm}, CFG)
    r = T.loc["392690"]
    assert r["en_ucuz_kaynak"] == "156"
    assert r["inis"] == pytest.approx(5.3)
    assert r["vergi_payi"] == pytest.approx(10 / 5.3 - 1)
    K = analiz.kisa_liste(T, CFG)
    assert "392690" in K.index and "870899" not in K.index        # 87: düzenlemeye tabi



def test_kisa_liste_filtreleri():
    tr = _df([("853669", 10_000_000, 1_000_000), ("870899", 10_000_000, 1_000_000), ("392690", 10_000_000, 1_000_000),
              ("848180", 10_000_000, 1_000_000)])
    tr.loc[tr.cmdCode == "392690", "cmdDesc"] = "Plastics; other articles n.e.c. in chapter 39"
    ortak = _df([("853669", 2_000_000, 200_000), ("870899", 2_000_000, 200_000), ("392690", 2_000_000, 200_000),
                 ("848180", 100_000, 10_000)], partner=156)                                   # 848180: Çin payı %1
    cin = _df([(k, 50_000_000, 10_000_000) for k in ("853669", "870899", "392690", "848180")], flow="X")
    T = analiz.tablo(tr, ortak, {156: cin}, CFG)
    K = analiz.kisa_liste(T, CFG)
    assert list(K.index) == ["853669"]          # 87 düzenlemeye tabi, 392690 sepet kod, 848180 Çin payı düşük
    assert T.loc["853669", "ad"] == "Priz ve fişler" and bool(T.loc["853669", "insaat"])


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
    assert "İthalat Fırsatları" in mesaj


def test_ayni_kaynak_adet_karsilastirmasi():
    """Türkiye aynı Çin malına adet başı Avrupa'nın 2 katını ödüyorsa listede çıkmalı; adet verisi kiloya tercih edilir."""
    tr = _df([("850760", 50_000_000, 1_000_000)])
    ortak = _df([("850760", 20_000_000, 400_000)], partner=156)
    ortak["qty"] = 100_000; ortak["qtyUnitAbbr"] = "u"                                       # 200 $/adet
    cin = _df([("850760", 500_000_000, 50_000_000)], flow="X")
    cin_ortak = pd.concat([_df([("850760", 30_000_000, 1_200_000)], partner=276, flow="X"),
                           _df([("850760", 10_000_000, 400_000)], partner=380, flow="X")])
    cin_ortak["qty"] = 200_000; cin_ortak["qtyUnitAbbr"] = "u"                                # 2 satır x 200 bin adet, 40 milyon $: 100 $/adet; iki tarafta da 4 kg/adet
    T = analiz.tablo(tr, ortak, {156: cin}, CFG, cin_ortak)
    assert T.loc["850760", "avrupa_birim"] == "adet"
    assert T.loc["850760", "avrupa_farki"] == pytest.approx(2.0)
    assert "850760" in analiz.avrupa_listesi(T).index


def test_yerli_uretim_guclu_elenir():
    tr = _df([("853669", 10_000_000, 1_000_000)])
    ortak = _df([("853669", 2_000_000, 200_000)], partner=156)
    cin = _df([("853669", 50_000_000, 10_000_000)], flow="X")
    ihr = _df([("853669", 12_000_000, 1_500_000)], flow="X")            # Türkiye ithalatından fazla ihraç ediyor
    T = analiz.tablo(tr, ortak, {156: cin}, CFG, None, ihr)
    assert bool(T.loc["853669", "yerli_guclu"])
    assert analiz.kisa_liste(T, CFG).empty


def test_avrupa_boyut_karisimi_kiloya_duser():
    """10 Ara 2026 ekskavatör: Türkiye Çin'den ort. 16 t, Avrupa 1,9 t makine alıyor. Adet farkı 9,8× yanıltıcı; kilo farkı 1,14× kullanılmalı ve liste dışı kalmalı."""
    tr = _df([("842952", 901_721_717, 170_697_312)])
    ortak = _df([("842952", 386_312_965, 75_531_019)], partner=156)
    ortak["qty"] = 4627; ortak["qtyUnitAbbr"] = "u"
    cin = _df([("842952", 10_757_303_776, 3_467_701_088)], flow="X")
    cin_ortak = _df([("842952", 226_462_211, 50_652_917)], partner=276, flow="X")
    cin_ortak["qty"] = 26521; cin_ortak["qtyUnitAbbr"] = "u"
    T = analiz.tablo(tr, ortak, {156: cin}, CFG, cin_ortak)
    assert T.loc["842952", "avrupa_birim"] == "kg"
    assert T.loc["842952", "avrupa_farki"] == pytest.approx(1.144, abs=0.01)
    assert "842952" not in analiz.avrupa_listesi(T).index

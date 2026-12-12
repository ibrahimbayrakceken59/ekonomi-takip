"""B-ENDEKS-1 (v6) önceden yazılı tanımların birim testleri (ön kayıt docs/on_kayit_bist_endeks_2026_12.md)."""
import importlib.util, pathlib

_p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "tarihsel" / "bist_endeks_v6.py"
_s = importlib.util.spec_from_file_location("v6", _p); v6 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v6)

TAKVIM = ["2020-06-15", "2020-06-16", "2020-06-17", "2020-06-18", "2020-06-19", "2020-06-22", "2020-06-30", "2020-07-01"]


def test_giris_sonraki_gun_cikis_yururluk_oncesi():
    assert v6.giris_cikis(TAKVIM, "2020-06-16", "2020-07-01") == ("2020-06-17", "2020-06-30")
    assert v6.giris_cikis(TAKVIM, "2020-06-21", "2020-07-01") == ("2020-06-22", "2020-06-30")  # hafta sonu duyurusu
    assert v6.giris_cikis(TAKVIM, "2020-06-29", "2020-06-30") is None


def test_ar_ve_eksik():
    cs = {"a": 10.0, "b": 11.0}; ci = {"a": 100.0, "b": 105.0}
    assert abs(v6.ar(cs, ci, "a", "b") - 0.05) < 1e-12
    assert v6.ar({"a": 10.0}, ci, "a", "b") is None


def test_sicrama_esik_donem_ve_dusus10():
    seri = [("2016-03-01", 10.0), ("2016-03-02", 7.8), ("2016-03-03", 7.8)]
    assert v6.sicrama_var(seri, [], "2016-02-01", "2016-04-01")          # −%22 > %21 (sonra)
    assert not v6.sicrama_var(seri, ["2016-03-02"], "2016-02-01", "2016-04-01")  # kayıtlı
    seri2 = [("2014-03-03", 10.0), ("2014-03-04", 7.8)]
    assert not v6.sicrama_var(seri2, [], "2014-01-01", "2014-12-31")    # önce: T = %30
    seri3 = [("2016-03-01", 10.0), ("2016-03-02", 8.8)]
    assert not v6.sicrama_var(seri3, [], "2016-01-01", "2016-12-31")
    assert v6.sicrama_var(seri3, [], "2016-01-01", "2016-12-31", ("dusus", 0.10))


def test_istatistik_donem_esit_agirlik_ve_negatif_p1():
    ol = [{"yururluk_bas": "d1", "net": 0.10}, {"yururluk_bas": "d1", "net": 0.0}, {"yururluk_bas": "d2", "net": 0.02},
          {"yururluk_bas": "d3", "net": 0.04}]
    s = v6.istatistik(ol, B=2000)
    assert s["D"] == 3 and abs(s["m"] - (0.05 + 0.02 + 0.04) / 3) < 1e-12 and s["p"] == max(s["p_boot"], s["p_t"])
    neg = v6.istatistik([{"yururluk_bas": f"d{i}", "net": -0.01 * i} for i in range(1, 5)], B=1000)
    assert neg["p"] == 1.0

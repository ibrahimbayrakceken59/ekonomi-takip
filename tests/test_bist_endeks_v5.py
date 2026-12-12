"""BIST endeks v5 kayıtsız kurumsal işlem ölçütü (eleştiri 2026-12-10 önemli 1): önceden yazılı kuralın birim testleri."""
import importlib.util, pathlib

_p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "tarihsel" / "bist_endeks_v5.py"
_s = importlib.util.spec_from_file_location("v5", _p); v5 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v5)

HEP_DIS = lambda g: True


def test_ciftler_kisa_kayitli_donem():
    seri = [("2015-11-26", 10.0), ("2015-11-27", 10.0), ("2015-11-30", 5.0), ("2015-12-14", 5.0)]
    cf = v5.ciftler(seri, ["2015-12-01"], HEP_DIS)
    assert [c["donem"] for c in cf] == ["once", "sonra", "sonra"]
    assert cf[1]["kayitli"] and cf[1]["kisa"] and abs(cf[1]["r"] - 0.5) < 1e-9
    assert not cf[2]["kisa"] and cf[2]["gun"] == 14


def test_ciftler_pencere_ici_atlanir():
    seri = [("2020-01-01", 10.0), ("2020-01-02", 11.0), ("2020-01-03", 12.0)]
    cf = v5.ciftler(seri, [], lambda g: g != "2020-01-02")
    assert cf == []


def _c(r, kisa=True, kayitli=False, dn="sonra"):
    return {"r": r, "kisa": kisa, "kayitli": kayitli, "donem": dn, "gun": 1}


def test_tani_dogrulanir_ve_yedek():
    cf = [_c(1.195)] * 25 + [_c(0.805)] * 5 + [_c(1.23)] * 10
    t = v5.tani(cf)
    assert t["sonra"]["L"] == 30 and t["sonra"]["H"] == 10 and t["sonra"]["T"] == 0.21
    cf2 = [_c(1.195)] * 25 + [_c(1.23)] * 13
    assert v5.tani(cf2)["sonra"]["T"] == 0.30
    assert v5.tani([_c(1.195)] * 19)["sonra"]["T"] == 0.30  # L < 20 → doğrulanmadı
    assert v5.tani(cf)["once"]["T"] == 0.30


def test_sicrama_iki_yon():
    assert v5.sicrama(_c(0.75), 0.21) == "dusus"
    assert v5.sicrama(_c(1.25), 0.21) == "yukselis"
    assert v5.sicrama(_c(1.20), 0.21) is None
    assert v5.sicrama(_c(0.5, kayitli=True), 0.21) is None
    assert v5.sicrama(_c(0.5, kisa=False), 0.21) is None


def test_buyuk_kayit():
    assert v5.buyuk_kayit(1.30, 0.21) == "dusus"     # 1/0,79 = 1,266
    assert v5.buyuk_kayit(1.20, 0.21) is None
    assert v5.buyuk_kayit(0.5, 0.21) == "yukselis"
    assert v5.buyuk_kayit(1.30, 0.30) is None        # 1/0,7 = 1,43


def test_bantlar_mutlak_tani_ile_ayni():
    cf = [_c(1.195)] * 4 + [_c(0.805)] * 3 + [_c(1.205)] * 2 + [_c(0.78)] * 5 + [_c(1.0)] * 7
    b = v5.bantlar_mutlak(cf)["sonra"]
    t = v5.tani(cf)["sonra"]
    assert b["19..20"] == t["L"] == 7 and b["21..25"] == t["H"] == 5 and b["20..21"] == 2 and sum(b.values()) == t["n"]

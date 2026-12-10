"""BIST endeks v4 ön kayıt öncesi denetim (eleştiri 2026-12-09 önemli 1, küçük 1–2): takvim, Yahoo kesimi ve bölünme doğrulama kuralları."""
import importlib.util, math, pathlib

_p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "tarihsel" / "bist_endeks_v4.py"
_s = importlib.util.spec_from_file_location("v4", _p); v4 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v4)


def test_takvim_45_ceyrek():
    q = v4.ceyrekler()
    assert len(q) == 45 and q[0] == "2015T4" and q[-1] == "2026T4"


def test_sonraki_ceyrek():
    assert v4.sonraki_ceyrek("2024-12-20") == "2025T1"
    assert v4.sonraki_ceyrek("2025-09-12") == "2025T4"
    assert v4.sonraki_ceyrek("2026-03-19") == "2026T2"


def test_takvim_denetimi_eksikleri_listeler():
    den = [{"yururluk_bas": "2016-01-04", "duyuru_id": "1", "durum": "basarili", "sorunlar": "", "alinacak": "5", "cikarilacak": "5", "yedek": "5"}]
    duy = [{"id": "9", "liste_tarihi": "2024-12-20", "yururluk_bas": "", "neden": "http_kapali"}]
    t = {r["ceyrek"]: r for r in v4.takvim_denetimi(den, duy)}
    assert len(t) == 45
    assert t["2016T1"]["durum"] == "basarili"
    assert t["2025T1"]["durum"] == "basarisiz" and t["2025T1"]["neden"] == "http_kapali"
    assert t["2015T4"]["neden"] == "duyuru_yok"


def test_yahoo_kesimi():
    ol = [{"kod": "A", "duyuru_tarihi": "2022-06-20"}, {"kod": "B", "duyuru_tarihi": "2024-03-21"}, {"kod": "C", "duyuru_tarihi": "2020-01-01"}]
    meta = [{"kod": "A", "ilk": "2024-03-11"}, {"kod": "B", "ilk": "2024-03-21"}, {"kod": "C", "ilk": "2010-01-04"},
            {"kod": "X", "ilk": "2024-03-21"}, {"kod": "Y", "ilk": "2024-03-21"}]
    k = v4.yahoo_kesimi(ol, meta)
    assert k == {"A": True, "B": True, "C": False}


def test_dogrula():
    assert v4.dogrula(1.02, 2.0) == "duzeltilmis"
    assert v4.dogrula(0.51, 2.0) == "duzeltilmemis"
    assert v4.dogrula(0.99, 1.01) == "belirsiz"
    assert v4.dogrula(None, 2.0) == "belirsiz"

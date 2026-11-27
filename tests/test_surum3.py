"""Sürüm 3: trend katmanı ve birleşik sinyal testleri."""
import numpy as np, pandas as pd
from ekotakip import teknik


def _seri(n=800, egim=0.001, tohum=1):
    rng = np.random.default_rng(tohum)
    idx = pd.bdate_range("2010-01-01", periods=n)
    return pd.Series(100 * np.exp(np.cumsum(egim + rng.normal(0, 0.005, n))), index=idx)


def test_yukselen_trend_pozitif():
    t = teknik.ozellikler(_seri(egim=0.002))
    assert t["skor"].dropna().iloc[-1] > 0.5


def test_dusen_trend_negatif():
    t = teknik.ozellikler(_seri(egim=-0.002))
    assert t["skor"].dropna().iloc[-1] < -0.5


def test_gelecek_bilgisi_yok():
    """Gelecekteki fiyatı değiştirmek geçmiş günün trend skorunu değiştirmemeli."""
    f = _seri()
    a = teknik.ozellikler(f)["skor"]
    g = f.copy(); g.iloc[-50:] *= 3
    b = teknik.ozellikler(g)["skor"]
    k = a.index[:-50]
    pd.testing.assert_series_equal(a.loc[k], b.loc[k])


def test_kirilim_durumlari():
    idx = pd.bdate_range("2020-01-01", periods=120)
    f = pd.Series(np.r_[np.full(60, 100.0), np.linspace(101, 130, 30), np.linspace(129, 90, 30)], index=idx)
    d = teknik._kirilim(f)
    assert d.iloc[65] == 1.0          # 55 günlük zirve kırıldı
    assert d.iloc[-1] in (0.0, -1.0)  # düşüşte uzun pozisyon kapandı


def test_birlesik_makro_ters_bastirir():
    a = dict(teknik.VARSAYILAN)
    T = pd.Series([1.0, 1.0, -0.75, 0.25]); S = pd.Series([-1.5, 0.3, -2.0, 2.0])
    p = teknik._birlesik(T, S, a)
    assert list(p) == [0.0, 1.0, -1.0, 0.0]


def test_sakli_donem_kapali(monkeypatch):
    f = _seri(n=4000, tohum=3)  # 2010 → 2025
    F = pd.DataFrame(index=f.index); R = pd.DataFrame(index=f.index)
    S = pd.DataFrame({"usdtry": np.sin(np.arange(len(f)) / 50) * 2}, index=f.index)
    monkeypatch.setattr(teknik, "skorla", lambda F, R: (S, None))
    monkeypatch.setattr(teknik, "FIYAT", {"usdtry": "a_usdtry"})
    rap = teknik.karsilastir({"F": F, "R": R, "P": pd.DataFrame({161: 10.0}, index=f.index), "fiyat": {"a_usdtry": f}})
    assert rap and all(r["donem"] == "gelistirme" for r in rap)
    assert {r["model"] for r in rap} == {"makro", "trend", "birlesik"}
    assert all(r["bitis"] < "2022-01-01" for r in rap)


def test_mevduat_getirisi_dusulur():
    idx = pd.bdate_range("2020-01-01", periods=300)
    P = pd.DataFrame({161: 25.2}, index=idx)
    g = teknik._mevduat_getirisi({"P": P}, idx, 20)
    assert abs(g.iloc[-1] - 25.2 * (1 - 0.175) / 252 * 20) < 1e-9


def test_veri_soku_rezerv_dususu():
    from ekotakip import uyari
    idx = pd.date_range("2022-01-07", periods=200, freq="W-FRI")
    rng = np.random.default_rng(5)
    s = pd.Series(60000 + rng.normal(0, 800, 200).cumsum(), index=idx)
    s.iloc[-1] = s.iloc[-2] - 8874          # 20 Kasım 2026 benzeri düşüş
    out = uyari.veri_soklari({"ham": {167: s}})
    assert out and out[0]["no"] == 167 and out[0]["z"] < -2.5


def test_veri_soku_normalde_sessiz():
    from ekotakip import uyari
    idx = pd.date_range("2022-01-07", periods=200, freq="W-FRI")
    rng = np.random.default_rng(6)
    s = pd.Series(60000 + rng.normal(0, 800, 200).cumsum(), index=idx)
    s.iloc[-1] = s.iloc[-2] + 100
    assert uyari.veri_soklari({"ham": {167: s}}) == []


def test_ileri_kayit_gelecege_bakar_geriye_uydurmaz():
    from ekotakip import teknik
    idx = pd.bdate_range("2026-01-01", periods=60)
    f = pd.Series(np.linspace(100, 130, 60), index=idx)
    a = [{"varlik": "bist100", "tarih": "2026-01-01", "fiyat": 100.0, "trend_skor": 1.2, "makro_skor": -1.5, "birlesik": "al"}]
    K = teknik.ileri_kayit([], a, {"bist100": f[:10]})
    assert K[0]["getiri"] is None                          # ufuk dolmadı
    K = teknik.ileri_kayit(K, a, {"bist100": f})            # aynı gün ikinci kez eklenmez
    assert len(K) == 1 and K[0]["getiri"] > 0
    o = teknik.ileri_ozet(K)
    assert o["trend"]["isabet"] == 1.0 and o["makro"]["isabet"] == 0.0


def test_test_motoru_mevduati_dusuyor():
    import inspect
    from ekotakip import test_motoru
    assert "_mevduat_getirisi" in inspect.getsource(test_motoru.calistir)

"""Fırsat Radarı testleri (internetsiz)."""
import numpy as np
import pandas as pd
import pytest

from firsat import skor

E = {"pencere_gun": 63, "gecmis_gun": 756, "olusuyor": 1.5, "guclu": 2.0, "genislik": 0.6, "haber_sicrama": 2.0}


def _seri(n=2000, sok_bas=None, sok=0.0, tohum=1):
    rng = np.random.default_rng(tohum)
    idx = pd.bdate_range("2015-01-01", periods=n)
    r = rng.normal(0.0002, 0.012, n)
    if sok_bas is not None:
        r[sok_bas:] += sok
    return pd.Series(100 * np.exp(np.cumsum(r)), index=idx)


def test_zincir_z_gelecek_bilgisi_yok():
    f = _seri()
    a = skor.zincir_z(f)
    g = f.copy(); g.iloc[-30:] *= 2
    b = skor.zincir_z(g)
    pd.testing.assert_series_equal(a.iloc[:-30], b.iloc[:-30])


def test_kiyas_enflasyonu_ayiklar():
    """Hisse de endeks de aynı hızla şişiyorsa (enflasyon), kıyaslı z sakin kalmalı."""
    f = _seri(tohum=2); k = _seri(tohum=3)
    enf = pd.Series(np.exp(np.arange(len(f)) * 0.0015), index=f.index)
    z = skor.zincir_z(f * enf, k * enf)
    z0 = skor.zincir_z(f, k)
    assert abs(z.dropna().iloc[-1] - z0.dropna().iloc[-1]) < 1e-6


def test_sok_guclu_asama_uretir():
    zler = {s: skor.zincir_z(_seri(sok_bas=1930, sok=0.008, tohum=t)) for s, t in (("A", 4), ("B", 5), ("C", 6))}
    T = skor.tema_serisi(zler)
    son = T.iloc[-1]
    assert skor.asama(son["U"], son["gen"], son["gen_asagi"], E) == "GÜÇLÜ"


def test_sakin_seri_sakin_kalir():
    zler = {s: skor.zincir_z(_seri(tohum=t)) for s, t in (("A", 7), ("B", 8), ("C", 9))}
    T = skor.tema_serisi(zler)
    son = T.iloc[-1]
    assert skor.asama(son["U"], son["gen"], son["gen_asagi"], E) in ("SAKİN", "İZLEME", "ZAYIFLIYOR")


def test_vaka_testi_onculuk_olcer():
    zler = {s: skor.zincir_z(_seri(sok_bas=1850, sok=0.008, tohum=t)) for s, t in (("A", 10), ("B", 11), ("C", 12))}
    T = skor.tema_serisi(zler)
    D = T.index[-10]
    v = skor.vaka_testi(T, [{"ad": "deneme", "perakende_baslangic": str(D.date())}], E)[0]
    assert v["sonuc"] == "yakalandı" and v["olusuyor_onculuk_gun"] > 0


def test_haber_orani():
    assert skor.haber_orani([10, 12, 8, 10], 30) == 3.0
    assert skor.haber_orani([10, 12], 30) is None          # yeterli geçmiş yok
    assert skor.haber_orani([10, 10, 10, 10], None) is None


def test_uctan_uca_demo(tmp_path, monkeypatch):
    import firsat, firsat.__main__ as m
    monkeypatch.setattr(m, "DATA", tmp_path / "d"); monkeypatch.setattr(m, "RAPOR", tmp_path / "r")
    monkeypatch.setattr(firsat.telegram, "RAPOR", tmp_path / "r")
    r = m.calistir("haftalik", m._demo_fiyat, lambda q, d: 10, bildir=True, raf_fn=m._demo_raf, bekle=0, sepet_fn=lambda url: (200, ""), rg_fn=None)
    bellek = next(t for t in r["temalar"] if t["tema"] == "bellek")
    assert bellek["asama"] in ("OLUŞUYOR", "GÜÇLÜ")
    assert "bellek" in r["yeni_bildirim"]
    r2 = m.calistir("gunluk", m._demo_fiyat, lambda q, d: 10, bildir=True, raf_fn=m._demo_raf, bekle=0, sepet_fn=lambda url: (200, ""), rg_fn=None)
    assert "bellek" not in r2["yeni_bildirim"]              # aynı aşama ikinci kez bildirilmez

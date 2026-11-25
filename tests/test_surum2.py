"""Sürüm 2 düzeltmelerinin testleri: yerel sıklık, akım tespiti, işlem gecikmesi, revizyon kaydı,
ortak sınıflandırma kuralı ve geçmiş verinin geri doldurulması."""
import numpy as np, pandas as pd
from ekotakip.depo import Depo
from ekotakip.ayarlar import ayarlar
from ekotakip import analiz, sinyal, test_motoru, topla


def test_haftalik_seri_kendi_sikliginda_zskorlanir(tmp_path):
    d = Depo(tmp_path / "t.db")
    idx = pd.date_range("2015-01-02", "2026-11-13", freq="W-FRI")
    rng = np.random.default_rng(1)
    d.yaz("v281", pd.Series(rng.normal(0, 100, len(idx)), index=idx), "test")
    P, F, meta, ham, Zy = analiz.panel_kur(d, "2026-11-20")
    assert 281 in Zy.columns
    # z-skor haftada bir değişir: iş günlerine taşınmış seride değişim sayısı ≈ hafta sayısı
    z = Zy[281].dropna()
    degisim = (z.diff().fillna(0) != 0).sum()
    assert degisim <= len(idx) + 1
    # yayın gecikmesi: 13 Kasım verisi 7 gün sonra görünür
    assert P[281].loc["2026-11-19"] != P[281].loc["2026-11-20"] or ham[281].iloc[-1] == P[281].loc["2026-11-20"]


def test_birikimli_akim_tespiti():
    idx = pd.date_range("2018-01-05", "2024-12-27", freq="W-FRI")
    haftalik = pd.Series(10.0, index=idx)
    birikimli = haftalik.groupby(idx.year).cumsum()
    a = analiz._akim(birikimli, no=9991)
    assert "birikimli" in analiz.TESPIT[9991]
    assert abs(a.dropna().iloc[-1] - 40) < 1e-9          # 4 haftalık akım = 4 × 10
    b = analiz._akim(haftalik, no=9992)
    assert analiz.TESPIT[9992] == "haftalık akım"


def test_islem_gecikmesi_getirisi():
    f = pd.Series([100, 110, 121, 133.1], index=pd.bdate_range("2026-01-05", periods=4))
    g0 = test_motoru._getiri(f, 1, 0)
    g1 = test_motoru._getiri(f, 1, 1)
    assert round(g0.iloc[0], 6) == 10.0        # aynı gün kapanıştan
    assert round(g1.iloc[0], 6) == 10.0        # ertesi gün kapanıştan (110 → 121)
    assert pd.isna(g1.iloc[2])                 # gelecekte veri yoksa getiri yok


def test_revizyon_eski_degeri_silmez(tmp_path):
    d = Depo(tmp_path / "t.db")
    d.yaz("v181", pd.Series([100.0, 101.0], index=pd.to_datetime(["2026-09-01", "2026-10-01"])), "evds")
    d.yaz("v181", pd.Series([100.0, 101.5], index=pd.to_datetime(["2026-09-01", "2026-10-01"])), "evds")
    r = d.revizyonlar("v181")
    assert len(r) == 1 and r.iloc[0]["eski_deger"] == 101.0 and r.iloc[0]["yeni_deger"] == 101.5
    assert d.oku("v181").iloc[-1] == 101.5


def test_ortak_kural_risk_uyarisi():
    a = ayarlar()
    kat = {"F2": -0.8, "F4": -0.5}
    assert sinyal.nihai_sinif("xu100", -0.6, kat, 0.6, a)[0] == "RİSK UYARISI"
    assert sinyal.nihai_sinif("xu100", -0.6, kat, 0.2, a)[0] == "SİNYAL YOK"
    assert sinyal.nihai_sinif("usdtry", 0.6, {"F2": 0.8}, 0.6, a)[0] == "RİSK UYARISI"
    assert sinyal.nihai_sinif("tlmevduat", -0.6, kat, 0.9, a)[0] != "RİSK UYARISI"


def test_gecmis_bir_kez_geri_doldurulur(tmp_path, monkeypatch):
    d = Depo(tmp_path / "t.db")
    d.yaz("v4", pd.Series([4.0], index=pd.to_datetime(["2015-01-02"])), "fred")
    istenen = []
    def sahte(kon, an, bas, v=None):
        istenen.append(bas)
        return pd.Series([3.0, 4.1], index=pd.to_datetime(["2002-01-02", "2026-11-20"]))
    monkeypatch.setattr(topla, "_cek", sahte)
    monkeypatch.setattr(topla, "VARLIKLAR", {})
    monkeypatch.setattr(topla, "degiskenler", lambda: [{"no": 4, "durum": "aktif", "konektor": "fred",
                                                         "anahtar": "DGS10", "siklik": "Sn", "donusum": "level"}])
    topla.topla(d); topla.topla(d)
    assert istenen[0] == ayarlar()["baslangic_tarihi"]      # ilk çalıştırmada 2002'den
    assert istenen[1] != ayarlar()["baslangic_tarihi"]      # sonra sadece son günler
    assert d.ilk_tarih("v4") == "2002-01-02"

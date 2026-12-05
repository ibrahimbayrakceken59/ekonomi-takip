"""Kripto uyarı v3 çekirdeği: GPT incelemesindeki hataların küçük kontrollü testleri (5 Aralık 2026)."""
import numpy as np
from kripto_v3 import cekirdek as k


def _m1(t0, fiyatlar, adim=60):
    t = np.arange(len(fiyatlar)) * adim + t0; p = np.asarray(fiyatlar, float)
    return {"t": t, "o": p, "h": p, "l": p, "c": p}


def test_giris_oncesi_dip_stopu_tetiklemez():
    # 4 s mumu 00:00 başlıyor; giriş 02:00. Mumun giriş ÖNCESİ kısmında fiyat 90'a inmiş (stop 95'in altında).
    t0 = 1_800_000_000 // 14400 * 14400
    once = [100] * 60 + [90] * 60          # 00:00–02:00 (giriş öncesi)
    sonra = [100] * 120                    # 02:00–04:00
    m1 = _m1(t0, once + sonra)
    b4 = {"t": np.array([t0, t0 + 14400]), "o": np.array([100., 100.]), "h": np.array([100., 101.]),
          "l": np.array([90., 99.]), "c": np.array([100., 100.]), "atr": np.array([2.5, 2.5])}
    giris_ts = t0 + 7200
    ml = k.mum_listesi(giris_ts, m1, b4)
    assert ml[0][4] == 100.0               # kısmi mumun dibi yalnız giriş sonrası
    r = k.trend_simule(1, 100.0, 2.5, ml)  # stop 95
    assert r["durum"] != "kapandi"


def test_v2_hatasi_yeniden_uretilir():
    # Aynı veriyi v2'deki gibi tam mumla verirsek pozisyon hatalı biçimde stop olur (hatanın kanıtı).
    t0 = 1_800_000_000 // 14400 * 14400
    tam = [(t0, t0 + 14400, 100., 100., 90., 100., 2.5)]
    assert k.trend_simule(1, 100.0, 2.5, tam)["neden"] == "stop"


def test_atr_yoksa_hesap_durur_gelecek_atr_kullanilmaz():
    t0 = 1_800_000_000 // 14400 * 14400
    mumlar = [(t0, t0 + 14400, 100., 104., 99., 103., float("nan")), (t0 + 14400, t0 + 28800, 103., 120., 102., 119., 3.0)]
    r = k.trend_simule(1, 100.0, 2.5, mumlar)
    assert r["durum"] == "atr_eksik" and r["X"] is None


def test_giris_karar_anindan_sonra():
    t = np.array([0, 60, 120, 180]) + 1_800_000_000; o = np.array([10., 11., 12., 13.])
    ts, E = k.giris_fiyati(t, o, 1_800_000_000 + 61)   # karar 1 sn sonra → bir sonraki dakikanın açılışı
    assert ts == 1_800_000_000 + 120 and E == 12.0


def test_kayma_cift_sayilmaz():
    net = k.net_getiri(1, 100.0, 100.0, "süre")
    assert abs(net + 2 * k.YON_MAL) < 1e-12      # yalnız yön başı maliyet; ayrıca giriş kayması yok


def test_r_paydasi_gercek_girise_gore():
    assert abs(k.r_degeri(-0.02, 1.0, 100.0) + 1.0) < 1e-12   # stop mesafesi 2 / 100 = %2


def test_tepki_24_saat_ve_giris_oncesi():
    t0 = 1_800_000_000
    m1 = _m1(t0 - 600, [50] * 10 + [100] * 1500)   # giriş öncesi 10 dakika 50 (stopun çok altı)
    r = k.tepki_simule(1, 100.0, t0, 2.0, m1)
    assert r["neden"] == "süre" and r["t_cikis"] == t0 + 86400


def test_mtm_acik_pozisyonu_icerir():
    e = k.mtm_ozkaynak(1000.0, [("BTC", -1, 500.0, 100.0)], {"BTC": 110.0})
    assert abs(e - (1000 + 500 * (-0.10 - k.YON_MAL))) < 1e-9


def test_eksik_mum_guvenilmez():
    t = np.array([0, 60, 120, 240, 300]) + 1_800_000_000   # 180 eksik
    assert k.bosluk_var(t, 60, 1_800_000_000, 1_800_000_000 + 360)
    t2 = np.arange(0, 360, 60) + 1_800_000_000
    assert not k.bosluk_var(t2, 60, 1_800_000_000, 1_800_000_000 + 360)


def test_gercek_giris_buyuklugu_ve_tavan():
    nom, rk, sp, kuc = k.gercek_buyukluk(10.0, 1.0, 100.0, 0.0, 1000.0)
    assert abs(sp - 0.02) < 1e-12 and abs(nom - 500.0) < 1e-9 and not kuc
    nom, rk, sp, kuc = k.gercek_buyukluk(10.0, 1.0, 100.0, 2800.0, 1000.0)   # tavan 3.000, kalan 200
    assert kuc and abs(nom - 200.0) < 1e-9 and abs(rk - 4.0) < 1e-9


def test_kullanici_gecikmesi():
    t = np.arange(0, 1200, 60) + 1_800_000_000; o = np.arange(len(t), dtype=float)
    g = k.gecikmeli_giris(t, o, 1_800_000_000 + 10)
    assert g[60][0] == 1_800_000_000 + 120 and g[900][0] == 1_800_000_000 + 960


def test_bosluk_ilk_ve_son_eksik():
    b = 1_800_000_000 // 60 * 60
    tam = np.arange(b, b + 600, 60)
    assert not k.bosluk_var(tam, 60, b, b + 600)
    assert k.bosluk_var(tam[1:], 60, b, b + 600)        # ilk mum eksik
    assert k.bosluk_var(tam[:-1], 60, b, b + 600)       # son mum eksik
    assert k.bosluk_var(np.delete(tam, 4), 60, b, b + 600)


def test_mtm_eksik_fiyat_yok_sayilmaz():
    e = k.mtm_ozkaynak(1000.0, [("BTC", 1, 500.0, 100.0), ("ETH", -1, 300.0, 10.0)], {"BTC": 101.0})
    assert np.isnan(e)
    e2 = k.mtm_ozkaynak(1000.0, [("BTC", 1, 500.0, 100.0)], {"BTC": float("nan")})
    assert np.isnan(e2)

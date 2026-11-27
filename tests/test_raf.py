import json

import pandas as pd

from firsat import raf

E = {"raf_min_gun": 30, "raf_acik": 5, "raf_fiyatlandi": 15, "satis_kaybi_yuzde": 12, "karne_gun": 90}


def _sayfa(urunler):
    L = [{"@type": "ListItem", "position": i + 1, "item": {"@type": "Product", "name": ad,
          "url": f"https://www.akakce.com/ram/en-ucuz-x-fiyati,{uid}.html", "offers": {"price": f"{f:.2f}"}}}
         for i, (uid, ad, f) in enumerate(urunler)]
    d = {"@context": "https://schema.org", "@graph": [{"@type": "BreadcrumbList"}, {"@type": "ItemList", "itemListElement": L}]}
    return f'<html><script type="application/ld+json">{json.dumps(d)}</script></html>'


def test_ayikla_schema_listesi():
    L = raf.ayikla(_sayfa([("11", "RAM A", 16299.0), ("22", "RAM B", 7199.5)]))
    assert [{k: x[k] for k in ("id", "ad", "fiyat")} for x in L] == [{"id": "11", "ad": "RAM A", "fiyat": 16299.0}, {"id": "22", "ad": "RAM B", "fiyat": 7199.5}]
    assert L[0]["url"].endswith(",11.html")


def _gecmis(gunler, carpan, kayan=False):
    """Her gün 10 ürün; `kayan` ise her gün bir ürün listeden çıkıp yenisi girer (popüler liste değişimi)."""
    satir = []
    for g in range(gunler):
        ids = range(g, g + 10) if kayan else range(10)
        for i in ids:
            fiyat = (1000 + 50 * i) * carpan(g)
            satir.append({"tarih": (pd.Timestamp("2026-01-01") + pd.Timedelta(days=g)).strftime("%Y-%m-%d"),
                          "kategori": "ram", "id": str(i), "ad": f"u{i}", "fiyat": fiyat})
    return pd.DataFrame(satir)


def test_endeks_ayni_urunu_kiyaslar_liste_degisse_de():
    # tüm ürünler 40 günde %20 artıyor; listeye her gün daha pahalı yeni ürün girse de endeks %20 göstermeli
    G = _gecmis(41, lambda g: 1 + 0.2 * g / 40, kayan=True)
    s = raf.endeks(G, "ram")
    assert abs(s.iloc[-1] / s.iloc[0] - 1.2) < 0.01


def test_durum_mantigi():
    assert raf.durum("GÜÇLÜ", 2.0, 30, E) == "AÇIK"
    assert raf.durum("GÜÇLÜ", 9.0, 30, E) == "BAŞLADI"
    assert raf.durum("OLUŞUYOR", 25.0, 30, E) == "FİYATLANDI"
    assert raf.durum("GÜÇLÜ", 2.0, 5, E) == "veri birikiyor"
    assert raf.durum("GÜÇLÜ", None, 40, E) == "veri eksik"          # bilinmeyen hareket istikrar sayılmaz
    assert raf.durum("GÜÇLÜ", 2.0, 40, E, son_gecerli=False) == "veri eksik"
    assert raf.durum("SAKİN", 1.0, 30, E) == "sakin"


def test_karne_ekonomik_formul_ve_mevduat():
    E2 = {**E, "satis_kaybi_stres_yuzde": 20}
    G = _gecmis(60, lambda g: 1 + 0.3 * g / 59)
    s = raf.endeks(G, "ram")
    K = raf.karne_guncelle(None, [{"tema": "bellek", "kategori": "ram", "durum": "AÇIK", "seri": s[s.index <= "2026-01-10"]}],
                           "2026-01-10", E2, mevduat_yillik_net=36.5)
    assert len(K) == 1
    K = raf.karne_guncelle(K, [{"tema": "bellek", "kategori": "ram", "durum": "AÇIK", "seri": s}], "2026-03-01", E2, 36.5)
    assert len(K) == 1                                      # dönem dolmadan ikinci kayıt açılmaz
    r = K.iloc[0]
    oran = 1 + r["brut_yuzde"] / 100
    assert abs(r["mevduat_yuzde"] - 36.5 * 50 / 365) < 0.01     # 10 Ocak → 1 Mart: 50 gün
    assert abs(r["ekonomik_stres_yuzde"] - (oran * 0.8 - (1 + r["mevduat_yuzde"] / 100)) * 100) < 0.2


def test_karne_giris_faizi_kilitli_ve_tamamlanan_degismez():
    # GPT yanlışlama testi: %40 ile aç; 30 gün sonra güncel faiz %20, 60 gün sonra %50; hep %40 kullanılmalı
    G = _gecmis(200, lambda g: 1 + 0.001 * g)
    s = raf.endeks(G, "ram")
    oz = lambda son: [{"tema": "bellek", "kategori": "ram", "durum": "AÇIK", "seri": s[s.index <= son]}]
    K = raf.karne_guncelle(None, oz("2026-01-10"), "2026-01-10", E, mevduat_yillik_net=40)
    K = raf.karne_guncelle(K, oz("2026-02-09"), "2026-02-09", E, mevduat_yillik_net=20)
    assert abs(K.iloc[0]["mevduat_yuzde"] - 40 * 30 / 365) < 0.01
    K = raf.karne_guncelle(K, oz("2026-03-11"), "2026-03-11", E, mevduat_yillik_net=50)
    assert abs(K.iloc[0]["mevduat_yuzde"] - 40 * 60 / 365) < 0.01
    K = raf.karne_guncelle(K, oz("2026-04-10"), "2026-04-10", E, mevduat_yillik_net=50)
    assert K.iloc[0]["durum"] == "TAMAMLANDI"
    donmus = K.iloc[0].copy()
    K2 = raf.karne_guncelle(K, oz("2026-06-01"), "2026-06-01", E, mevduat_yillik_net=10)
    assert K2.iloc[0].equals(donmus) or K2.iloc[0].to_dict() == donmus.to_dict()


def test_karne_giris_faizi_yoksa_ekonomik_hesaplanmaz():
    G = _gecmis(40, lambda g: 1.0)
    s = raf.endeks(G, "ram")
    K = raf.karne_guncelle(None, [{"tema": "b", "kategori": "ram", "durum": "AÇIK", "seri": s}], "2026-02-09", E, None)
    assert pd.isna(K.iloc[0]["ekonomik_yuzde"])


def test_gpt_ornegi_nominal_kar_ekonomik_zarar():
    # alış 10.000, raf 13.000, iskonto %20 → 10.400; mevduat %10 → 11.000: ekonomik %-6
    assert raf.ekonomik_getiri(1.3, 20, 10) == -6.0


def test_endeks_eksik_veriyi_istikrar_saymaz():
    G = _gecmis(10, lambda g: 1 + 0.01 * g)
    G = G[~((G["tarih"] == "2026-01-05") & (G["id"].astype(int) > 2))]   # o gün sadece 3 ürün geldi
    s = raf.endeks(G, "ram")
    assert pd.isna(s.loc["2026-01-05"])
    assert abs(s.iloc[-1] / s.iloc[0] - 1.09) < 0.005       # zincir kopmadan son geçerli günden devam eder


def test_stok_puani():
    p, et = raf.stok_puani({"bozulur": False, "likidite": "yuksek", "eskime": "hizli", "birim_sermaye": "orta"})
    assert (p, et) == (5, "orta")


def test_degisim_kisa_gecmiste_hesaplanmaz():
    s = pd.Series([100.0, 110.0], index=pd.to_datetime(["2026-01-01", "2026-01-15"]))
    assert raf.degisim(s, 30) is None                       # 14 günü 30 gün diye göstermez
    s2 = pd.Series([100.0, 105.0, 110.0], index=pd.to_datetime(["2026-01-01", "2026-01-31", "2026-02-10"]))
    assert raf.degisim(s2, 30) == 10.0


def test_karne_veri_kaybolsa_da_kapanir_ve_kesintisiz_pencere_ikinci_kayit_acmaz():
    G = _gecmis(40, lambda g: 1.0)
    s = raf.endeks(G, "ram")
    oz = [{"tema": "b", "kategori": "ram", "durum": "AÇIK", "seri": s}]
    K = raf.karne_guncelle(None, oz, "2026-02-09", E, 30, onceki_durum={})
    assert len(K) == 1
    # kategori verisi tamamen kayboldu, süre doldu → VERİ YETERSİZ
    K = raf.karne_guncelle(K, [{"tema": "b", "kategori": "ram", "durum": "veri eksik", "seri": pd.Series(dtype=float)}],
                           "2026-06-01", E, 30, onceki_durum={"ram": "AÇIK"})
    assert K.iloc[0]["durum"] == "VERİ YETERSİZ"
    # pencere kesintisiz açık (önceki gün de AÇIK) → yeni kayıt açılmaz
    K2 = raf.karne_guncelle(K, oz, "2026-06-02", E, 30, onceki_durum={"ram": "AÇIK"})
    assert len(K2) == 1
    # pencere kapanıp yeniden açılınca → yeni kayıt
    K3 = raf.karne_guncelle(K, oz, "2026-06-03", E, 30, onceki_durum={"ram": "sakin"})
    assert len(K3) == 2


def test_azami_iskonto_gpt_ornegi():
    # alış 10.000, raf 13.000, mevduat %8, hedef kâr 500 TL (=%5), gider yok → 1 − 10.000×1,13/13.000 = %13,1
    assert raf.azami_iskonto(1.3, 8, 5) == 13.1
    assert raf.azami_iskonto(1.0, 10) < 0                    # raf yükselmediyse mevduatı geçemez

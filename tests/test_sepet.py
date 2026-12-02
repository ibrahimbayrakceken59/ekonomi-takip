import pandas as pd

from firsat import sepet

SATIR = ('<span class="pb_v8"><span class="pt_v8 ">{f}<i>,00 TL</i></span></span><span class="w_v8">'
         '<span class="stock_v8">{st}</span> <span class="sd_v8" title="Gönderi Süresi">{t} iş günü</span></span>'
         '<span class="w_v8"><span class="v_v8">{sat}</span></span>')
HTML = ("""<script type="application/ld+json">{"@context":"https://schema.org","@type":"Product","name":"Patriot Viper Venom 16 GB 6000 MHz CL30 PVV516G60C30 DDR5 Ram",
"brand":{"@type":"Brand","name":"Patriot"},"sku":"774247849","additionalProperty":[{"@type":"PropertyValue","name":"Kapasite","value":"16 GB"}],
"offers":{"@type":"AggregateOffer","lowPrice":"15999.00","highPrice":"58330.78","offerCount":"79","availability":"https://schema.org/InStock"}}</script>
<p class="spt_v8"><b>79 satıcı içinde kargo dahil en ucuz fiyat seçeneği</b></p>"""
        + SATIR.format(f="15.999", st="Stokta 10 adet", t=1, sat='Satıcı: <img class="v1" src="x" alt="A"/>')   # vitrin
        + SATIR.format(f="15.999", st="Stokta 10 adet", t=1, sat='<img src="x" alt="A"/>')
        + SATIR.format(f="16.349", st="Stokta  100+ adet", t=3, sat="<b>B</b>")
        + SATIR.format(f="16.500", st="Stokta ", t=2, sat='<img src="x" alt="A"/>'))


def test_ayristir_alanlari_ve_stok_sifir_yazilmaz():
    o, urun = sepet.ayristir(HTML)
    assert o["en_dusuk"] == 15999.0 and o["teklif_sayisi"] == 79 and o["satici_sayisi_metin"] == 79
    assert o["listelenen_satir"] == 3 and o["benzersiz_satici_listede"] == 2
    assert o["stok_adet_alt_sinir"] == 110 and o["stok_sansurlu_satir"] == 1 and o["stok_belirtilmeyen_satir"] == 1
    assert o["teslim_gun_medyan"] == 2.0 and o["availability"] == "InStock" and o["eksik_alanlar"] == ""
    assert o["en_dusuk_satici"] == "A" and o["en_dusuk_stok"] == "Stokta 10 adet" and o["ikinci_en_dusuk"] == 16349.0
    o2, _ = sepet.ayristir("<html></html>")
    assert o2["stok_adet_alt_sinir"] is None and o2["en_dusuk"] is None    # bilinmeyen sıfır değil


def test_model_kodu():
    assert sepet.model_kodu("Patriot Viper Venom 16 GB 6000 MHz CL30 PVV516G60C30 DDR5 Ram") == "PVV516G60C30"


def _pop(k, ids):
    return [{"id": str(i), "ad": f"{k} {i}", "fiyat": 100.0, "url": f"u/{i}"} for i in ids]


def test_sepet_sabit_kalir_ve_pasif_urun_ayri_seriyle_degisir():
    E = {"sepet_urun_sayisi": 3, "sepet_pasif_gun": 2}
    ok = lambda url: (200, HTML)
    U, G = sepet.gunluk(None, None, {"ram": _pop("ram", [1, 2, 3, 4, 5])}, "2026-01-01", E, ok, 0)
    assert list(U["akakce_id"]) == ["1", "2", "3"]
    # ertesi gün popüler liste değişti: sepet DEĞİŞMEZ
    U, G = sepet.gunluk(U, G, {"ram": _pop("ram", [9, 8, 7])}, "2026-01-02", E, ok, 0)
    assert list(U["akakce_id"]) == ["1", "2", "3"] and len(G) == 6
    # ürün 2 iki gün üst üste alınamıyor → pasif, yerine popülerdeki ilk yeni ürün (ayrı seri)
    kotu = lambda url: (404, None) if url == "u/2" else (200, HTML)
    U, G = sepet.gunluk(U, G, {"ram": _pop("ram", [9, 8])}, "2026-01-03", E, kotu, 0)
    U, G = sepet.gunluk(U, G, {"ram": _pop("ram", [9, 8])}, "2026-01-04", E, kotu, 0)
    assert U.set_index("akakce_id").loc["2", "durum"] == "pasif"
    assert "9" in set(U["akakce_id"]) and (G["akakce_id"] == "2").sum() == 4    # eski geçmiş korunur


def test_teklifsiz_urun_takipten_cikmaz_haftalik_izlenir_404_pasif_olur():
    E = {"sepet_urun_sayisi": 2, "sepet_pasif_gun": 2}
    teklifsiz = HTML.replace('"offerCount":"79"', '"offerCount":"0"')
    f = lambda url: (200, teklifsiz) if url == "u/1" else (404, None)
    U, G = sepet.gunluk(None, None, {"ram": _pop("ram", [1, 2, 3, 4])}, "2026-01-01", E, f, 0)
    U, G = sepet.gunluk(U, G, {"ram": _pop("ram", [1, 2, 3, 4])}, "2026-01-02", E, f, 0)
    d = U.set_index("akakce_id")
    assert d.loc["1", "durum"] == "dusuk_siklik" and d.loc["1", "pasif_neden"] == "teklifsiz"
    assert d.loc["2", "durum"] == "pasif" and d.loc["2", "pasif_neden"] == "sayfa_yok"
    n1 = (G["akakce_id"] == "1").sum()
    U, G = sepet.gunluk(U, G, {"ram": _pop("ram", [1, 2, 3, 4])}, "2026-01-03", E, f, 0)
    assert (G["akakce_id"] == "1").sum() == n1                    # 7 gün dolmadan tekrar çekilmez
    U, G = sepet.gunluk(U, G, {"ram": _pop("ram", [1, 2, 3, 4])}, "2026-01-09", E, f, 0)
    assert (G["akakce_id"] == "1").sum() == n1 + 1                # haftalık izleme


def test_mevzuat_gunluk_ilgili_basliklar_ve_mukerrer():
    from types import SimpleNamespace
    from firsat import mevzuat
    asil = ('<a href="20261128-3.htm">–– 4760 Sayılı Özel Tüketim Vergisi Kanununa Ekli Listede Değişiklik (Karar Sayısı: 1)</a>'
            '<a href="20261128-4.htm">–– Üniversite Yönetmeliğinde Değişiklik Yapılmasına Dair Yönetmelik</a>'
            '<a href="http://x/ilanlar/eskiilanlar/2026/11/20261128-1.htm">YARGI İLANLARI ve diğer ilanlar burada</a>'
            '<a href="http://www.resmigazete.gov.tr/eskiler/2026/11/20261128M1.htm">Mükerrer</a>')
    muk = '<a href="20261128M1-1.pdf">–– İthalatta İlave Gümrük Vergisi Uygulanmasına İlişkin Kararda Değişiklik</a>'
    def getir(u):
        icerik = muk if "M1.htm" in u else asil
        return SimpleNamespace(status_code=200, content=icerik.encode("windows-1254"))
    G, ozet = mevzuat.gunluk(None, "2026-11-28", getir)
    assert len(G) == 2 and set(G["sayi"]) == {"asil", "20261128M1"} and ozet["toplam_baslik"] == 4


def test_mevzuat_stopaj_karari_ayri_isaretlenir():
    from types import SimpleNamespace
    from firsat import mevzuat
    asil = ('<a href="20250709-5.htm">–– 2006/10731 Sayılı Bakanlar Kurulu Kararı Eki Kararda Değişiklik Yapılmasına Dair Karar (Karar Sayısı: 10197)</a>'
            '<a href="20250709-6.htm">–– Gelir Vergisi Kanununun Geçici 67 nci Maddesi Kapsamında Tevkifat Oranlarına İlişkin Karar</a>'
            '<a href="20250709-7.htm">–– Üniversite Yönetmeliğinde Değişiklik Yapılmasına Dair Yönetmelik</a>')
    getir = lambda u: SimpleNamespace(status_code=200, content=asil.encode("windows-1254"))
    G, ozet = mevzuat.gunluk(None, "2025-07-09", getir)
    assert len(ozet["stopaj"]) == 2 and len(G) == 2

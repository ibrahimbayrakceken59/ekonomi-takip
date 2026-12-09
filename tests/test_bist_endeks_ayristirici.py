"""BIST endeks duyurusu ayrıştırıcısı (eleştiri 2026-12-07 önemli 1): sütun konumu HTML hücrelerinden okunur, boş hücre kaydırma yapmaz,
yumuşak 404 başarı sayılmaz."""
import importlib.util, pathlib

_p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "tarihsel" / "bist_endeks_metaveri.py"
_s = importlib.util.spec_from_file_location("bem", _p); bem = importlib.util.module_from_spec(_s); _s.loader.exec_module(bem)

MENU = "<div>Kurumsal Borsa İstanbul Hakkında BIST Pay Endeksleri Dönemsel Değişiklikleri</div>"


def _sayfa(tablolar, colspan=True):
    cs = ' colspan="3"' if colspan else ""
    govde = ""
    for ad, satirlar in tablolar:
        govde += f'<table><tr><td colspan="9"><strong>{ad} ENDEKSİ</strong></td></tr>'
        govde += f"<tr><th{cs}>ALINACAK PAYLAR</th><th{cs}>ÇIKARILACAK PAYLAR</th><th{cs}>YEDEK PAYLAR</th></tr>"
        for s in satirlar:
            govde += "<tr>" + "".join(f"<td>{x}</td>" for x in s) + "</tr>"
        govde += "</table>"
    return (f"<html><body>{MENU}<h1>BIST Pay Endeksleri Dönemsel Değişiklikleri</h1><p>21.09.2026</p>"
            f"<p>01.10.2026-31.12.2026 için aşağıda yer alan değişikliklerin yapılmasına karar verilmiştir.</p>{govde}</body></html>")


E = "&nbsp;"
B30 = [["1", "TRMET", "TR ANADOLU METAL MADENCILIK", "1", "DSTKF", "DESTEK FINANS FAKTORING", "1", "BTCIM", "BATICIM BATI ANADOLU"],
       [E, E, E, E, E, E, "2", "TURSG", "TURKIYE SIGORTA"],
       [E, E, E, "2", "TTKOM", "TURK TELEKOM", E, E, E]]


def test_sutun_konumu_ve_bos_hucre():
    p = bem.ayristir(_sayfa([("BIST 30", B30)]))
    assert p["duyuru_tarihi"] == "2026-09-21"
    assert (p["yururluk_bas"], p["yururluk_bit"]) == ("2026-10-01", "2026-12-31")
    k = {(s["tur"], s["kod"]) for s in p["satirlar"]}
    assert k == {("alinacak", "TRMET"), ("cikarilacak", "DSTKF"), ("yedek", "BTCIM"), ("yedek", "TURSG"), ("cikarilacak", "TTKOM")}
    assert all(s["endeks"] == "BIST 30" for s in p["satirlar"])


def test_colspansiz_baslik_esit_bolunur():
    p = bem.ayristir(_sayfa([("BIST 30", B30), ("BIST 100", [["1", "ADEL", "ADEL KALEMCILIK", "1", "BFREN", "BOSCH", "1", "CVKMD", "CVK"]])], colspan=False))
    k = {(s["endeks"], s["tur"], s["kod"]) for s in p["satirlar"]}
    assert ("BIST 30", "cikarilacak", "TTKOM") in k and ("BIST 100", "alinacak", "ADEL") in k and ("BIST 100", "yedek", "CVKMD") in k


def test_yumusak_404():
    assert bem.yumusak_404("<html><body>menü Hata! Dosya Bulunamadı!</body></html>")
    assert not bem.yumusak_404(_sayfa([("BIST 30", B30)]))


def test_donemsel_filtre():
    assert bem.donemsel_mi("https://borsaistanbul.com/duyuru/15598/bist-pay-endeksleri-donemsel-degisiklikleri")
    assert bem.donemsel_mi("http://borsaistanbul.com/duyuru/11428/2020-yili-birinci-uc-aylik-donemi-icin-bist-pay-endeksleri-kapsaminda-yer-alacak-paylarda-degisiklik-yapilmistir")
    assert not bem.donemsel_mi("http://borsaistanbul.com/duyuru/11424/2020-yili-birinci-uc-aylik-donemi-icin-bist-kyd-fon-endeksleri-donemsel-degisiklikler-calismasi-tamamlandi")


def test_liste_satirlari_ve_donemsel_baslik():
    h = ('<table><tr class="table-tr"><td>21.09.2026</td><td><a href="https://www.kap.org.tr/tr/Bildirim/1666347">BIST Pay Endeksleri Dönemsel Değişiklikleri</a></td>'
         '<td>BIST Pay Endeksleri » Gösterge Endeksler</td></tr>'
         '<tr class="table-tr"><td>16.09.2026</td><td><a href="https://www.kap.org.tr/tr/Bildirim/1663800">NET GLOBAL paylarının BIST Pay Endeksleri Kapsamına Dahil Edilmesi</a></td>'
         '<td>x</td></tr><tr class="table-tr"><td>20.09.2017</td><td><a href="/duyuru/11473/x">2017 yılı dördüncü üç aylık dönemi için BIST Pay Endeksleri kapsamında yer alacak paylarda değişiklik yapılmıştır</a></td><td>g</td></tr></table>')
    s = bem.liste_satirlari(h)
    assert [x["tarih"] for x in s] == ["2026-09-21", "2026-09-16", "2017-09-20"]
    assert [bem.donemsel_baslik(x["baslik"]) for x in s] == [True, False, True]
    assert s[2]["href"].startswith("https://borsaistanbul.com/duyuru/11473")


# ---- v3: eleştiri 2026-12-08 önemli 1, küçük 1–3 — gerçek ham HTML'ler (tarihsel-sonuc-bist dalı, bist_endeks2/ham), beklenenler elle yazıldı
import gzip

_HAM = pathlib.Path(__file__).resolve().parent / "veri" / "bist_ham"


def _ham(i):
    return bem.ayristir(gzip.open(_HAM / f"{i}.html.gz", "rt", encoding="utf-8").read())


def _b100(p, tur):
    return [r["kod"] for r in p["satirlar"] if r["endeks"] == "BIST 100" and r["tur"] == tur]


def test_11867_bolunmus_baslik_ve_noktali_kod():
    p = _ham(11867)
    assert _b100(p, "alinacak") == ["TUKAS", "ADESE", "KONYA", "AVOD", "AGHOL"]
    assert _b100(p, "cikarilacak") == ["TATGD", "GOODY", "TSPOR", "KARTN", "GLYHO"]
    assert _b100(p, "yedek") == ["VESBE", "HLGYO", "KLNMA", "TEKTU", "VKGYO"]
    assert any(r["hata"] == "kod_noktali" and r["kod"] == "AVOD" for r in p["satirlar"])
    assert bem.endeks_denetimi(p)[0] == "tam"


def test_11632_etiketsiz_ilk_tablo_girisle_cikarilir():
    p = _ham(11632)
    assert _b100(p, "alinacak") == ["GLYHO", "DOAS", "TRGYO", "HLGYO", "DEVA", "GUSGR"]
    assert _b100(p, "cikarilacak") == ["GENTS", "INDES", "HURGZ", "ADESE", "ISGYO", "OZGYO"]
    assert _b100(p, "yedek") == ["IHEVA", "KAREL", "BANVT", "KLMSN", "TEKTU"]
    assert "endeks_cikarim:BIST 100" in p["sorunlar"]
    assert bem.endeks_denetimi(p)[0] == "tam"


def test_11669_rowspan_satiri_dusmez():
    p = _ham(11669)
    assert _b100(p, "alinacak") == ["LOGO", "IZMDC", "PARSN"]
    assert _b100(p, "cikarilacak") == ["NTHOL", "ERBOS", "AVISA"]
    assert _b100(p, "yedek") == ["ASLAN", "NUGYO", "BMEKS", "BRYAT", "ITTFH"]
    assert not [x for x in p["sorunlar"] if x.startswith("genislik")]


def test_12189_unvan_listesi_kod_sayilmaz():
    p = _ham(12189)
    assert all(r["kod"] is None and r["hata"] == "unvan_listesi" for r in p["satirlar"])
    assert bem.endeks_denetimi(p) == ("basarisiz", ["endeks_eksik:BIST 100"])


def test_endeks_denetimi_tablo_yoksa_basarisiz():
    p = bem.ayristir(_sayfa([("BIST 30", B30)]))
    assert bem.endeks_denetimi(p)[0] == "basarisiz"

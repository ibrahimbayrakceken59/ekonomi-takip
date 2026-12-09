"""BIST pay endeksleri dönemsel değişiklikleri (katalog 37) — tam arşiv OLAY LİSTESİ + fiyat METAVERİSİ (8 Aralık 2026 otonom oturumu).

Eleştiri 2026-12-07 önemli 1, 2 ve küçük 1, 2 için yazıldı; ön kayıttan ÖNCE çalışır.
- Getiri/fiyat HESAPLANMAZ ve YAZILMAZ (D-veri-korlugu). Yahoo'dan yalnız: durum kodu, satır sayısı, ilk/son tarih, boş kapanış sayısı
  ve her olay penceresinde dolu kapanış SAYISI (eksiklik ölçüsü). Fiyat değeri hiçbir dosyaya yazılmaz.
- Duyuru metni (hangi pay alındı/çıkarıldı, tarihler) sonuç değişkeni değildir; yazılır. Ham HTML saklanır (ayrıştırıcı sonradan
  çevrimdışı düzeltilebilsin).
- Başarı ölçütü (önemli 1): HTTP 200 yetmez. Bir duyuru ancak (i) "ALINACAK" başlıklı en az bir tablo HTML hücrelerinden sütun
  konumuna göre ayrıştırıldıysa, (ii) duyuru tarihi ve (iii) yürürlük dönemi (gg.aa.yyyy-gg.aa.yyyy) bulunduysa "basarili" sayılır.
  "Dosya Bulunamadı"/"Hata!" gövdesi yumuşak 404 sayılır.
- robots.txt kuralı (küçük 1): RFC 9309 §2.3.1.3 — robots.txt 4xx (429 hariç) ise "kısıtlama yok"; 5xx/429/bağlantı hatası ise
  "tümü yasak" (alan hiç istenmez). Bu kural betik başında açıkça uygulanır. Sayfa düzeyinde 401/403/429 alınan alan yeniden denenmez
  (otomatik erişime kapalı kaynak aşılmaz). İstekler arası en az 2 sn.
Çıktı: sonuc/bist_endeks2/ (duyurular.csv, olaylar.csv, yahoo_meta.csv, olay_kapsama.csv, ozet.txt, ham/*.html.gz)"""
import csv, gzip, json, os, re, sys, time
from datetime import datetime, timezone

O = "sonuc/bist_endeks2"
UA = "ekonomi-takip-arastirma/1.0"
KOD = re.compile(r"^[A-Z][A-Z0-9]{2,5}$")
KOD_NOKTALI = re.compile(r"^(?:[A-Z0-9]\.){2,5}[A-Z0-9]\.?$")  # "A.V.O.D" → AVOD (eleştiri 2026-12-08 önemli 1 iii)
TARIH = re.compile(r"\b(\d{2})[./](\d{2})[./](\d{4})\b")
DONEM = re.compile(r"(\d{2}[./]\d{2}[./]\d{4})\s*[-–]\s*(\d{2}[./]\d{2}[./]\d{4})")
ENDEKS_BASLIK = re.compile(r"(BIST[\s\xa0][A-ZÇĞİÖŞÜ0-9 \-\xa0]+?)[\s\xa0]+ENDEKS", re.I)
SUTUN = {"ALINACAK": "alinacak", "ÇIKARILACAK": "cikarilacak", "CIKARILACAK": "cikarilacak", "YEDEK": "yedek"}


def temiz(s):
    return re.sub(r"[\s\xa0]+", " ", (s or "").replace("&nbsp;", " ")).strip()


def tr_upper(s):
    return s.replace("i", "İ").replace("ı", "I").upper()


def yumusak_404(text):
    """Sitenin her sayfasında gizli bir "Hata! Dosya Bulunamadı!" modal şablonu var (8 Ara ilk çalışmada 45/45 yanlış alarm);
    bu yüzden yumuşak 404 = tablo başlığı (ALINACAK) yok VE "Dosya Bulunamadı" metni var. Asıl başarı ölçütü ayrıştırma sonucudur."""
    t = temiz(text)
    return ("Dosya Bulunamadı" in t) and ("ALINACAK" not in tr_upper(t))


def _hucreler(tr, tasinan=None):
    """tr içindeki td/th hücreleri, colspan kadar tekrarlanmış (konum korunur).
    v3 (eleştiri 2026-12-08 küçük 2): `tasinan` = {konum: [kalan_satır, genişlik]} — önceki satırlardaki rowspan hücreleri bu satırda
    boş ("") hücre olarak yerine konur, böylece sütunlar kaymaz. Liste (<li>) ya da <br> ile ayrılmış birden çok unvan içeren hücre
    "\x00LISTE" önekiyle işaretlenir (eleştiri 2026-12-08 küçük 1: 12189'da ilk kelime kod sanılıyordu)."""
    out, pos = [], 0
    tasinan = {} if tasinan is None else tasinan
    def _bosalt():
        nonlocal pos
        while pos in tasinan:
            kalan, gen = tasinan[pos]
            out.append(("", gen))
            if kalan <= 1:
                del tasinan[pos]
            else:
                tasinan[pos] = [kalan - 1, gen]
            pos += gen
    yeni = {}
    for c in tr:
        if not isinstance(c.tag, str) or c.tag.lower() not in ("td", "th"):
            continue
        _bosalt()
        try:
            n = max(1, int(c.get("colspan", "1")))
        except ValueError:
            n = 1
        try:
            rs = max(1, int(c.get("rowspan", "1")))
        except ValueError:
            rs = 1
        metin = temiz(" ".join(c.itertext()))
        if len(c.xpath(".//li")) >= 2 or len([x for x in c.xpath(".//br") if (x.tail or "").strip()]) >= 1:
            metin = "\x00LISTE " + metin
        out.append((metin, n))
        if rs > 1:
            yeni[pos] = [rs - 1, n]
        pos += n
    _bosalt()
    tasinan.update(yeni)
    return out


def _gruplar_baslik(hucreler):
    """Başlık satırından sütun aralıkları: [(tur, bas, son)]."""
    g, pos = [], 0
    for metin, n in hucreler:
        u = tr_upper(metin).replace(" ", "")  # "ALI</strong><strong>NACAK" → "ALI NACAK" (11867)
        tur = next((v for k, v in SUTUN.items() if k in u), None)
        if tur:
            g.append((tur, pos, pos + n))
        pos += n
    return g


def _grup_coz(hucre_metinleri):
    """Bir grup (ör. alınacak) hücrelerinden (sira, kod, unvan). Boşsa None."""
    h = [x for x in hucre_metinleri if x and not re.fullmatch(r"[-–.]+", x)]  # "--", "-----" = değişiklik yok
    if not h:
        return None
    if any(x.startswith("\x00LISTE") for x in h):  # eski biçim: hücrede kod yok, alt alta unvan listesi (12189)
        return {"sira": None, "kod": None, "unvan": " ".join(x.replace("\x00LISTE ", "") for x in h), "hata": "unvan_listesi"}
    sira = None
    if h and re.fullmatch(r"\d{1,3}\.?", h[0]):
        sira = int(h[0].rstrip(".")); h = h[1:]
    if not h:
        return None
    ilk = h[0].split(" ")
    if KOD.match(ilk[0]):
        kod = ilk[0]; unvan = " ".join(ilk[1:] + h[1:]).strip()
    elif KOD_NOKTALI.match(ilk[0]) and KOD.match(ilk[0].replace(".", "")):
        return {"sira": sira, "kod": ilk[0].replace(".", ""), "unvan": " ".join(ilk[1:] + h[1:]).strip(), "hata": "kod_noktali"}
    else:
        return {"sira": sira, "kod": None, "unvan": " ".join(h), "hata": "kod_bulunamadi"}
    return {"sira": sira, "kod": kod, "unvan": unvan, "hata": ""}


def onceki_baslik(tb, derinlik=6):
    """Tablodan önce gelen en yakın "BIST xx ENDEKSİ" başlığı; araya başka tablo girerse aranmaz (menüden sızma olmasın)."""
    el = tb
    for _ in range(derinlik):
        if el is None:
            return None
        for sib in el.itersiblings(preceding=True):
            for parca in (sib.tail or "", " ".join(sib.itertext()) if isinstance(sib.tag, str) else ""):
                parca = temiz(parca)
                parca = parca[-80:]  # yalnız tabloya en yakın 80 karakter: giriş paragrafındaki "BIST 100, BIST 50 ve BIST 30 Endekslerinde" başlık sayılmaz
                ms = [m for m in ENDEKS_BASLIK.finditer(tr_upper(parca)) if " VE " not in m.group(1)]
                if ms:
                    return temiz(ms[-1].group(1))
            if isinstance(sib.tag, str) and (sib.tag == "table" or sib.xpath(".//table")):
                return None
        if el.getparent() is not None and (el.getparent().text or "").strip():
            ms = list(ENDEKS_BASLIK.finditer(tr_upper(temiz(el.getparent().text))))
            if ms:
                return temiz(ms[-1].group(1))
        el = el.getparent()
    return None


def ayristir(html):
    """Duyuru HTML'inden: {'baslik','duyuru_tarihi','yururluk_bas','yururluk_bit','satirlar':[...], 'tablo_sayisi','sorunlar':[...]}"""
    from lxml import html as LH
    doc = LH.fromstring(html)
    for bad in doc.xpath("//script|//style|//*[contains(concat(' ', normalize-space(@class), ' '), ' modal ')]"):
        if bad.getparent() is not None:
            bad.getparent().remove(bad)
    baslik = temiz(" ".join(doc.xpath("//h1")[0].itertext())) if doc.xpath("//h1") else ""
    govde = temiz(" ".join(doc.itertext()))  # öğeler arası boşluk: "21.09.202601.10..." birleşmesin
    # İçerik: başlığın SON geçtiği yerden sonrası (menü/üst bilgi atlanır)
    i = govde.rfind(baslik) if baslik else -1
    icerik = govde[i + len(baslik):] if i >= 0 else govde
    m = TARIH.search(icerik)
    duyuru = f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else None
    d = DONEM.search(icerik)
    iso = lambda s: f"{s[6:10]}-{s[3:5]}-{s[0:2]}"
    yb, ys = (iso(d.group(1)), iso(d.group(2))) if d else (None, None)

    satirlar, sorunlar, endeks, gruplar, tablo = [], [], None, None, 0
    tablo_endeks = {}  # tablo öğesi -> tablonun içindeki başlık satırından endeks
    tasinan_tb = {}    # tablo öğesi -> rowspan taşıma durumu (v3)
    for el in doc.iter("tr"):
        if el.xpath(".//table"):  # içinde tablo olan kapsayıcı satır: kendisi ayrıştırılmaz, iç tablolar ayrıştırılır
            continue
        tb = next(el.iterancestors("table"), None)
        hs = _hucreler(el, tasinan_tb.setdefault(tb, {}))
        u = tr_upper(" ".join(x for x, _ in hs))
        if "ALINACAK" in u.replace(" ", ""):
            gruplar = _gruplar_baslik(hs); tablo += 1
            mm = ENDEKS_BASLIK.search(u.split("ALINACAK")[0]) if "ALINACAK" in u else None
            endeks = temiz(mm.group(1)) if mm else (tablo_endeks.get(tb) or onceki_baslik(tb))
            if not endeks:
                sorunlar.append("endeks_basligi_yok")
            if len(gruplar) < 2:
                sorunlar.append(f"baslik_grubu_az:{endeks}")
            continue
        mm = ENDEKS_BASLIK.search(u)
        if mm and not any(KOD.match(x.split(" ")[0]) and not x.upper().startswith("BIST") for x, _ in hs if x):
            tablo_endeks[tb] = temiz(mm.group(1)); gruplar = None; continue
        if not gruplar or tb is None:
            continue
        duz = []
        for x, n in hs:
            duz += [x] + [""] * (n - 1)
        genislik = max(s for _, _, s in gruplar)
        if len(duz) != genislik:
            # Başlıkta colspan yoksa ve veri satırı 3'ün katıysa eşit böl; değilse sorun olarak kaydet
            if len(duz) % len(gruplar) == 0 and len(duz) > len(gruplar):
                k = len(duz) // len(gruplar)
                gr = [(t, j * k, (j + 1) * k) for j, (t, _, _) in enumerate(gruplar)]
            else:
                sorunlar.append(f"genislik:{endeks}:{len(duz)}!={genislik}")
                continue
        else:
            gr = gruplar
        for t, b, s in gr:
            r = _grup_coz(duz[b:s])
            if r:
                r.update(endeks=endeks, tur=t, _tablo=id(tb)); satirlar.append(r)
    # v3 (eleştiri 2026-12-08 önemli 1 / 11632): girişte sayılan endekslerden ("BIST 100, BIST 50 ve BIST 30 Endekslerinde")
    # tam olarak biri tablosuz kaldıysa VE tam olarak bir tablo etiketsizse, etiketsiz tablo o endekse atanır (sorun: endeks_cikarim).
    giris = sorted(set(temiz(x) for x in re.findall(r"BIST[\s\xa0]\d+", tr_upper(icerik.split("ALINACAK")[0] if "ALINACAK" in tr_upper(icerik) else icerik)[:600])))
    etiketli = {r["endeks"] for r in satirlar if r["endeks"]}
    bos_tablo = {r["_tablo"] for r in satirlar if not r["endeks"]}
    kalan = [g for g in giris if g not in etiketli]
    if len(kalan) == 1 and len(bos_tablo) == 1:
        for r in satirlar:
            if not r["endeks"]:
                r["endeks"] = kalan[0]
        sorunlar.append(f"endeks_cikarim:{kalan[0]}")
    for r in satirlar:
        r.pop("_tablo", None)
    return {"baslik": baslik, "duyuru_tarihi": duyuru, "yururluk_bas": yb, "yururluk_bit": ys, "giris_endeksleri": giris,
            "satirlar": satirlar, "tablo_sayisi": tablo, "sorunlar": sorunlar, "icerik_ilk": icerik[:300]}


ANA_ENDEKS = "BIST 100"


def endeks_denetimi(p, ana=ANA_ENDEKS):
    """v3 (eleştiri 2026-12-08 önemli 1 i): duyuru düzeyi başarı yetmez; ana endeks × dönem birimi denetlenir.
    Döner: (durum, sorunlar) — durum 'tam' | 'kismi' | 'basarisiz'. Kurallar (fiyat görmeden yazıldı):
    - ana endekste kodlu 'alinacak' satırı yoksa → basarisiz (endeks_eksik)
    - ana endekste kodsuz satır (kod_bulunamadi/unvan_listesi) ya da 'genislik' sorunu varsa → kismi
    - ana endekste alınacak sayısı ≠ çıkarılacak sayısı → kismi (denge)
    - girişte sayılan bir endeksin tablosu yoksa → kismi (giris_endeksi_eksik)"""
    s = [r for r in p["satirlar"] if r["endeks"] == ana]
    al = [r for r in s if r["tur"] == "alinacak" and r["kod"]]
    ci = [r for r in s if r["tur"] == "cikarilacak" and r["kod"]]
    sor = []
    if not al:
        return "basarisiz", [f"endeks_eksik:{ana}"]
    if any(not r["kod"] for r in s):
        sor.append(f"kodsuz:{ana}:{sum(not r['kod'] for r in s)}")
    if any(x.startswith(f"genislik:{ana}") for x in p["sorunlar"]):
        sor.append(f"genislik:{ana}")
    if len(al) != len(ci):
        sor.append(f"denge:{ana}:{len(al)}!={len(ci)}")
    et = {r["endeks"] for r in p["satirlar"] if r["endeks"]}
    eksik = [g for g in p.get("giris_endeksleri", []) if g not in et]
    if eksik:
        sor.append("giris_endeksi_eksik:" + ",".join(eksik))
    return ("kismi" if sor else "tam"), sor


def donemsel_mi(href):
    h = href.lower()
    if "bist-pay-endeksleri" not in h:
        return False
    return ("yer-alacak-pay" in h) or ("donemsel-degisiklik" in h)


# ---------------------------------------------------------------- ağ kısmı
_B = "https://borsaistanbul.com/duyuru/"
KAP_BIST = {  # KAP bildirimi -> aynı duyurunun borsaistanbul.com adresi (7 Ara yoklamasında 200 + tablo ile doğrulandı)
    "1666347": _B + "15598/bist-pay-endeksleri-donemsel-degisiklikleri",
    "1619135": _B + "15483/bist-pay-endeksleri-donemsel-degisiklikleri",
    "1336462": _B + "14707/2024-yili-dorduncu-uc-aylik-donemi-icin-bist-pay-endeksleri-kapsaminda-yer-alacak-paylar-belirlenmistir",
    "1299052": _B + "14682/2024-yili-ucuncu-uc-aylik-donemi-icin-bist-pay-endeksleri-kapsaminda-yer-alacak-paylar-belirlenmistir"}


def donemsel_baslik(b):
    """Dönemsel (üç aylık) pay endeksi değişikliği duyurusu mu? Tekil 'kapsamına dahil edilmesi', 'yakın izleme' vb. hariç."""
    u = tr_upper(temiz(b))
    return ("PAY ENDEKSLERİ DÖNEMSEL DEĞİŞİKLİKLERİ" in u) or ("ÜÇ AYLIK DÖNEMİ İÇİN BIST PAY ENDEKSLERİ KAPSAMINDA" in u)


def liste_satirlari(htm):
    """Endeks duyuruları sayfasındaki tablo satırları: tarih, başlık, bağlantı, endeks grubu."""
    from lxml import html as LH
    d = LH.fromstring(htm)
    out = []
    for r in d.xpath('//tr[contains(@class,"table-tr")]'):
        tds = r.xpath("./td")
        a = r.xpath(".//a[@href]")
        if not tds or not a:
            continue
        t = TARIH.search(temiz(" ".join(tds[0].itertext())))
        h = a[0].get("href")
        out.append({"tarih": f"{t.group(3)}-{t.group(2)}-{t.group(1)}" if t else "",
                    "baslik": temiz(" ".join(a[0].itertext()))[:200],
                    "href": h if h.startswith("http") else "https://borsaistanbul.com" + h,
                    "grup": temiz(" ".join(tds[-1].itertext()))[:120]})
    return out


def csvyaz(ad, rows):
    if not rows:
        open(f"{O}/{ad}", "w").write(""); return
    alanlar = list(dict.fromkeys(k for r in rows for k in r))
    with open(f"{O}/{ad}", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=alanlar); w.writeheader(); w.writerows(rows)


def main():
    import requests, urllib.robotparser
    os.makedirs(f"{O}/ham", exist_ok=True)
    S = requests.Session(); S.headers["User-Agent"] = UA
    log = []

    def yaz(b, x):
        s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)[:3000]
        log.append(f"### {b}\n{s}\n"); print(b, s[:300], flush=True)

    def get(url, **p):
        try:
            r = S.get(url, params=p, timeout=40); return r.status_code, r
        except Exception as e:
            return -1, str(e)[:200]

    # robots.txt — RFC 9309
    robots, yasak_alan = {}, set()
    for alan in ["borsaistanbul.com", "www.borsaistanbul.com", "www.kap.org.tr"]:
        k, r = get(f"https://{alan}/robots.txt")
        rp = urllib.robotparser.RobotFileParser()
        if k == 200:
            rp.parse(r.text.splitlines()); robots[alan] = rp; karar = "robots.txt okundu, kurallara uyulur"
        elif 400 <= k < 500 and k != 429:
            rp.parse([]); robots[alan] = rp; karar = "RFC 9309: 4xx → kısıtlama yok (erişilebilir)"
        else:
            yasak_alan.add(alan); karar = "RFC 9309: 5xx/429/hata → tümü yasak; alan istenmez"
        yaz(f"robots {alan} [{k}]", karar); time.sleep(2)

    kapali = set(yasak_alan)
    son_istek = [0.0]

    def nazik_get(url):
        alan = url.split("/")[2]
        if alan in kapali:
            return "kapali", None
        rp = robots.get(alan)
        if rp is not None and not rp.can_fetch(UA, url):
            return "robots", None
        bekle = 2.0 - (time.time() - son_istek[0])
        if bekle > 0:
            time.sleep(bekle)
        k, r = get(url); son_istek[0] = time.time()
        if k in (401, 403, 429) or k == -1:
            kapali.add(alan); yaz(f"ALAN KAPANDI [{k}] {url}", "yeniden denenmeyecek")
        return k, r

    # 1) Liste sayfası: tüm duyurular tek HTML tablosunda (tarih | başlık+bağlantı | ... | endeks grubu); sayfalama istemci tarafında (JS).
    #    8 Ara ilk çalışma: yalnız /duyuru/ bağlantıları sayılınca 2024 sonrası dönemler kaçtı (o satırlar KAP'a bağlanıyor).
    kok = "https://borsaistanbul.com/bist-endeksleri/endeks-duyurulari"
    k, r = nazik_get(kok)
    if k != 200:
        yaz("liste sayfası alınamadı", str(k)); open(f"{O}/ozet.txt", "w").write("\n".join(log)); sys.exit(1)
    open(f"{O}/ham/liste_1.html", "w").write(r.text)
    satirlar_l = liste_satirlari(r.text)
    for s_ in satirlar_l:
        s_["donemsel"] = int(donemsel_baslik(s_["baslik"]))
    csvyaz("liste.csv", satirlar_l)
    adaylar = sorted([s_ for s_ in satirlar_l if s_["donemsel"]], key=lambda v: v["tarih"])
    yaz("liste", {"satir": len(satirlar_l), "donemsel": len(adaylar),
                  "kap_baglantili_donemsel": sum("kap.org.tr" in a["href"] for a in adaylar),
                  "ilk": adaylar[0]["tarih"] if adaylar else None, "son": adaylar[-1]["tarih"] if adaylar else None})

    # 2) Her duyuru
    drows, olaylar = [], []
    for a in adaylar:
        denemeler = [a["href"]]
        kapno = re.search(r"kap\.org\.tr/tr/Bildirim/(\d+)", a["href"])
        if kapno and kapno.group(1) in KAP_BIST:  # aynı duyurunun borsaistanbul.com kopyası (7 Ara yoklamasında bulunan kimlikler)
            denemeler = [KAP_BIST[kapno.group(1)]] + denemeler
        else:
            alt = a["href"].replace("://www.", "://") if "://www." in a["href"] else a["href"].replace("://", "://www.", 1)
            denemeler.append(alt)
        a["id"] = (re.search(r"/duyuru/(\d+)", denemeler[0]) or kapno).group(1) if (re.search(r"/duyuru/(\d+)", denemeler[0]) or kapno) else a["tarih"]
        sonuc = {"id": a["id"], "url": a["href"], "liste_baslik": a["baslik"], "liste_tarihi": a["tarih"]}
        for j, url in enumerate(denemeler):
            k, r = nazik_get(url)
            sonuc.update(http=k, kullanilan_url=url)
            if k != 200:
                sonuc.update(durum="basarisiz", neden=f"http_{k}")
                if k != 404:  # yalnız 404'te diğer alan adı (www/çıplak) denenir; 401/403/429/hata/robots'ta denenmez
                    break
                continue
            with gzip.open(f"{O}/ham/{a['id']}.html.gz", "wt") as f:
                f.write(r.text)
            if yumusak_404(r.text):
                sonuc.update(durum="basarisiz", neden="yumusak_404"); continue
            try:
                p = ayristir(r.text)
            except Exception as e:
                sonuc.update(durum="basarisiz", neden=f"ayristirma_hatasi:{str(e)[:80]}"); break
            ekler = sorted(set(re.findall(r'href="([^"]+\.(?:pdf|xlsx?))"', r.text, re.I)))
            eksik = [n for n, v in [("tablo", p["tablo_sayisi"]), ("duyuru_tarihi", p["duyuru_tarihi"]), ("yururluk", p["yururluk_bas"])] if not v]
            kodlu = [s for s in p["satirlar"] if s["kod"]]
            sonuc.update(baslik=p["baslik"], duyuru_tarihi=p["duyuru_tarihi"], yururluk_bas=p["yururluk_bas"], yururluk_bit=p["yururluk_bit"],
                         tablo_sayisi=p["tablo_sayisi"], satir=len(p["satirlar"]), kodlu_satir=len(kodlu),
                         kodsuz_satir=len(p["satirlar"]) - len(kodlu), endeksler="|".join(sorted({s["endeks"] or "?" for s in p["satirlar"]})),
                         sorunlar="|".join(p["sorunlar"])[:500], ekler="|".join(ekler)[:500])
            if eksik or not kodlu:
                sonuc.update(durum="basarisiz", neden="eksik:" + ",".join(eksik or ["kodlu_satir"]))
            else:
                sonuc.update(durum="basarili", neden="")
                for s in p["satirlar"]:
                    olaylar.append({"duyuru_id": a["id"], "duyuru_tarihi": a["tarih"] or p["duyuru_tarihi"], "metin_tarihi": p["duyuru_tarihi"], "yururluk_bas": p["yururluk_bas"],
                                    "yururluk_bit": p["yururluk_bit"], **{x: s[x] for x in ("endeks", "tur", "sira", "kod", "unvan", "hata")}})
            break
        drows.append(sonuc)

    csvyaz("duyurular.csv", drows); csvyaz("olaylar.csv", olaylar)
    basarili = [d for d in drows if d.get("durum") == "basarili"]
    from collections import Counter
    yaz("duyuru sonuçları", {"aday": len(drows), "basarili": len(basarili),
                             "basarisiz_neden": Counter(d.get("neden", "") for d in drows if d.get("durum") != "basarili")})
    # Beklenen dönem sayısı: ilk ve son yürürlük arasındaki her çeyrek
    ceyrek = sorted({d["yururluk_bas"][:7] for d in basarili if d.get("yururluk_bas")})
    if ceyrek:
        y0, m0 = map(int, ceyrek[0].split("-")); y1, m1 = map(int, ceyrek[-1].split("-"))
        bek = [f"{y}-{m:02d}" for y in range(y0, y1 + 1) for m in (1, 4, 7, 10) if (y, m) >= (y0, m0) and (y, m) <= (y1, m1)]
        yaz("dönem kapsaması", {"ilk": ceyrek[0], "son": ceyrek[-1], "beklenen_ceyrek": len(bek), "bulunan": len(ceyrek),
                                "eksik": [b for b in bek if b not in ceyrek], "ceyrek_disi_yururluk": [c for c in ceyrek if c not in bek]})

    # 3) Yahoo metaverisi: yalnız sayımlar, fiyat değeri yazılmaz
    kodlar = sorted({o["kod"] for o in olaylar if o["kod"]} | {"XU100", "XU030", "XU050"})
    p1 = int(datetime(2014, 1, 1, tzinfo=timezone.utc).timestamp()); p2 = int(time.time())
    meta, gunler = [], {}
    for kd in kodlar:
        sem = f"{kd}.IS"
        k, r = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sem}", period1=p1, period2=p2, interval="1d")
        satir = {"kod": kd, "http": k, "satir": 0, "ilk": "", "son": "", "bos_kapanis": "", "hata": ""}
        if k == 200:
            try:
                res = r.json()["chart"]["result"][0]
                ts = res.get("timestamp") or []
                cl = res["indicators"]["quote"][0].get("close") or []
                dolu = {time.strftime("%Y-%m-%d", time.gmtime(t)) for t, c in zip(ts, cl) if c is not None}
                gunler[kd] = dolu
                satir.update(satir=len(ts), ilk=time.strftime("%Y-%m-%d", time.gmtime(ts[0])) if ts else "",
                             son=time.strftime("%Y-%m-%d", time.gmtime(ts[-1])) if ts else "", bos_kapanis=len(ts) - len(dolu))
            except Exception as e:
                satir["hata"] = str(e)[:150]
        else:
            satir["hata"] = (r.text[:150] if hasattr(r, "text") else str(r)[:150])
        meta.append(satir); time.sleep(0.7)

    # Bulunamayan kodlar için unvanla Yahoo araması (kod değişikliği eşlemesi adayı; yalnız sembol listesi)
    unvan = {}
    for o in olaylar:
        if o["kod"]:
            unvan.setdefault(o["kod"], o["unvan"])
    bulunamayan = [m["kod"] for m in meta if not gunler.get(m["kod"])]
    arama = {}
    for kd in bulunamayan:
        q = unvan.get(kd, kd)
        k, r = get("https://query1.finance.yahoo.com/v1/finance/search", q=q, quotesCount=6, newsCount=0)
        try:
            arama[kd] = {"sorgu": q, "http": k, "adaylar": [x.get("symbol") for x in r.json().get("quotes", []) if str(x.get("symbol", "")).endswith(".IS")]} if k == 200 else {"sorgu": q, "http": k}
        except Exception as e:
            arama[kd] = {"sorgu": q, "http": k, "hata": str(e)[:100]}
        time.sleep(0.7)
    for m in meta:
        if m["kod"] in arama:
            m["arama_adaylari"] = "|".join(arama[m["kod"]].get("adaylar", []) or [])
    csvyaz("yahoo_meta.csv", meta)

    # Olay penceresi kapsaması: [duyuru − 30 gün, yürürlük + 30 gün] içinde dolu kapanış SAYISI (eksiklik ölçüsü)
    import pandas as pd
    kap = []
    takvim = sorted(gunler.get("XU100", set()))
    for o in olaylar:
        if not o["kod"] or not o["duyuru_tarihi"] or not o["yururluk_bas"]:
            continue
        a = (pd.Timestamp(o["duyuru_tarihi"]) - pd.Timedelta(days=30)).strftime("%Y-%m-%d")
        b = (pd.Timestamp(o["yururluk_bas"]) + pd.Timedelta(days=30)).strftime("%Y-%m-%d")
        tk = [g for g in takvim if a <= g <= b]
        dolu = gunler.get(o["kod"], set())
        n = sum(1 for g in tk if g in dolu)
        kap.append({"duyuru_id": o["duyuru_id"], "endeks": o["endeks"], "tur": o["tur"], "kod": o["kod"],
                    "takvim_gunu": len(tk), "dolu_kapanis": n, "tam": int(len(tk) > 0 and n >= 0.9 * len(tk))})
    csvyaz("olay_kapsama.csv", kap)
    kp = pd.DataFrame(kap)
    if len(kp):
        oz = kp.groupby(["endeks", "tur"]).agg(olay=("kod", "size"), tam=("tam", "sum"), hic_yok=("dolu_kapanis", lambda s: int((s == 0).sum()))).reset_index()
        yaz("olay kapsaması (endeks × tür)", oz.to_dict("records"))
    yaz("yahoo", {"kod": len(meta), "seri_bulunamayan": len(bulunamayan), "bulunamayan": bulunamayan[:200],
                  "arama_aday_bulunan": sum(1 for v in arama.values() if v.get("adaylar"))})
    open(f"{O}/ozet.txt", "w").write("\n".join(log))


if __name__ == "__main__":
    main()

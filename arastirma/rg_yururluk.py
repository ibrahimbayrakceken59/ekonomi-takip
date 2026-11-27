"""G1 araştırma aracı: aday kararların tam metninden yürürlük ifadelerini ve temel kimlik alanlarını çıkarır.
Sınıflandırma (A–F) YAPMAZ; ham ifadeleri ve hesaplanabilen gecikmeyi verir.
Kullanım: python arastirma/rg_yururluk.py <adaylar.csv> <metin_klasoru> <durum_csv_glob> <cikti.csv>"""
import glob, re, sys
import pandas as pd

AY = r"(\d{1,2})[/.](\d{1,2})[/.](\d{4})"
SIRA = {"birinci": 1, "ikinci": 2, "üçüncü": 3, "beşinci": 5, "yedinci": 7, "onuncu": 10, "on beşinci": 15,
        "onbeşinci": 15, "yirminci": 20, "otuzuncu": 30, "kırk beşinci": 45, "altmışıncı": 60, "doksanıncı": 90}


def gecikmeler(metin, yayim):
    """Her 'yürürlüğe girer' cümlesi için (ifade, gecikme_gun|None)."""
    t = re.sub(r"\s+", " ", metin)
    out = []
    for m in re.finditer(r"([^.;:]{0,260}?yürürlüğe gir(?:er|ecektir|mektedir)[^.;]{0,60})", t, re.I):
        c = m.group(1).strip()
        g = None
        dt = re.findall(AY, c)
        if re.search(r"yayım[ıi] tarihinde yürürlüğe|yayımlandığı tarihte yürürlüğe", c, re.I) and not re.search(
                r"\d+\s*(?:inci|ıncı|üncü|uncu|nci|ncı|ncü|ncu)?\s*madde\w*\s+\d{1,2}/\d{1,2}/\d{4}", c, re.I):
            g = 0                                   # "X tarihinden geçerli olmak üzere yayımı tarihinde": yürürlük 0, etki geriye
        elif re.search(r"yayım[ıi] tarihinde|yayımlandığı tarihte|yayımı tarihinden geçerli", c, re.I) and not dt:
            g = 0
        elif re.search(r"yayım(?:ını|ı tarihini) (?:izleyen|takip eden) gün", c, re.I):
            g = 1
        elif re.search(r"yayımını izleyen ayın başında|yayımını izleyen ayın ilk günü", c, re.I):
            g = ((yayim + pd.offsets.MonthBegin(1)) - yayim).days
        elif (n := re.search(r"yayım(?:ı|ından) (?:tarihinden )?itibaren (\d+) gün sonra", c, re.I)):
            g = int(n.group(1))
        elif (n := re.search(r"yayım[ıi] tarihini (?:takip|izleyen) eden (\d+)\s*\w*\s*gün", c, re.I)):
            g = int(n.group(1))
        elif (n := re.search(r"yayım(?:ını|ı tarihini) (?:takip eden|izleyen) ([a-zçğıöşü ]+?)\s*gün", c, re.I)) and n.group(1).strip().lower() in SIRA:
            g = SIRA[n.group(1).strip().lower()]
        elif dt:
            gler = []
            for d, mo, y in dt:
                try:
                    gler.append((pd.Timestamp(int(y), int(mo), int(d)) - yayim).days)
                except ValueError:
                    pass
            g = max(gler) if gler else None       # cümledeki en ileri tarih (ilk tarih çoğu kez atıf)
        out.append((c[-300:], g))
    return out


SINIF = [(0, 0, "aynı gün"), (1, 3, "1–3 gün"), (4, 6, "4–6 gün"), (7, 14, "7–14 gün"), (15, 30, "15–30 gün"), (31, 10**6, "30+ gün")]


def sinif(g):
    if g is None:
        return "belirlenemedi"
    if g < 0:
        return "geçmişe yürür"
    return next(s for a, b, s in SINIF if a <= g <= b)


def maddeler(metin):
    """Metni MADDE bloklarına böler: [(madde_etiketi, metin)]."""
    t = re.sub(r"[ \t]+", " ", metin)
    parca = re.split(r"\n?\s*((?:GEÇİCİ |Geçici )?MADDE\s*\d+\s*[-–—])", t)
    out = []
    for i in range(1, len(parca) - 1, 2):
        out.append((re.sub(r"\s+", " ", parca[i]).strip(" -–—"), re.sub(r"\s+", " ", parca[i + 1]).strip()[:1500]))
    return out


def main(adaylar, klasor, durum_glob, cikti, ocr_klasor=None, madde_cikti=None):
    A = pd.read_csv(adaylar)
    D = pd.concat([pd.read_csv(f) for f in glob.glob(durum_glob)]).set_index("no")
    satir = []
    for no, a in A.iterrows():
        yol = f"{klasor}/{no}.txt"
        try:
            metin = open(yol, encoding="utf-8").read()
        except FileNotFoundError:
            metin = ""
        if no in D.index and D.loc[no, "tur"] == "htm":
            metin = re.sub(r"<[^>]+>", " ", metin)
        kaynak = "metin"
        if ocr_klasor and len(metin) < 1000:
            try:
                metin = open(f"{ocr_klasor}/{no}.txt", encoding="utf-8").read(); kaynak = "ocr"
            except FileNotFoundError:
                kaynak = "ocr_basarisiz" if glob.glob(f"{ocr_klasor}/{no}.hata") else "metin_yok"
        yayim = pd.Timestamp(a["tarih"])
        gk = gecikmeler(metin, yayim)
        gs = [g for _, g in gk if g is not None]
        karar = re.search(r"Karar Sayısı\s*:?\s*(\d+)", a["baslik"] + " " + metin[:3000])
        teblig = re.search(r"Tebliğ\s*\(?\s*(?:Tebliğ )?No\s*:?\s*([\w/\-\.]+)", a["baslik"] + " " + metin[:3000])
        md = maddeler(metin)
        yur = [m for m in md if re.search(r"yürürlüğe gir", m[1], re.I)]
        if madde_cikti is not None:
            madde_cikti.append({"no": no, "yayim": a["tarih"], "baslik": a["baslik"], "kaynak": kaynak,
                                "yururluk_maddeleri": [f"{e}: {m}" for e, m in yur],
                                "maddeler": [{"madde": e, "metin": m} for e, m in md]})
        satir.append({"no": no, "yayim": a["tarih"], "baslik": a["baslik"], "url": a["url"], "metin_kaynagi": kaynak,
                      "geriye_etkili": bool(re.search(r"tarihinden geçerli olmak üzere", metin)),
                      "madde_sayisi": len(md),
                      "tur": D.loc[no, "tur"] if no in D.index else None, "karakter": len(metin),
                      "karar_no": karar.group(1) if karar else "", "teblig_no": teblig.group(1) if teblig else "",
                      "gtip_sayisi": len(set(re.findall(r"\b\d{4}\.\d{2}(?:\.\d{2}){0,3}\b", metin))),
                      "yururluk_ifade_sayisi": len(gk),
                      "min_gecikme_gun": min(gs) if gs else None, "max_gecikme_gun": max(gs) if gs else None,
                      "max_gecikme_sinifi": sinif(max(gs) if gs else None),
                      "yururluk_ifadeleri": " || ".join(c for c, _ in gk)[:2000],
                      "dogrulama": "otomatik çıkarım, elle doğrulanmadı"})
    T = pd.DataFrame(satir)
    T.to_csv(cikti, index=False)
    print(len(T), T.max_gecikme_sinifi.value_counts().to_dict())


if __name__ == "__main__":
    import json
    M = []
    main(*sys.argv[1:5], ocr_klasor=sys.argv[5] if len(sys.argv) > 5 else None, madde_cikti=M)
    if len(sys.argv) > 6:
        with open(sys.argv[6], "w", encoding="utf-8") as f:
            for m in M:
                f.write(json.dumps(m, ensure_ascii=False) + "\n")

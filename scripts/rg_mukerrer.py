"""Resmî Gazete mükerrer sayıları: her günün fihristinde YYYYMMDDM<n>.htm bağlantılarını bulur, her mükerrer
sayfanın başlıklarını çıkarır. Çıktı: rg_mukerrer.csv (tarih, mukerrer, sira, baslik, bag) ve
rg_mukerrer_durum.csv (tarih, http, mukerrer_sayisi, yayin_yok, hata).
Kullanım: python rg_mukerrer.py <tarih_listesi.txt> <parca_no> <parca_sayisi>"""
import csv, html, re, sys, time
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
tarihler = [x.strip() for x in open(sys.argv[1]) if x.strip()][int(sys.argv[2])::int(sys.argv[3])]


def getir(url):
    bekle = 5
    for _ in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=40)
            if r.status_code in (429, 503):
                time.sleep(bekle); bekle *= 3; continue
            return r, ""
        except requests.RequestException as e:
            h = type(e).__name__; time.sleep(bekle); bekle *= 3
    return None, h


f = open("rg_mukerrer.csv", "w", newline="", encoding="utf-8"); w = csv.writer(f); w.writerow(["tarih", "mukerrer", "sira", "baslik", "bag"])
g = open("rg_mukerrer_durum.csv", "w", newline="", encoding="utf-8"); wd = csv.writer(g); wd.writerow(["tarih", "http", "mukerrer_sayisi", "yayin_yok", "hata"])
for t in tarihler:
    y, m, d = t.split("-")
    r, hata = getir(f"https://www.resmigazete.gov.tr/eskiler/{y}/{m}/{y}{m}{d}.htm")
    if r is None or r.status_code != 200:
        wd.writerow([t, r.status_code if r is not None else None, None, None, hata]); continue
    metin = r.content.decode("windows-1254", errors="replace")
    yok = "yayımlanmamaktadır" in metin
    mk = sorted(set(re.findall(rf"({y}{m}{d}M\d+)\.htm", metin)))
    for kod in mk:
        rr, _ = getir(f"https://www.resmigazete.gov.tr/eskiler/{y}/{m}/{kod}.htm")
        if rr is None or rr.status_code != 200:
            w.writerow([t, kod, -1, "ALINAMADI", ""]); continue
        mm = rr.content.decode("windows-1254", errors="replace")
        n = 0
        for i, (bag, ic) in enumerate(re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', mm, re.S)):
            b = re.sub(r"\s+", " ", html.unescape(re.sub("<.*?>", "", ic))).strip()
            if len(b) > 20 and re.search(rf"{kod}-\d+\.(htm|pdf)", bag):
                w.writerow([t, kod, i, b, bag]); n += 1
        if n == 0:                                   # tek belgeli mükerrer: sayfanın kendisi metin olabilir
            w.writerow([t, kod, 0, "TEK_BELGE_YA_DA_AYRISTIRILAMADI", f"{kod}.htm"])
        time.sleep(1)
    wd.writerow([t, 200, len(mk), yok, ""]); f.flush(); g.flush()
    time.sleep(1)

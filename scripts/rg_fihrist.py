"""Resmî Gazete günlük fihrist başlıkları → rg_fihrist.csv (tarih, sira, baslik, bag) ve rg_durum.csv (tarih, http, kayit, hata).
Kullanım: python rg_fihrist.py <tarih_listesi.txt> <parca_no> <parca_sayisi>
Her tarih için durum ayrı tutulur (başarılı / 404 / hata); 429-503'te geri çekilme uygulanır. Tek istemci, sıralı istek."""
import csv, html, re, sys, time
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
tarihler = [x.strip() for x in open(sys.argv[1]) if x.strip()]
parca, toplam = int(sys.argv[2]), int(sys.argv[3])
tarihler = tarihler[parca::toplam]
f = open("rg_fihrist.csv", "w", newline="", encoding="utf-8"); w = csv.writer(f); w.writerow(["tarih", "sira", "baslik", "bag"])
g = open("rg_durum.csv", "w", newline="", encoding="utf-8"); wd = csv.writer(g); wd.writerow(["tarih", "http", "kayit", "hata"])
for t in tarihler:
    y, m, d = t.split("-")
    url = f"https://www.resmigazete.gov.tr/eskiler/{y}/{m}/{y}{m}{d}.htm"
    bekle, kod, n, hata = 5, None, 0, ""
    for deneme in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=40)
            kod = r.status_code
            if kod in (429, 503):
                time.sleep(bekle); bekle *= 3; continue
            if kod == 200:
                metin = r.content.decode("windows-1254", errors="replace")
                for i, (bag, ic) in enumerate(re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', metin, re.S)):
                    b = re.sub(r"\s+", " ", html.unescape(re.sub("<.*?>", "", ic))).strip()
                    if len(b) > 20 and re.search(r"\d{8}-\d+\.(htm|pdf)", bag):
                        w.writerow([t, i, b, bag]); n += 1
            hata = ""
            break
        except requests.RequestException as e:
            hata = type(e).__name__
            time.sleep(bekle); bekle *= 3
    wd.writerow([t, kod, n, hata]); f.flush(); g.flush()
    time.sleep(1)
f.close(); g.close()

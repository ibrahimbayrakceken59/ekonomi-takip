"""Resmî Gazete günlük fihrist başlıklarını (2023-01-01 → bugün) CSV'ye çıkarır: tarih, sira, baslik, bag.
Amaç: önceden ilan edilen maliyet değişikliklerinin (vergi, İGV, damping, harç...) geçmiş olay sayımı."""
import csv, html, re, sys, time
from datetime import date, timedelta
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
bas = date.fromisoformat(sys.argv[1] if len(sys.argv) > 1 else "2023-01-01")
bit = min(date.fromisoformat(sys.argv[2]), date.today()) if len(sys.argv) > 2 else date.today()
out = open("rg_fihrist.csv", "w", newline="", encoding="utf-8")
w = csv.writer(out); w.writerow(["tarih", "sira", "baslik", "bag"])
d, hata = bas, 0
while d <= bit:
    url = f"https://www.resmigazete.gov.tr/eskiler/{d:%Y/%m/%Y%m%d}.htm"
    try:
        r = requests.get(url, headers=UA, timeout=15)
        if r.status_code == 200:
            t = r.content.decode("windows-1254", errors="replace")
            for i, (bag, metin) in enumerate(re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', t, re.S)):
                b = re.sub(r"\s+", " ", html.unescape(re.sub("<.*?>", "", metin))).strip()
                if len(b) > 20 and re.search(r"\d{8}-\d+\.(htm|pdf)", bag):
                    w.writerow([d.isoformat(), i, b, bag])
        elif r.status_code != 404:
            hata += 1
    except requests.RequestException:
        hata += 1
    d += timedelta(days=1)
    if d.day == 1:
        out.flush(); print(d, "hata:", hata, flush=True)
    time.sleep(0.3)
out.close()
print("bitti, hata:", hata)

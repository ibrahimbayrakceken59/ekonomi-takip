"""Akakçe kategori sayfalarını ve robots.txt'yi indirir (yapı incelemesi için)."""
import requests, time, pathlib
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "tr-TR,tr;q=0.9"}
HEDEF = {
 "robots": "https://www.akakce.com/robots.txt",
 "ekran": "https://www.akakce.com/ekran-karti.html",
 "ram": "https://www.akakce.com/ram.html",
 "ssd": "https://www.akakce.com/ssd.html",
 "urun_ara": "https://www.akakce.com/arama/?q=rtx+5060",
}
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True)
for ad, url in HEDEF.items():
    try:
        r = requests.get(url, headers=UA, timeout=25)
        (p / f"{ad}.html").write_text(r.text, encoding="utf-8")
        print(ad, r.status_code, len(r.text), r.url)
    except Exception as e:
        print(ad, "HATA", e)
    time.sleep(3)

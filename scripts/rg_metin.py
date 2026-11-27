"""Resmî Gazete aday kararlarının tam metni (G1). Girdi: scripts/rg_adaylar.csv (tarih, baslik, bag, url).
Çıktı: metin/<no>.txt ve rg_metin_durum.csv (no, tarih, url, http, tur, karakter, hata). Mükerrer sondası: ham/<tarih>.htm.
Kullanım: python rg_metin.py <parca_no> <parca_sayisi>"""
import csv, os, subprocess, sys, time
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
parca, toplam = int(sys.argv[1]), int(sys.argv[2])
os.makedirs("metin", exist_ok=True); os.makedirs("ham", exist_ok=True)
satirlar = list(csv.DictReader(open("scripts/rg_adaylar.csv", encoding="utf-8")))


def getir(url):
    bekle = 5
    for _ in range(4):
        try:
            r = requests.get(url, headers=UA, timeout=40)
            if r.status_code in (429, 503):
                time.sleep(bekle); bekle *= 3; continue
            return r, ""
        except requests.RequestException as e:
            hata = type(e).__name__; time.sleep(bekle); bekle *= 3
    return None, hata


d = open(f"rg_metin_durum_{parca}.csv", "w", newline="", encoding="utf-8"); w = csv.writer(d)
w.writerow(["no", "tarih", "url", "http", "tur", "karakter", "hata"])
for no, s in enumerate(satirlar):
    if no % toplam != parca:
        continue
    r, hata = getir(s["url"])
    kod, tur, n = (r.status_code if r is not None else None), "", 0
    if r is not None and r.status_code == 200:
        if s["url"].lower().endswith(".pdf") or r.content[:4] == b"%PDF":
            tur = "pdf"
            open("t.pdf", "wb").write(r.content)
            try:
                metin = subprocess.run(["pdftotext", "-layout", "t.pdf", "-"], capture_output=True, timeout=60).stdout.decode("utf-8", "replace")
            except Exception as e:
                metin, hata = "", type(e).__name__
        else:
            tur = "htm"
            metin = r.content.decode("windows-1254", errors="replace")
        open(f"metin/{no}.txt", "w", encoding="utf-8").write(metin); n = len(metin)
    w.writerow([no, s["tarih"], s["url"], kod, tur, n, hata]); d.flush()
    time.sleep(1)
d.close()
# mükerrer sondası (yalnızca 0. parça): bazı günlerin ham fihrist sayfası
if parca == 0:
    for t in ["2023-12-30", "2023-12-31", "2024-12-31", "2025-12-31", "2026-01-01", "2023-07-07", "2024-07-24", "2025-07-24"]:
        y, m, g = t.split("-")
        r, _ = getir(f"https://www.resmigazete.gov.tr/eskiler/{y}/{m}/{y}{m}{g}.htm")
        if r is not None:
            open(f"ham/{t}.htm", "wb").write(r.content)

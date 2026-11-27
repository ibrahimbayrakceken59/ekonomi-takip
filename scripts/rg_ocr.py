"""Taranmış (metni çıkmayan) Resmî Gazete PDF'leri için OCR. Girdi: scripts/rg_adaylar.csv + scripts/rg_ocr_no.txt.
Çıktı: ocr/<no>.txt. Kullanım: python rg_ocr.py <parca_no> <parca_sayisi>"""
import csv, os, subprocess, sys, time, glob
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
A = list(csv.DictReader(open("scripts/rg_adaylar.csv", encoding="utf-8")))
nolar = [int(x) for x in open("scripts/rg_ocr_no.txt") if x.strip()][int(sys.argv[1])::int(sys.argv[2])]
os.makedirs("ocr", exist_ok=True)
def tek(no):
    is_ = f"w{no}"
    try:
        r = requests.get(A[no]["url"], headers=UA, timeout=60)
        open(f"{is_}.pdf", "wb").write(r.content)
        subprocess.run(["pdftoppm", "-r", "200", "-l", "12", "-png", f"{is_}.pdf", is_], timeout=300)
        parca = []
        for f in sorted(glob.glob(f"{is_}-*.png")):
            parca.append(subprocess.run(["tesseract", f, "-", "-l", "tur"], capture_output=True, timeout=300).stdout.decode("utf-8", "replace"))
        open(f"ocr/{no}.txt", "w", encoding="utf-8").write("\n".join(parca))
    except Exception as e:
        open(f"ocr/{no}.hata", "w").write(type(e).__name__)


from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=4) as ex:      # OCR işlemci yoğun: 4 çekirdek, tek iş
    list(ex.map(tek, nolar))

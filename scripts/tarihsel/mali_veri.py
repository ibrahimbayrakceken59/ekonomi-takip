"""X5/X6 veri: İş Yatırım mali tablolarının gelir tablosu ve nakit akış kalemleri (itemCode 3*, 4*), birikimli, 2014–2026. Kaldığı yerden devam.
Çıktı: sonuc/mali/kalem.csv (kod, yil, ay, itemCode, ad, deger), sonuc/mali/ilerleme.txt"""
import os, time, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
os.makedirs("sonuc/mali", exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
B = "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/"
SURE = int(os.environ.get("SUE_SURE_DK", "270")) * 60; t0 = time.time()
kodlar = open("sonuc/sue/kodlar.txt").read().split()
bitti = set(open("sonuc/mali/ilerleme.txt").read().split()) if os.path.exists("sonuc/mali/ilerleme.txt") else set()
def cek(kod):
    out = []
    for y in range(2026, 2013, -1):
        r = requests.get(B + "MaliTablo", params={"companyCode": kod, "exchange": "TRY", "financialGroup": "XI_29", "year1": y, "period1": 12, "year2": y, "period2": 9,
                                                  "year3": y, "period3": 6, "year4": y, "period4": 3}, headers=UA, timeout=60)
        v = r.json().get("value", []) if r.ok else []
        sec = [x for x in v if str(x.get("itemCode", ""))[:1] in ("3", "4")]
        if not sec:
            if y < 2025: break
            continue
        for x in sec:
            for i, ay in enumerate((12, 9, 6, 3), 1):
                val = x.get(f"value{i}")
                if val not in (None, ""): out.append({"kod": kod, "yil": y, "ay": ay, "itemCode": x["itemCode"], "ad": x.get("itemDescTr", ""), "deger": float(val)})
        time.sleep(0.5)
    return out
def is_(kod):
    try: return kod, cek(kod), None
    except Exception as e: return kod, [], str(e)[:80]
kalan = [k for k in kodlar if k not in bitti]; print(f"toplam {len(kodlar)}, kalan {len(kalan)}")
L, ok = [], []
def yaz():
    global L, ok
    if L: pd.DataFrame(L).to_csv("sonuc/mali/kalem.csv", mode="a", header=not os.path.exists("sonuc/mali/kalem.csv"), index=False)
    if ok:
        with open("sonuc/mali/ilerleme.txt", "a") as fh: fh.write("\n".join(ok) + "\n")
    L, ok = [], []
with ThreadPoolExecutor(2) as ex:
    for kod, k, hata in ex.map(is_, kalan):
        L += k
        if hata is None: ok.append(kod)
        if len(ok) >= 25: yaz()
        if time.time() - t0 > SURE: print("süre doldu"); break
yaz()

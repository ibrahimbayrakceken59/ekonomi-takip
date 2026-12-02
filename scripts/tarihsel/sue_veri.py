"""F18 veri: İş Yatırım mali tablolar (3Z Ana Ortaklık Payları, birikimli) + aylık fiyat. Kaldığı yerden devam eder.
Çıktı: sonuc/sue/kar.csv (kod, yil, ay, birikimli), sonuc/sue/fiyat.csv (kod, ay, kapanis), sonuc/sue/ilerleme.txt"""
import os, re, time, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
os.makedirs("sonuc/sue", exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
B = "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/"
SURE = int(os.environ.get("SUE_SURE_DK", "270")) * 60; t0 = time.time()
kodf = "sonuc/sue/kodlar.txt"
if not os.path.exists(kodf):
    h = requests.get("https://www.isyatirim.com.tr/tr-tr/analiz/hisse/Sayfalar/Temel-Degerler-Ve-Oranlar.aspx", headers=UA, timeout=60).text
    open(kodf, "w").write("\n".join(sorted(set(re.findall(r'hisse=([A-Z0-9]{3,6})', h)))))
kodlar = open(kodf).read().split()
bitti = set(open("sonuc/sue/ilerleme.txt").read().split()) if os.path.exists("sonuc/sue/ilerleme.txt") else set()
def kar(kod):
    out = []
    for y in range(2026, 2013, -1):
        r = requests.get(B + "MaliTablo", params={"companyCode": kod, "exchange": "TRY", "financialGroup": "XI_29", "year1": y, "period1": 12, "year2": y, "period2": 9,
                                                  "year3": y, "period3": 6, "year4": y, "period4": 3}, headers=UA, timeout=60)
        v = r.json().get("value", []) if r.ok else []
        z = next((x for x in v if x.get("itemCode") == "3Z"), None)
        if z is None:
            if y < 2025: break
            continue
        for i, ay in enumerate((12, 9, 6, 3), 1):
            val = z.get(f"value{i}")
            if val not in (None, ""): out.append({"kod": kod, "yil": y, "ay": ay, "birikimli": float(val)})
        time.sleep(0.5)
    return out
def fiyat(kod):
    r = requests.get(B + "HisseTekil", params={"hisse": kod, "startdate": "01-01-2014", "enddate": "30-11-2026"}, headers=UA, timeout=120)
    v = r.json().get("value", [])
    s = pd.Series({pd.to_datetime(x["HGDG_TARIH"], dayfirst=True): x["HGDG_KAPANIS"] for x in v}).sort_index()
    m = s.resample("ME").last().dropna()
    return [{"kod": kod, "ay": str(d.date()), "kapanis": float(c)} for d, c in m.items()]
def is_(kod):
    try:
        k = kar(kod); f = fiyat(kod) if k else []
        return kod, k, f, None
    except Exception as e:
        return kod, [], [], str(e)[:80]
kalan = [k for k in kodlar if k not in bitti]
print(f"toplam {len(kodlar)}, kalan {len(kalan)}")
K, F, ok = [], [], []
with ThreadPoolExecutor(2) as ex:
    for kod, k, f, hata in ex.map(is_, kalan):
        K += k; F += f
        if hata is None: ok.append(kod)
        if ok and (len(ok) % 25 == 0 or time.time() - t0 > SURE):
            for ad, L in (("kar", K), ("fiyat", F)):
                if not L: continue
                yol = f"sonuc/sue/{ad}.csv"; pd.DataFrame(L).to_csv(yol, mode="a", header=not os.path.exists(yol), index=False)
            K, F = [], []
            with open("sonuc/sue/ilerleme.txt", "a") as fh: fh.write("\n".join(ok) + "\n")
            ok = []
        if time.time() - t0 > SURE:
            print("süre doldu, kaldığı yerden devam edilecek"); break
for ad, L in (("kar", K), ("fiyat", F)):
    if L:
        yol = f"sonuc/sue/{ad}.csv"; pd.DataFrame(L).to_csv(yol, mode="a", header=not os.path.exists(yol), index=False)
if ok:
    with open("sonuc/sue/ilerleme.txt", "a") as fh: fh.write("\n".join(ok) + "\n")
print("bitti:", len(set(open("sonuc/sue/ilerleme.txt").read().split())), "/", len(kodlar))

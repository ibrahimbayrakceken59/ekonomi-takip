"""Perakende fiyat kaynaklarına GitHub'dan erişilebiliyor mu? Sonuçları sonda/sonuc.txt'ye yazar."""
import requests, re, time, pathlib
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "tr-TR,tr;q=0.9"}
HEDEF = {
 "akakce_arama": "https://www.akakce.com/arama/?q=ddr5+32gb",
 "akakce_kategori": "https://www.akakce.com/ekran-karti.html",
 "cimri_arama": "https://www.cimri.com/arama?q=ddr5%2032gb",
 "epey": "https://www.epey.com/ekran-karti/",
 "hepsiburada": "https://www.hepsiburada.com/ara?q=ddr5+32gb",
 "trendyol": "https://www.trendyol.com/sr?q=ddr5%2032gb",
 "n11": "https://www.n11.com/arama?q=ddr5+32gb",
 "itopya": "https://www.itopya.com/bellek-ram_k10",
 "incehesap": "https://www.incehesap.com/ram-fiyatlari/",
 "vatan": "https://www.vatanbilgisayar.com/ddr5-ram/",
 "pcpartpicker_trend": "https://pcpartpicker.com/trends/price/memory/",
 "pcpartpicker_ara": "https://pcpartpicker.com/products/memory/",
 "camel": "https://camelcamelcamel.com/",
}
out = []
for ad, url in HEDEF.items():
    try:
        r = requests.get(url, headers=UA, timeout=25)
        t = r.text
        fiyat = len(re.findall(r"\d{1,3}(?:\.\d{3})+,\d{2}\s*(?:TL|₺)|₺\s?\d|\$\d+\.\d{2}", t))
        engel = any(k in t.lower() for k in ["captcha", "cloudflare", "access denied", "just a moment", "robot"])
        out.append(f"{ad}\t{r.status_code}\t{len(t)}B\tfiyat_kalibi={fiyat}\tengel={engel}\t{url}")
    except Exception as e:
        out.append(f"{ad}\tHATA\t{type(e).__name__}: {e}"[:200])
    time.sleep(2)
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True)
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

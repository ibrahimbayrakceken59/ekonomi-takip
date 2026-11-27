"""Akakçe ürün sayfası alanları: satıcı sayısı, stok, model kodu, fiyat aralığı, üretim durumu."""
import requests, time, pathlib, re, json
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "tr-TR,tr;q=0.9"}
URL = ["https://www.akakce.com/ram/en-ucuz-patriot-viper-venom-16-gb-6000-mhz-cl30-pvv516g60c30-ddr5-fiyati,774247849.html",
       "https://www.akakce.com/ssd/en-ucuz-kingston-nv3-snv3s-1000g-pci-express-4-0-1-tb-m-2-fiyati,733964099.html"]
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True)
out = []
for i, u in enumerate(URL):
    r = requests.get(u, headers=UA, timeout=30)
    t = r.text
    (p / f"urun{i}.html").write_text(t, encoding="utf-8")
    out.append(f"== {r.status_code} {len(t)}B {u}")
    for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try:
            d = json.loads(b)
        except ValueError:
            continue
        for g in d.get("@graph", [d]) if isinstance(d, dict) else []:
            if g.get("@type") == "Product":
                of = g.get("offers", {})
                out.append("Product anahtarlar: " + ", ".join(sorted(g.keys())))
                out.append("offers: " + json.dumps({k: of.get(k) for k in ("@type", "lowPrice", "highPrice", "offerCount", "price", "availability")}, ensure_ascii=False))
                out.append("mpn/sku/gtin: " + json.dumps({k: g.get(k) for k in ("mpn", "sku", "gtin13", "gtin", "model")}, ensure_ascii=False))
    for kalip in ["satıcı", "Satıcı", "mağaza", "üretimi", "Üretimi", "stokta", "Stokta", "tükendi", "Fiyat Geçmişi", "fiyat geçmişi"]:
        n = len(re.findall(kalip, t))
        if n:
            m = re.search(r".{0,80}" + kalip + r".{0,80}", t)
            out.append(f"'{kalip}': {n} kez | örnek: {re.sub(r'<.*?>', ' ', m.group(0))[:150] if m else ''}")
    time.sleep(3)
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

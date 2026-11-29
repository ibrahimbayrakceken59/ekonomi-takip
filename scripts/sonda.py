"""Geçmiş fiyat kaynakları sondası (29 Kasım 2026, R3 ön adımı).
Soru: Türkiye raf fiyatlarının geçmişi herhangi bir kaynaktan alınabilir mi; alınamıyorsa yurt dışı karşılığı var mı?
Yalnızca okuma; üretim sistemine dokunmaz."""
import requests, time, pathlib, re, json
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8,de;q=0.7"}
AKAKCE = "https://www.akakce.com/ram/en-ucuz-patriot-viper-venom-16-gb-6000-mhz-cl30-pvv516g60c30-ddr5-fiyati,774247849.html"
KALIP = ["Fiyat Geçmişi", "fiyat geçmişi", "fiyatGecmisi", "priceHistory", "PriceHistory", "chart", "grafik",
         "Preisverlauf", "price history", "Price History"]
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True)
out = []

def al(u, ad, params=None):
    try:
        r = requests.get(u, headers=UA, timeout=30, params=params)
        r.encoding = "utf-8"
        t = r.text
        (p / f"{ad}.html").write_text(t[:400000], encoding="utf-8")
        out.append(f"== {ad}: {r.status_code} {len(t)}B {r.url}")
        return r.status_code, t
    except Exception as e:
        out.append(f"== {ad}: HATA {e!r}")
        return None, ""

def kaliplar(t):
    for k in KALIP:
        n = t.count(k)
        if n:
            i = t.find(k)
            out.append(f"  '{k}': {n} | {re.sub(r'<.*?>|\\s+', ' ', t[max(0, i-120):i+160])[:260]}")
    for m in sorted(set(re.findall(r'["\'](/[^"\']*(?:gecmis|history|chart|grafik|fiyat)[^"\']*)["\']', t, re.I)))[:15]:
        out.append(f"  yol: {m}")

# 1) Akakçe ürün sayfası (utf-8 ile; önceki sonda kodlama hatası yüzünden bu kalıbı kaçırmıştı)
s, t = al(AKAKCE, "akakce_urun"); kaliplar(t); time.sleep(3)

# 2) Wayback Machine: Akakçe kategori sayfalarının geçmiş anlık görüntü sayısı ve tarih aralığı
for ad, u in [("wb_ram", "akakce.com/ram/"), ("wb_ekran", "akakce.com/ekran-karti/"), ("wb_ssd", "akakce.com/ssd/")]:
    s, t = al("https://web.archive.org/cdx/search/cdx", ad,
              {"url": u, "output": "json", "fl": "timestamp,statuscode", "filter": "statuscode:200", "collapse": "timestamp:8", "limit": "5000"})
    try:
        rows = json.loads(t)[1:]
        yillar = {}
        for ts, _ in rows:
            yillar[ts[:4]] = yillar.get(ts[:4], 0) + 1
        out.append(f"  günlük benzersiz görüntü: {len(rows)} | yıllara göre: {dict(sorted(yillar.items()))}")
    except ValueError:
        out.append("  json çözülemedi")
    time.sleep(3)

# 3) Cimri (Türkiye) ürün araması: fiyat geçmişi grafiği var mı
s, t = al("https://www.cimri.com/arama", "cimri_arama", {"q": "kingston nv3 1tb"}); kaliplar(t); time.sleep(3)

# 4) Avrupa: geizhals.de (Preisverlauf) ve ABD: pcpartpicker (price history)
s, t = al("https://geizhals.de/", "geizhals_ara", {"fs": "Kingston NV3 1TB"}); kaliplar(t); time.sleep(3)
s, t = al("https://pcpartpicker.com/search/", "pcpp_ara", {"q": "Kingston NV3 1TB"}); kaliplar(t)

(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

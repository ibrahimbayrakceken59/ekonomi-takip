"""ABD D4 (gerçekleşmiş işlem) kaynakları erişim sondası (30 Kasım 2026, R1 ön adımı).
Soru: eBay satılmış ilanlar, BrickLink satış rehberi, Reverb, Discogs, Census verisine
GitHub Actions sunucusundan anahtarsız/ücretsiz erişilebiliyor mu?
Yalnızca okuma; üretim sistemine ve kilitli modüllere dokunmaz."""
import requests, time, pathlib, re, json
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True)
out = []

def al(u, ad, params=None, headers=None):
    h = dict(UA); h.update(headers or {})
    try:
        r = requests.get(u, headers=h, timeout=30, params=params)
        r.encoding = r.encoding or "utf-8"
        t = r.text
        (p / f"{ad}.txt").write_text(t[:300000], encoding="utf-8")
        out.append(f"== {ad}: {r.status_code} {len(t)}B {r.url[:150]}")
        return r.status_code, t
    except Exception as e:
        out.append(f"== {ad}: HATA {e!r}")
        return None, ""

def say(t, kaliplar):
    for k in kaliplar:
        n = len(re.findall(k, t))
        out.append(f"  '{k}': {n}")

# 1) eBay satılmış + tamamlanmış ilanlar (açık HTML)
s, t = al("https://www.ebay.com/sch/i.html", "ebay_sold",
          {"_nkw": "lego 75192", "LH_Sold": "1", "LH_Complete": "1", "_ipg": "60"})
say(t, [r"Sold\s+\w{3}\s+\d", r"s-item__price", r"s-card", r"captcha|Pardon Our Interruption|challenge"])
m = re.findall(r"Sold\s+(\w{3}\s+\d{1,2},\s+\d{4})", t)[:5]; out.append(f"  ornek tarih: {m}")
time.sleep(4)

# 2) BrickLink satış rehberi (açık HTML, son 6 ay satış)
s, t = al("https://www.bricklink.com/catalogPG.asp", "bricklink_pg", {"S": "75192-1"})
say(t, [r"Last 6 Months Sales", r"Times Sold", r"Avg Price", r"Current Items for Sale"])
time.sleep(4)

# 3) Reverb açık API: ilanlar ve fiyat rehberi
hv = {"Accept-Version": "3.0", "Accept": "application/hal+json"}
s, t = al("https://api.reverb.com/api/listings", "reverb_listings", {"query": "fender stratocaster", "per_page": "5"}, hv)
try: out.append(f"  toplam ilan: {json.loads(t).get('total')}")
except Exception: pass
s, t = al("https://api.reverb.com/api/priceguide", "reverb_priceguide", {"query": "fender stratocaster"}, hv)
try:
    j = json.loads(t); out.append(f"  anahtarlar: {list(j)[:8]}")
except Exception: pass
time.sleep(3)

# 4) Discogs API: pazar istatistiği (anahtarsız) ve satış geçmişi sayfası
s, t = al("https://api.discogs.com/marketplace/stats/249504", "discogs_stats", headers={"User-Agent": "EkonomiTakipSonda/1.0"})
out.append(f"  govde: {t[:200]}")
s, t = al("https://www.discogs.com/sell/history/249504", "discogs_history")
say(t, [r"Last Sold", r"Median", r"[Ll]og [Ii]n"])
time.sleep(3)

# 5) Census aylık perakende (MARTS) — FRED üzerinden zaten var mı: anahtarsız CSV
s, t = al("https://fred.stlouisfed.org/graph/fredgraph.csv", "census_rsxfs", {"id": "RSXFS"})
out.append(f"  son satirlar: {t.strip().splitlines()[-2:] if t else ''}")

(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

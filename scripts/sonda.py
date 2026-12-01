"""Sonda: küresel fiyat geçmişi kaynakları (salt okuma)."""
import requests, pathlib, time, json
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36"}
def t(ad, u, params=None, n=400):
    try:
        r = requests.get(u, params=params, headers=UA, timeout=60); out.append(f"== {ad}: {r.status_code} {len(r.text)}B | {r.text[:n].replace(chr(10),' ')}"); return r
    except Exception as e: out.append(f"== {ad}: HATA {type(e).__name__}")
    finally: time.sleep(1.5)
r = t("bpp_dataverse", "https://dataverse.harvard.edu/api/search", {"q": "Billion Prices Project Cavallo", "type": "dataset", "per_page": "10"}, 50)
try:
    for it in r.json()["data"]["items"]: out.append(f"   - {it.get('name')[:90]} | {it.get('global_id')} | {it.get('published_at','')[:10]}")
except Exception as e: out.append(f"   ayrıştırılamadı {e}")
t("cheapshark_oyun", "https://www.cheapshark.com/api/1.0/games", {"id": "612"})
t("openprices", "https://prices.openfoodfacts.org/api/v1/prices", {"size": "2", "order_by": "-date"})
t("openprices_tr", "https://prices.openfoodfacts.org/api/v1/prices", {"size": "1", "location_osm_address_country": "Türkiye"}, 200)
t("camel", "https://camelcamelcamel.com/product/B0BSHF7WHW", None, 200)
t("keepa_grafik", "https://graph.keepa.com/pricehistory.png", {"asin": "B0BSHF7WHW", "domain": "com"}, 80)
t("steamdb", "https://steamdb.info/app/730/", None, 120)
t("brickeconomy", "https://www.brickeconomy.com/set/75192-1/lego-star-wars-millennium-falcon", None, 150)
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

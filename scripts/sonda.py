"""Küresel kaynak sondası (30 Kasım 2026). Salt okuma; üretime dokunmaz.
Soru: dünya genelinde gerçekleşmiş işlem (D4), talep (D1-D3) ve makro verisi anahtarsız alınabiliyor mu?"""
import requests, time, pathlib, json
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
BOT = {"User-Agent": "EkonomiTakipSonda/1.0 (research; github.com/ibrahimbayrakceken59)"}
def t(ad, u, params=None, h=UA, method="get", body=None):
    try:
        r = requests.request(method, u, headers=h, params=params, json=body, timeout=30)
        (p / f"{ad}.txt").write_text(r.text[:150000], encoding="utf-8")
        ozet = r.text[:220].replace("\n", " ")
        out.append(f"== {ad}: {r.status_code} {len(r.text)}B | {ozet}")
    except Exception as e:
        out.append(f"== {ad}: HATA {type(e).__name__}")
    time.sleep(2)
# --- D4: gerçekleşmiş işlem ---
t("mercadolibre", "https://api.mercadolibre.com/sites/MLB/search", {"q": "ssd kingston 1tb", "limit": "3"})
t("steam", "https://steamcommunity.com/market/priceoverview/", {"appid": "730", "currency": "1", "market_hash_name": "AK-47 | Redline (Field-Tested)"})
t("bandcamp", "https://bandcamp.com/api/salesfeed/1/get_initial", h=BOT)
t("polymarket", "https://gamma-api.polymarket.com/markets", {"limit": "3", "order": "volume24hr", "ascending": "false", "closed": "false"})
t("kalshi", "https://api.elections.kalshi.com/trade-api/v2/markets", {"limit": "3", "status": "open"})
t("pricecharting", "https://www.pricecharting.com/game/nintendo-switch/zelda-breath-of-the-wild")
t("bringatrailer", "https://bringatrailer.com/auctions/results/")
t("vinted", "https://www.vinted.de/api/v2/catalog/items", {"search_text": "levis 501", "per_page": "3"})
t("cardmarket", "https://www.cardmarket.com/en/Pokemon/Products/Singles")
t("coingecko", "https://api.coingecko.com/api/v3/simple/price", {"ids": "bitcoin", "vs_currencies": "usd", "include_24hr_vol": "true"}, h=BOT)
# --- Fiyat karşılaştırma (küresel raf) ---
t("idealo", "https://www.idealo.de/preisvergleich/MainSearchProductCategory.html", {"q": "Kingston NV3 1TB"})
t("pricespy_uk", "https://pricespy.co.uk/search", {"search": "Kingston NV3 1TB"})
t("pricerunner", "https://www.pricerunner.com/results", {"q": "Kingston NV3 1TB"})
t("kakaku", "https://kakaku.com/search_results/Kingston%20NV3/")
# --- D1: ilgi ---
t("wikipedia", "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/Inflation/daily/20261101/20261127", h=BOT)
# --- Küresel makro ---
t("worldbank", "https://api.worldbank.org/v2/country/TUR;USA;DEU;CHN/indicator/FP.CPI.TOTL.ZG", {"format": "json", "mrv": "2"}, h=BOT)
t("imf", "https://www.imf.org/external/datamapper/api/v1/PCPIPCH/TUR/USA", h=BOT)
t("ecb", "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A", {"format": "csvdata", "lastNObservations": "2"}, h=BOT)
t("eurostat", "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_manr", {"geo": "EA20", "coicop": "CP00", "lastTimePeriod": "2"}, h=BOT)
t("oecd", "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_CLI,4.1/USA+TUR+CHN.M.LI...AA...H?lastNObservations=2&format=csvfilewithlabels", h=BOT)
t("comtrade", "https://comtradeapi.un.org/public/v1/preview/C/M/HS", {"reporterCode": "792", "period": "202609", "cmdCode": "TOTAL", "flowCode": "X"}, h=BOT)
t("bis", "https://stats.bis.org/api/v1/data/WS_CBPOL/M.TR+US/all", {"lastNObservations": "2", "format": "csv"}, h=BOT)
t("nyfed_gscpi", "https://www.newyorkfed.org/medialibrary/research/interactives/gscpi/downloads/gscpi_data.xlsx", h=BOT)
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

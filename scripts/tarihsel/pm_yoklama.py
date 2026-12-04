"""Polymarket kısa vadeli kripto piyasaları — erişim/biçim yoklaması (5 Aralık 2026). Veri analizi YOK; yalnız uç noktaların
biçimini görmek için birkaç örnek istek. Çıktı: sonuc/pm/yoklama.txt"""
import json, os, time, requests

os.makedirs("sonuc/pm", exist_ok=True)
S = requests.Session(); S.headers["User-Agent"] = "ekonomi-takip-arastirma/1.0"
out = []


def yaz(baslik, x):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)[:3000]
    out.append(f"### {baslik}\n{s}\n"); print(baslik, s[:300], flush=True)


def get(url, **p):
    try:
        r = S.get(url, params=p, timeout=30)
        return r.status_code, (r.json() if "json" in r.headers.get("content-type", "") else r.text[:500])
    except Exception as e:
        return -1, str(e)[:200]


# 15 dk ve 5 dk pencereleri: 2026-03-10 12:00 UTC örnek
T0 = 1773144000  # 2026-03-10T12:00:00Z
for slug in [f"btc-updown-15m-{T0}", f"eth-updown-15m-{T0}", f"sol-updown-15m-{T0}", f"xrp-updown-15m-{T0}",
             f"btc-updown-5m-{T0}", f"eth-updown-5m-{T0}", f"btc-updown-4h-{T0}"]:
    k, j = get("https://gamma-api.polymarket.com/events", slug=slug)
    yaz(f"gamma events slug={slug} [{k}]", j)
    time.sleep(0.3)

# saatlik: listeyi tag ile ara
k, j = get("https://gamma-api.polymarket.com/events", tag_slug="crypto", closed="true", limit=20,
           end_date_min="2026-03-10T00:00:00Z", end_date_max="2026-03-10T23:59:59Z")
yaz(f"gamma events crypto 2026-03-10 [{k}]", [(e.get("slug"), e.get("title")) for e in j] if isinstance(j, list) else j)

# ilk bulunan pazardan trades ve prices-history
k, j = get("https://gamma-api.polymarket.com/events", slug=f"btc-updown-15m-{T0}")
try:
    m = j[0]["markets"][0]
    cid = m["conditionId"]; tok = json.loads(m["clobTokenIds"])
    yaz("pazar alanları", {kk: m.get(kk) for kk in ["conditionId", "outcomes", "outcomePrices", "clobTokenIds", "startDate",
                                                     "endDate", "eventStartTime", "resolutionSource", "description",
                                                     "feesEnabled", "makerBaseFee", "takerBaseFee", "feeSchedule", "umaResolutionStatus"]})
    k2, t = get("https://data-api.polymarket.com/v2/trades", condition=cid, limit=1000)
    yaz(f"v2/trades condition [{k2}]", t)
    k3, t3 = get("https://data-api.polymarket.com/trades", market=cid, limit=500)
    yaz(f"v1 trades market [{k3}]", t3)
    k4, h = get("https://data-api.polymarket.com/v2/prices-history", token_id=tok[0], start=T0 - 600, end=T0 + 1200, bucket_seconds=60)
    yaz(f"v2/prices-history [{k4}]", h)
    k5, h5 = get("https://clob.polymarket.com/prices-history", market=tok[0], startTs=T0 - 600, endTs=T0 + 1200, fidelity=1)
    yaz(f"clob prices-history [{k5}]", h5)
except Exception as e:
    yaz("pazar ayrıştırma hatası", str(e))

# Binance 1 sn arşivi var mı
for u in ["https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1s/BTCUSDT-1s-2026-03-10.zip",
          "https://data.binance.vision/data/spot/daily/klines/BTCTRY/1m/BTCTRY-1m-2026-03-10.zip",
          "https://data.binance.vision/data/spot/monthly/klines/USDTTRY/1m/USDTTRY-1m-2026-03.zip",
          "https://data.binance.vision/data/futures/um/daily/bookTicker/BTCUSDT/BTCUSDT-bookTicker-2026-03-10.zip",
          "https://data.binance.vision/data/spot/daily/aggTrades/BTCTRY/BTCTRY-aggTrades-2026-03-10.zip"]:
    try:
        r = S.head(u, timeout=30); yaz(f"HEAD {u}", f"{r.status_code} {r.headers.get('content-length')}")
    except Exception as e:
        yaz(f"HEAD {u}", str(e)[:100])

open("sonuc/pm/yoklama.txt", "w").write("\n".join(out))

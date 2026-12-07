"""7 Ara: v3 takılma teşhisi — GitHub sunucusundan Binance uç noktalarının yanıt süreleri (yalnız ölçüm, veri yazmaz)."""
import os, time, requests
O = "sonuc/binance_erisim"; os.makedirs(O, exist_ok=True); sat = []
U = {"spot api.binance.com": "https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=5",
     "spot api1": "https://api1.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=5",
     "spot data-api": "https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=5",
     "arşiv data.binance.vision": "https://data.binance.vision/data/futures/um/daily/premiumIndexKlines/BTCUSDT/1h/BTCUSDT-1h-2026-12-05.zip",
     "fapi": "https://fapi.binance.com/fapi/v1/fundingRate?symbol=BTCUSDT&limit=2",
     "okx": "https://www.okx.com/api/v5/market/candles?instId=BTC-USDT&bar=1H&limit=5"}
for tur in range(3):
    for ad, u in U.items():
        t = time.time()
        try: r = requests.get(u, timeout=(5, 25)); s = f"{r.status_code} {len(r.content)}B"
        except Exception as e: s = type(e).__name__
        sat.append(f"tur{tur} {ad:28s} {time.time()-t:6.2f}s {s}")
    time.sleep(2)
open(f"{O}/sonuc.txt", "w").write("\n".join(sat)); print("\n".join(sat))

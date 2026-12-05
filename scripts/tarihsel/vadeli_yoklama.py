"""Vadeli fiyat/emir defteri kaynaklarının Actions'tan erişim yoklaması (herkese açık uç noktalar, anahtar yok). Çıktı: sonuc/vadeli/yoklama.txt"""
import os, requests
O = "sonuc/vadeli"; os.makedirs(O, exist_ok=True); out = []
U = [("binance_fapi_derinlik", "https://fapi.binance.com/fapi/v1/depth?symbol=BTCUSDT&limit=20"),
     ("binance_fapi_mark", "https://fapi.binance.com/fapi/v1/premiumIndex?symbol=BTCUSDT"),
     ("binance_www_fapi", "https://www.binance.com/fapi/v1/depth?symbol=BTCUSDT&limit=20"),
     ("binance_testnet_derinlik", "https://testnet.binancefuture.com/fapi/v1/depth?symbol=BTCUSDT&limit=20"),
     ("binance_testnet_ping", "https://testnet.binancefuture.com/fapi/v1/ping"),
     ("binance_spot_dataapi_derinlik", "https://data-api.binance.vision/api/v3/depth?symbol=BTCUSDT&limit=20"),
     ("bybit_derinlik", "https://api.bybit.com/v5/market/orderbook?category=linear&symbol=BTCUSDT&limit=50"),
     ("okx_derinlik", "https://www.okx.com/api/v5/market/books?instId=BTC-USDT-SWAP&sz=50"),
     ("okx_mum", "https://www.okx.com/api/v5/market/candles?instId=BTC-USDT-SWAP&bar=4H&limit=5"),
     ("bitget_derinlik", "https://api.bitget.com/api/v2/mix/market/merge-depth?symbol=BTCUSDT&productType=usdt-futures&limit=50"),
     ("gate_derinlik", "https://api.gateio.ws/api/v4/futures/usdt/order_book?contract=BTC_USDT&limit=20"),
     ("mexc_derinlik", "https://contract.mexc.com/api/v1/contract/depth/BTC_USDT"),
     ("kraken_fut", "https://futures.kraken.com/derivatives/api/v3/orderbook?symbol=PF_XBTUSD"),
     ("deribit_perp", "https://www.deribit.com/api/v2/public/get_order_book?instrument_name=BTC-PERPETUAL&depth=20")]
for ad, u in U:
    try:
        if "hyperliquid" in u: r = requests.post(u, json={"type": "l2Book", "coin": "BTC"}, timeout=20)
        else: r = requests.get(u, timeout=20)
        out.append(f"### {ad} [{r.status_code}]\n{r.text[:250]}\n")
    except Exception as e: out.append(f"### {ad} [HATA] {str(e)[:150]}\n")
try:
    r = requests.post("https://api.hyperliquid.xyz/info", json={"type": "l2Book", "coin": "BTC"}, timeout=20); out.append(f"### hyperliquid [{r.status_code}]\n{r.text[:250]}\n")
except Exception as e: out.append(f"### hyperliquid [HATA] {e}")
open(f"{O}/yoklama.txt", "w").write("\n".join(out)); print("\n".join(l for l in out))

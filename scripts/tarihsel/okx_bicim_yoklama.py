"""E-HIZ-3 öncesi yalnız BİÇİM yoklaması: OKX uç noktalarının alan adları, sayfa sınırları, zaman damgası düzeni.
Olay saymaz, prim/getiri hesaplamaz (ön kayıttan önce sonuç görülmesin). Çıktı: sonuc/okx_bicim/yoklama.txt"""
import os, time, requests
O = "sonuc/okx_bicim"; os.makedirs(O, exist_ok=True); out = []
B = "https://www.okx.com"
now = int(time.time() * 1000)
U = [("swap_listesi", "/api/v5/public/instruments?instType=SWAP"),
     ("spot_listesi", "/api/v5/public/instruments?instType=SPOT"),
     ("swap_mum_300", "/api/v5/market/candles?instId=BTC-USDT-SWAP&bar=1m&limit=300"),
     ("swap_mum_after", f"/api/v5/market/candles?instId=BTC-USDT-SWAP&bar=1m&limit=300&after={now-6*3600*1000}"),
     ("swap_tarihmum", f"/api/v5/market/history-candles?instId=BTC-USDT-SWAP&bar=1m&limit=300&after={now-10*3600*1000}"),
     ("endeks_mum_300", "/api/v5/market/index-candles?instId=BTC-USDT&bar=1m&limit=300"),
     ("endeks_mum_after", f"/api/v5/market/index-candles?instId=BTC-USDT&bar=1m&limit=300&after={now-10*3600*1000}"),
     ("endeks_tarihmum", f"/api/v5/market/history-index-candles?instId=BTC-USDT&bar=1m&limit=300&after={now-10*3600*1000}"),
     ("prim_gecmis", "/api/v5/public/premium-history?instId=BTC-USDT-SWAP&limit=100"),
     ("islem_tip2", f"/api/v5/market/history-trades?instId=BTC-USDT-SWAP&type=2&after={now-6*3600*1000}&limit=100"),
     ("spot_islem_tip2", f"/api/v5/market/history-trades?instId=BTC-USDT&type=2&after={now-6*3600*1000}&limit=100"),
     ("fonlama_gecmis", "/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&limit=5"),
     ("spot_defter", "/api/v5/market/books?instId=BTC-USDT&sz=50")]
for ad, u in U:
    try:
        r = requests.get(B + u, timeout=25); j = r.json(); d = j.get("data", [])
        bas = d[:2] if isinstance(d, list) else d
        son = d[-1:] if isinstance(d, list) else ""
        ek = ""
        if ad.endswith("listesi"):
            usdt = [x for x in d if x.get("settleCcy") == "USDT" or x.get("quoteCcy") == "USDT"]
            ek = f" usdt={len(usdt)} canli={sum(1 for x in usdt if x.get('state')=='live')} örnek_alanlar={sorted(d[0].keys()) if d else ''}"
            bas = [{k: d[0].get(k) for k in ('instId','ctVal','ctValCcy','minSz','lotSz','tickSz','settleCcy','state','uly')}] if d else []; son = ""
        out.append(f"### {ad} [{r.status_code}] code={j.get('code')} n={len(d) if isinstance(d,list) else '-'}{ek}\nilk={str(bas)[:400]}\nson={str(son)[:200]}\n")
    except Exception as e:
        out.append(f"### {ad} [HATA] {str(e)[:200]}\n")
    time.sleep(0.3)
open(f"{O}/yoklama.txt", "w").write("\n".join(out)); print("\n".join(out))

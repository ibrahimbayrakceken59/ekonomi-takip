"""Deribit herkese açık API erişim yoklaması (opsiyon araştırması için; analiz yok). Çıktı: sonuc/deribit/yoklama.txt"""
import os, json, time, requests
O = "sonuc/deribit"; os.makedirs(O, exist_ok=True); S = requests.Session(); out = []
def g(url, **p):
    try:
        r = S.get(url, params=p, timeout=30); return r.status_code, r.text[:600]
    except Exception as e: return -1, str(e)[:200]
now = int(time.time() * 1000)
for ad, u, p in [
    ("dvol", "https://www.deribit.com/api/v2/public/get_volatility_index_data", dict(currency="BTC", start_timestamp=now - 86400000 * 3, end_timestamp=now, resolution="3600")),
    ("dvol_2022", "https://www.deribit.com/api/v2/public/get_volatility_index_data", dict(currency="BTC", start_timestamp=1640995200000, end_timestamp=1641600000000, resolution="3600")),
    ("enstruman", "https://www.deribit.com/api/v2/public/get_instruments", dict(currency="BTC", kind="option", expired="true", count=5)),
    ("gecmis_islem", "https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time", dict(currency="BTC", kind="option", start_timestamp=1735689600000, end_timestamp=1735693200000, count=5)),
    ("delta_kayit", "https://www.deribit.com/api/v2/public/get_book_summary_by_currency", dict(currency="BTC", kind="option")),
]:
    k, t = g(u, **p); out.append(f"### {ad} [{k}]\n{t}\n"); time.sleep(1)
open(f"{O}/yoklama.txt", "w").write("\n".join(out)); print("\n".join(out)[:3000])

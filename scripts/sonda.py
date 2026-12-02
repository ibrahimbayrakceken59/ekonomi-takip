"""Sonda: ETF fiyat kaynakları ve TEFAS yeni uç noktaları."""
import pathlib, time, requests
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
def dene(ad, u, method="GET", **k):
    t = time.time()
    try:
        r = requests.request(method, u, headers={**UA, **k.pop("headers", {})}, timeout=40, **k)
        out.append(f"{ad}: {r.status_code} {len(r.content)}B {time.time()-t:.1f}s {r.text[:250]!r}")
    except Exception as e:
        out.append(f"{ad}: {type(e).__name__} {str(e)[:150]}")
for s in ("eem.us", "eemo.us", "eemv.us", "emgf.us"):
    dene(f"stooq {s}", "https://stooq.com/q/d/l/", params={"s": s, "i": "m"})
dene("yahoo EEMO", "https://query2.finance.yahoo.com/v8/finance/chart/EEMO", params={"range": "max", "interval": "1mo"})
dene("nasdaq EEMO", "https://api.nasdaq.com/api/quote/EEMO/historical", params={"assetclass": "etf", "fromdate": "2012-01-01", "todate": "2026-11-30", "limit": "9999"})
dene("TEFAS ana", "https://www.tefas.gov.tr/")
dene("TEFAS FonAnaliz", "https://www.tefas.gov.tr/FonAnaliz.aspx?FonKod=TTE")
dene("TEFAS api eski", "https://www.tefas.gov.tr/api/DB/BindHistoryInfo", method="POST", data={"fontip": "YAT", "bastarih": "01.11.2026", "bittarih": "05.11.2026", "fonkod": "TTE"})
dene("TEFAS api fundturkey", "https://fundturkey.com.tr/api/DB/BindHistoryInfo", method="POST", data={"fontip": "YAT", "bastarih": "01.11.2026", "bittarih": "05.11.2026", "fonkod": "TTE"})
dene("TEFAS api v2", "https://www.tefas.gov.tr/api/funds/history", params={"fundCode": "TTE", "startDate": "2026-11-01", "endDate": "2026-11-05"})
dene("KAP fon", "https://www.kap.org.tr/tr/YatirimFonlari/YF")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

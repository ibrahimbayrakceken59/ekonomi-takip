"""Sonda: halka arz fiyat kaynakları (tek hisse)."""
import pathlib, time, requests
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
def dene(ad, u, **k):
    t = time.time()
    try:
        r = requests.get(u, headers=UA, timeout=40, **k); out.append(f"{ad}: {r.status_code} {len(r.content)} {time.time()-t:.1f}s {r.text[:300]!r}")
    except Exception as e:
        out.append(f"{ad}: {type(e).__name__} {time.time()-t:.1f}s {str(e)[:150]}")
dene("isyatirim", "https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil", params={"hisse": "ALVES", "startdate": "26-02-2024", "enddate": "30-04-2024"})
dene("yahoo q1", "https://query1.finance.yahoo.com/v8/finance/chart/ALVES.IS", params={"period1": 1709000000, "period2": 1715000000, "interval": "1d"})
dene("yahoo q2", "https://query2.finance.yahoo.com/v8/finance/chart/ALVES.IS", params={"range": "3mo", "interval": "1d"})
dene("stooq", "https://stooq.com/q/d/l/", params={"s": "alves.tr", "i": "d"})
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

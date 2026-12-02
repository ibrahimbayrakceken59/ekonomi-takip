"""F16: ETF günlük fiyat ve temettüler (Nasdaq herkese açık API) -> sonuc/etf/"""
import os, time, requests, pandas as pd
os.makedirs("sonuc/etf", exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36", "Accept": "application/json"}
for t in ("EEM", "EEMO", "EMGF", "EEMV"):
    r = requests.get(f"https://api.nasdaq.com/api/quote/{t}/historical", params={"assetclass": "etf", "fromdate": "2010-01-01", "todate": "2026-11-30", "limit": "9999"}, headers=UA, timeout=60)
    rows = r.json()["data"]["tradesTable"]["rows"]
    pd.DataFrame(rows).to_csv(f"sonuc/etf/{t}_fiyat.csv", index=False)
    time.sleep(2)
    d = requests.get(f"https://api.nasdaq.com/api/quote/{t}/dividends", params={"assetclass": "etf"}, headers=UA, timeout=60).json()
    open(f"sonuc/etf/{t}_temettu_ham.json", "w").write(__import__("json").dumps(d)[:200000])
    def bul(o):
        if isinstance(o, dict):
            if "rows" in o and isinstance(o["rows"], list) and o["rows"] and isinstance(o["rows"][0], dict) and any("amount" in k.lower() for k in o["rows"][0]): return o["rows"]
            for v in o.values():
                r_ = bul(v)
                if r_: return r_
        return None
    dv = bul(d) or []
    pd.DataFrame(dv).to_csv(f"sonuc/etf/{t}_temettu.csv", index=False)
    print(t, len(rows), len(dv)); time.sleep(2)

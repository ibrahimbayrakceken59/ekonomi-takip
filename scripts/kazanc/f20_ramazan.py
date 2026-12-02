"""F20 Ramazan etkisi, XU100. python f20_ramazan.py eko.db [--dogrula]"""
import sys, sqlite3, json
import numpy as np, pandas as pd
from scipy.stats import norm
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus")
BAS = ["2008-09-01", "2009-08-22", "2010-08-11", "2011-08-01", "2012-07-20", "2013-07-09", "2014-06-28", "2015-06-18", "2016-06-06", "2017-05-27",
       "2018-05-16", "2019-05-06", "2020-04-24", "2021-04-13", "2022-04-02", "2023-03-23", "2024-03-11", "2025-03-01", "2026-02-19"]  # Diyanet
c = sqlite3.connect(sys.argv[1])
x = pd.read_sql("select tarih,deger from gozlem where seri='a_xu100'", c, parse_dates=["tarih"]).set_index("tarih").deger.sort_index()
m = pd.read_sql("select tarih,deger from gozlem where seri='v245'", c, parse_dates=["tarih"]).set_index("tarih").deger.sort_index()
x = x.loc["2007-12-01":"2026-11-27"]; r = np.log(x).diff().dropna(); r = r.loc["2008-01-01":]
mf = (m.reindex(r.index, method="ffill") / 100 / 365)
gun = (r.index.to_series().diff().dt.days.fillna(1)).values  # tatil/hafta sonu günlerinin mevduat birikimi
ex = r - mf * gun
ram = pd.Series(False, index=r.index)
for b in BAS:
    b = pd.Timestamp(b); ram[(r.index >= b) & (r.index <= b + pd.Timedelta(days=29))] = True
d = ex.where(ram, 0) * 0  # yer tutucu
y = ex.values; z = ram.values.astype(float)
X = np.column_stack([np.ones(len(y)), z]); beta = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ beta
n = len(y); L = 10; XtX_inv = np.linalg.inv(X.T @ X); S = (X * e[:, None]).T @ (X * e[:, None])
for l in range(1, L + 1):
    G = (X[l:] * e[l:, None]).T @ (X[:-l] * e[:-l, None]); S += (1 - l / (L + 1)) * (G + G.T)
V = XtX_inv @ S @ XtX_inv; t = beta[1] / np.sqrt(V[1, 1]); p = float(1 - norm.cdf(t))
yil = {}
for b in BAS:
    b = pd.Timestamp(b); w = (r.index >= b) & (r.index <= b + pd.Timedelta(days=29))
    yil[str(b.year)] = round(float(ex[w].sum() * 100), 1)
# strateji: Ramazan'da XU100, diğer zaman mevduat
strat = np.where(ram, r, mf * gun); strat_net = strat.sum() - len(BAS) * 2 * 0.002
rap = {"gun_ramazan": int(ram.sum()), "gun_diger": int((~ram).sum()), "fark_gunluk_bp": round(beta[1] * 1e4, 2), "t": round(float(t), 2),
       "ramazan_ort_gunluk_bp": round(float(ex[ram].mean() * 1e4), 2), "diger_ort_gunluk_bp": round(float(ex[~ram].mean() * 1e4), 2),
       "oynaklik_ramazan_%": round(float(r[ram].std() * 100), 2), "oynaklik_diger_%": round(float(r[~ram].std() * 100), 2),
       "ramazan_donemi_mevduat_ustu_%": yil, "pozitif_yil": int(sum(v > 0 for v in yil.values())),
       "strateji_log_toplam": round(float(strat_net), 3), "xu100_log_toplam": round(float(r.sum()), 3), "mevduat_log_toplam": round(float((mf * gun).sum()), 3)}
print(json.dumps(rap, ensure_ascii=False, indent=0)); print("p", round(p, 4))
if "--dogrula" in sys.argv:
    import sicil
    k = sicil.sonuclandir("F20-RAMAZAN", p, rap, "hakem: NW(10) regresyon")
    print(k["durum"], k["lord_sira"], k["alfa_i"])

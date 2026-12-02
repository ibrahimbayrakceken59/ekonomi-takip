"""F17 TR kâr sürprizi (JKP). python f17_sue.py /tmp/jkp [--dogrula]"""
import sys, json
import numpy as np, pandas as pd
from scipy.stats import norm
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus")
D = sys.argv[1]
def nw(x, L=6):
    x = np.asarray(pd.Series(x).dropna(), float); n = len(x); e = x - x.mean(); v = (e @ e) / n
    for l in range(1, L + 1): v += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l]) / n
    return x.mean(), x.mean() / np.sqrt(v / n), n
def seri(f, ad): d = pd.read_csv(f, parse_dates=["date"]); return d[d.name == ad].set_index("date").ret
vw = seri(f"{D}/tur_all_factors_monthly_vw_cap.csv", "niq_su").loc["2010":"2025"]
m, t, n = nw(vw); p = float(1 - norm.cdf(t))
rap = {"n_ay": n, "aylik_%": round(m * 100, 3), "t": round(t, 2)}
ew = seri(f"{D}/tur_all_factors_monthly_ew.csv", "niq_su").loc["2010":"2025"]; rap["esit_agirlik"] = [round(v, 3) for v in nw(ew)[:2]]
rap["esit_agirlik"][0] = round(nw(ew)[0] * 100, 3)
sq = seri(f"{D}/tur_all_factors_monthly_vw_cap.csv", "saleq_su").loc["2010":"2025"]; rap["saleq_su"] = [round(nw(sq)[0] * 100, 3), round(nw(sq)[1], 2)]
pf = pd.read_csv(f"{D}/portfolios__tur_all_factors_monthly_vw_cap.csv", parse_dates=["date"]); q = pf[pf.name == "niq_su"].pivot(index="date", columns="pf", values="ret").loc["2010":"2025"]
ub = q[q.columns.max()] - q.mean(axis=1); rap["uzun_bacak"] = [round(nw(ub)[0] * 100, 3), round(nw(ub)[1], 2)]
for a, b in (("2010", "2017"), ("2018", "2025")):
    x = nw(vw.loc[a:b]); rap[f"{a}-{b}"] = [round(x[0] * 100, 3), round(x[1], 2)]
print(rap, "p", round(p, 4))
if "--dogrula" in sys.argv:
    import sicil
    r = sicil.sonuclandir("F17-SUE", p, rap, "hakem: NW t"); print(r["durum"], r["lord_sira"], r["alfa_i"])

"""F21 Brent Δ(t) → XU100 USD (t+1). python f21_petrol.py brent.csv eko.db [--dogrula]"""
import sys, sqlite3, json
import numpy as np, pandas as pd
from scipy.stats import norm
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus")
b = pd.read_csv(sys.argv[1], parse_dates=["date"]).set_index("date").value.astype(float).resample("ME").last()
c = sqlite3.connect(sys.argv[2])
q = lambda s: pd.read_sql(f"select tarih,deger from gozlem where seri='{s}'", c, parse_dates=["tarih"]).set_index("tarih").deger.sort_index().resample("ME").last()
x, u, m = q("a_xu100"), q("a_usdtry"), q("v245").ffill()
D = pd.DataFrame({"db": np.log(b).diff(), "rx": np.log(x / u).diff().shift(-1), "rx_tl": np.log(x).diff().shift(-1), "mev": np.log(1 + m / 1200).shift(-1)})
D = D.loc["2008-01-31":"2026-10-31"].dropna()
def nw_ols(y, z, L=6):
    X = np.column_stack([np.ones(len(y)), z]); bta = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ bta
    Xi = np.linalg.inv(X.T @ X); S = (X * e[:, None]).T @ (X * e[:, None])
    for l in range(1, L + 1):
        G = (X[l:] * e[l:, None]).T @ (X[:-l] * e[:-l, None]); S += (1 - l / (L + 1)) * (G + G.T)
    V = Xi @ S @ Xi; return bta[1], bta[1] / np.sqrt(V[1, 1])
b1, t1 = nw_ols(D.rx.values, D.db.values); p = float(norm.cdf(t1))  # tek yönlü b<0
b2, t2 = nw_ols(D.rx_tl.values, D.db.values)
sinyal = D.db <= 0  # petrol düştüyse BIST, yükseldiyse mevduat
deg = sinyal.astype(int).diff().abs().fillna(1)
strat = np.where(sinyal, D.rx_tl, D.mev) - deg * 0.002
rap = {"ay": len(D), "egim_usd": round(b1, 3), "t_usd": round(t1, 2), "egim_tl": round(b2, 3), "t_tl": round(t2, 2),
       "strateji_log": round(float(strat.sum()), 3), "xu100_tl_log": round(float(D.rx_tl.sum()), 3), "mevduat_log": round(float(D.mev.sum()), 3),
       "islem_sayisi": int(deg.sum())}
print(json.dumps(rap, ensure_ascii=False, indent=0)); print("p", round(p, 4))
if "--dogrula" in sys.argv:
    import sicil
    k = sicil.sonuclandir("F21-PETROL", p, rap, "hakem: NW(6) regresyon, tek yönlü b<0")
    print(k["durum"], k["lord_sira"], k["alfa_i"])

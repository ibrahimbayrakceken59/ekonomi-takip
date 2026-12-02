"""F18 düzeltilmiş portföyün mutlak getirisi: mevduat (v245, brüt), XU100 (fiyat endeksi; temettü yok), eşit ağırlık evren, beta-eşlenik.
python f18_kiyas.py kar.csv fiyat.csv eko.db"""
import sys, sqlite3, json
import numpy as np, pandas as pd
src = open(__file__.replace("f18_kiyas.py", "f18_duzeltme.py")).read().split("S_eski, S_yeni")[0]
exec(src)
S = sue_tablo(True)
wu = pd.Series(dtype=float); seri = []
for t in aylar:
    son = S[S.erisim <= t].groupby("kod").tail(1).set_index("kod"); son = son[son.erisim > t - pd.Timedelta(days=200)]
    gec = [k for k in son.index if k in P.columns and pd.notna(P.at[t, k])]
    if len(gec) < 30: continue
    rk = son.loc[gec, "sue"].rank(pct=True); ust = rk[rk > 2 / 3].index
    r = Rn.loc[t, gec].fillna(0.0); hu = pd.Series(1 / len(ust), index=ust)
    cu = hu.sub(wu, fill_value=0).abs().sum() * MAL; g = hu * (1 + r[ust]); wu = g / g.sum()
    seri.append({"ay": t, "ust": r[ust].mean() - cu, "evren": r.mean()})
D = pd.DataFrame(seri).set_index("ay")
c = sqlite3.connect(sys.argv[3])
x = pd.read_sql("select tarih,deger from gozlem where seri='a_xu100'", c, parse_dates=["tarih"]).set_index("tarih").deger.resample("ME").last()
m = pd.read_sql("select tarih,deger from gozlem where seri='v245'", c, parse_dates=["tarih"]).set_index("tarih").deger.resample("ME").last().ffill()
D["xu100"] = x.pct_change().shift(-1).reindex(D.index); D["mevduat"] = (m / 1200).reindex(D.index)
D = D.dropna()
def bil(s): return (1 + s).prod() - 1
ex = D.ust - D.mevduat; exm = D.xu100 - D.mevduat
beta = np.cov(ex, exm)[0, 1] / exm.var(); alfa = ex.mean() - beta * exm.mean()
res = ex - beta * exm; ta = alfa / (res.std() / np.sqrt(len(res)))
rap = {"ay": len(D), "bilesik_%": {k: round(bil(D[k]) * 100) for k in ("ust", "evren", "xu100", "mevduat")},
       "yillik_%": {k: round(((1 + bil(D[k])) ** (12 / len(D)) - 1) * 100, 1) for k in ("ust", "evren", "xu100", "mevduat")},
       "sharpe_mevduata_gore": {k: round((D[k] - D.mevduat).mean() / (D[k] - D.mevduat).std() * np.sqrt(12), 2) for k in ("ust", "evren", "xu100")},
       "beta_xu100": round(beta, 2), "alfa_aylik_%": round(alfa * 100, 3), "alfa_t": round(ta, 2),
       "mevduati_gecen_yil": int(sum(bil(g.ust) > bil(g.mevduat) for _, g in D.groupby(D.index.year))),
       "xu100_u_gecen_yil": int(sum(bil(g.ust) > bil(g.xu100) for _, g in D.groupby(D.index.year))),
       "max_dusus_%": {k: round(((1 + D[k]).cumprod() / (1 + D[k]).cumprod().cummax() - 1).min() * 100) for k in ("ust", "xu100")}}
print(json.dumps(rap, ensure_ascii=False, indent=0))
json.dump(rap, open("data/kazanc/f18_kiyas.json", "w"), ensure_ascii=False, indent=1)

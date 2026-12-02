"""F19 SUE × momentum. python f19_sue_mom.py kar.csv fiyat.csv [--dogrula]
Ön kayıt: docs/on_kayit_kazanc_2026_12.md F19."""
import sys, json
import numpy as np, pandas as pd
from scipy.stats import norm
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus")
MAL = 0.003
K = pd.read_csv(sys.argv[1]).drop_duplicates(["kod", "yil", "ay"])
F = pd.read_csv(sys.argv[2], parse_dates=["ay"]).drop_duplicates(["kod", "ay"])

# birikimliden çeyreklik
K = K.sort_values(["kod", "yil", "ay"])
K["onceki"] = K.groupby(["kod", "yil"]).birikimli.shift(1)
K["ceyrek"] = np.where(K.ay == 3, K.birikimli, K.birikimli - K.onceki)
K = K.dropna(subset=["ceyrek"])
K["q"] = K.yil * 4 + K.ay // 3 - 1
K = K.set_index(["kod", "q"]).sort_index()
satir = []
for kod, g in K.groupby(level=0):
    s = g.ceyrek.droplevel(0)
    s = s.reindex(range(s.index.min(), s.index.max() + 1))
    fark = s - s.shift(4)
    sd = fark.shift(1).rolling(8, min_periods=4).std()
    sue = fark / sd
    for q, v in sue.dropna().items():
        y, c = divmod(q + 1, 4)
        if c == 0: y, c = y - 1, 4
        erisim = {1: f"{y}-05-20", 2: f"{y}-08-20", 3: f"{y}-11-20", 4: f"{y + 1}-04-15"}[c]
        if np.isfinite(v): satir.append({"kod": kod, "erisim": pd.Timestamp(erisim), "sue": float(v)})
S = pd.DataFrame(satir).sort_values("erisim")
# aylık fiyat ve getiri
P = F.pivot(index="ay", columns="kod", values="kapanis").sort_index()
R = P.pct_change(fill_method=None).shift(-1)  # t ay sonundan t+1'e
MOM = P.shift(1) / P.shift(12) - 1  # 12-1
aylar = P.loc["2016-01-31":"2026-10-31"].index
w1 = pd.Series(dtype=float); w2 = pd.Series(dtype=float); seri = []
for t in aylar:
    son = S[S.erisim <= t].groupby("kod").tail(1).set_index("kod")
    son = son[son.erisim > t - pd.Timedelta(days=200)]
    gecerli = [k for k in son.index if k in R.columns and pd.notna(R.at[t, k]) and pd.notna(P.at[t, k]) and pd.notna(MOM.at[t, k])]
    if len(gecerli) < 30: continue
    x = son.loc[gecerli, "sue"]; rk = x.rank(pct=True); m = MOM.loc[t, gecerli]
    ust = rk[rk > 2 / 3].index; bir = [k for k in ust if m[k] > m.median()]
    if len(bir) < 5: continue
    r = R.loc[t, gecerli]
    a = pd.Series(1 / len(ust), index=ust); b = pd.Series(1 / len(bir), index=bir)
    c1 = a.sub(w1, fill_value=0).abs().sum() * MAL; c2 = b.sub(w2, fill_value=0).abs().sum() * MAL; w1, w2 = a, b
    seri.append({"ay": t, "n": len(gecerli), "nb": len(bir), "f18": r[ust].mean() - c1, "bir": r[bir].mean() - c2, "evren": r.mean(), "c2": c2})
D = pd.DataFrame(seri).set_index("ay")
D["fazla"] = D.bir - D.f18; D["bir_evren"] = D.bir - D.evren; D["f18_evren"] = D.f18 - D.evren
def nw(x, L=6):
    x = np.asarray(pd.Series(x).dropna(), float); n = len(x); e = x - x.mean(); v = (e @ e) / n
    for l in range(1, L + 1): v += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l]) / n
    return x.mean(), x.mean() / np.sqrt(v / n), n
m, t, n = nw(D.fazla); p = float(1 - norm.cdf(t))
rap = {"ay": n, "ort_hisse": round(D.n.mean()), "ort_birlesik": round(D.nb.mean()), "D19_aylik_%": round(m * 100, 3), "t": round(t, 2),
       "birlesik_eksi_evren_%": round(nw(D.bir_evren)[0] * 100, 3), "birlesik_eksi_evren_t": round(nw(D.bir_evren)[1], 2),
       "f18_eksi_evren_ayni_kume_%": round(nw(D.f18_evren)[0] * 100, 3), "aylik_maliyet_birlesik_%": round(D.c2.mean() * 100, 3),
       "yillik_D19": {str(y): round(g.fazla.mean() * 1200, 1) for y, g in D.groupby(D.index.year)}}
print(json.dumps(rap, ensure_ascii=False, indent=0)); print("p", round(p, 5))
D.to_csv("/tmp/f19_aylik.csv")
if "--dogrula" in sys.argv:
    import sicil
    r = sicil.sonuclandir("F19-SUE-MOM", p, rap, "hakem: NW t, maliyetli")
    print(r["durum"], r["lord_sira"], r["alfa_i"])

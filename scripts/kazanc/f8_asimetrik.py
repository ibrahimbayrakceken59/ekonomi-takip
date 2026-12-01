"""F8: 2'ye 1 hedef/stop kuralı. python f8_asimetrik.py <db>"""
import sys, numpy as np, pandas as pd
import kesif as k
p, mev = k.yukle(sys.argv[1]); P, R, rf = k.hazirla(p, mev)
MAL = {"xu100": 0.003, "xbank": 0.003, "usd": 0.006}
DON = {"2005-2014": ("2005", "2014"), "2015-2021": ("2015", "2021"), "2022-2026": ("2022", "2026")}
for v in ("xu100", "xbank", "usd"):
    f = P[v].dropna(); r = f.pct_change(); sig = r.rolling(20).std().shift(0)
    rfc = rf.reindex(f.index).fillna(0).cumsum()
    fv, sv, rv = f.values, sig.values, rfc.values
    rows = []
    for i in range(60, len(f) - 61):
        s = 2 * sv[i]
        if not np.isfinite(s) or not np.isfinite(rv[i]):
            continue
        yol = fv[i + 1:i + 61] / fv[i] - 1
        ust = np.where(yol >= 2 * s)[0]; alt = np.where(yol <= -s)[0]
        a = ust[0] if len(ust) else 99; b = alt[0] if len(alt) else 99
        j = min(a, b, 59)
        g = yol[j]; mev_ = rv[i + 1 + j] - rv[i]
        rows.append({"t": f.index[i], "kazan": a < b, "sure": j + 1,
                     "net": (g - mev_ - MAL[v]) * 100, "R": g / s})
    d = pd.DataFrame(rows).set_index("t")
    for ad, (b, e) in DON.items():
        x = d.loc[b:e]
        # aynı süre sıradan al-tut: rastgele başlangıç günleri, aynı süre dağılımı
        rng = np.random.default_rng(1); idx = rng.integers(60, len(f) - 61, len(x))
        alt = [(fv[i + s_] / fv[i] - 1 - (rv[i + s_] - rv[i]) - MAL[v]) * 100 for i, s_ in zip(idx, x.sure.values)
               if b <= str(f.index[i].year) <= e or True]
        print(f"{v:6s} {ad}: n={len(x)} isabet %{x.kazan.mean()*100:.0f}  ort süre {x.sure.mean():.0f}g  "
              f"işlem başı net %{x.net.mean():+.2f}  ort R {x.R.mean():+.2f}")

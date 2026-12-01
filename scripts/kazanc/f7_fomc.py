"""F7 FOMC öncesi kayma. Kullanım: python f7_fomc.py <db> <fomc_csv>. Ön kayıt: docs/on_kayit_kazanc_2026_12.md"""
import sys
import numpy as np, pandas as pd
import kesif as k

p, mev = k.yukle(sys.argv[1]); P, R, rf = k.hazirla(p, mev)
fomc = pd.to_datetime(pd.read_csv(sys.argv[2])["tarih"])
rng = np.random.default_rng(k.rng_tohum)


def olaylar(seri, rfg, gunler, mal):
    out = []
    idx = seri.dropna().index
    for t in gunler:
        if t not in idx:
            continue
        i = idx.get_loc(t)
        if i == 0:
            continue
        r = seri.loc[t] / seri.iloc[i - 1] - 1
        out.append({"tarih": t, "net": (r - rfg.loc[t] - mal) * 100, "brut": r * 100})
    return pd.DataFrame(out)


def boot(x, B=2000):
    x = np.asarray(x); xc = x - x.mean()
    m = np.array([rng.choice(xc, len(x)).mean() for _ in range(B)])
    return float((m >= x.mean()).mean())


spx_idx = p["spx"].dropna().index
rf_spx = rf.reindex(spx_idx).ffill().fillna(0) * 0  # S&P için mevduat düşülmez (USD); yalnız rapor
seriler = {"xu100": (P["xu100"], rf, 0.003), "xbank": (P["xbank"], rf, 0.003), "spx": (p["spx"].dropna(), rf_spx, 0.0005)}
for donem, (b, s) in k.DONEM.items():
    print(f"\n== {donem} {b}..{s}")
    g = fomc[(fomc >= b) & (fomc <= s)]
    for ad, (ser, rfg, mal) in seriler.items():
        o = olaylar(ser, rfg, g, mal)
        if o.empty:
            continue
        orta = o["tarih"].iloc[len(o) // 2]
        y1, y2 = o[o.tarih < orta]["net"].mean(), o[o.tarih >= orta]["net"].mean()
        print(f"{ad:6s} n={len(o):3d} net ort %{o.net.mean():+.3f} brut %{o.brut.mean():+.3f} isabet {(o.net>0).mean():.2f} "
              f"p={boot(o.net):.3f} yari1 {y1:+.3f} yari2 {y2:+.3f} yillik≈%{o.net.mean()*len(o)/((pd.Timestamp(s)-pd.Timestamp(b)).days/365.25):+.2f}")

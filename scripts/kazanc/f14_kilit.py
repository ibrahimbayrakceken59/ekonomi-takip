"""F14 satmama taahhüdü bitişi. python f14_kilit.py olaylar.csv fiyat.csv [--dogrula]
Gün 0 = bitiş tarihinde ya da sonrasındaki ilk işlem günü. Piyasa: aynı kayıttaki END_DEGER (BIST 100)."""
import sys, json
import numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus")
E = pd.read_csv(sys.argv[1]); F = pd.read_csv(sys.argv[2], parse_dates=["tarih"])
out = []
for _, r in E.iterrows():
    f = F[F.kod == r.kod].dropna(subset=["kapanis", "endeks"]).sort_values("tarih").reset_index(drop=True)
    if f.empty: continue
    i0 = f.index[f.tarih >= pd.Timestamp(r.bitis)]
    if len(i0) == 0: continue
    i0 = i0[0]
    if i0 < 11 or i0 + 20 >= len(f): continue
    ar = np.log(f.kapanis).diff() - np.log(f.endeks).diff()
    out.append({"kod": r.kod, "bitis": r.bitis, "CAR_0_20": ar.iloc[i0:i0 + 21].sum(), "CAR_m10_m1": ar.iloc[i0 - 10:i0].sum(),
                "CAR_0_5": ar.iloc[i0:i0 + 6].sum()})
D = pd.DataFrame(out)
rap = {"n": len(D), **{f"{c}_ort_%": round(D[c].mean() * 100, 2) for c in ("CAR_m10_m1", "CAR_0_5", "CAR_0_20")},
       "CAR_0_20_medyan_%": round(D.CAR_0_20.median() * 100, 2), "negatif_orani": round((D.CAR_0_20 < 0).mean(), 2)}
D["yil"] = D.bitis.str[:4]; print(D.groupby("yil").CAR_0_20.agg(["size", "mean", "median"]).round(4).to_string())
print(rap); D.to_csv("/tmp/f14_olaylar.csv", index=False)
if "--dogrula" in sys.argv:
    import sicil
    x = D.CAR_0_20.values; rng = np.random.default_rng(20261201); xc = x - x.mean()
    bm = np.array([rng.choice(xc, len(x)).mean() for _ in range(2000)])
    p = max(float((bm <= x.mean()).mean()), 1 / 2000)  # tek yönlü: ortalama < 0
    print(json.dumps(sicil.sonuclandir("F14-LOCKUP", p, rap, "hakem: olay düzeyinde bootstrap"), ensure_ascii=False, indent=1))

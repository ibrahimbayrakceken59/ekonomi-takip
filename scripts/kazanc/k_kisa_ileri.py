"""P-İLERİ analizi: canlı defter anlık görüntülerinde P1 kuralı (kenar ≥ 0,05, τ ≥ 30 sn) ile gerçekten satışta olan en iyi
satış fiyatından alınabilecek fırsatlar ve sonuçları. Aynı (pazar, taraf) için 10 sn içinde tekrar sayılmaz.
Kullanım: python scripts/kazanc/k_kisa_ileri.py <sonuc/pmi klasörü>"""
import glob, os, sys, numpy as np, pandas as pd
from scipy.stats import norm

out = []
D, P = [], []
for k in sorted(glob.glob(os.path.join(sys.argv[1], "*/defter.parquet"))):
    D.append(pd.read_parquet(k)); P.append(pd.read_parquet(k.replace("defter", "pazar")))
d = pd.concat(D); m = pd.concat(P).drop_duplicates(["v", "h", "T0"])
d = d.merge(m, on=["v", "h", "T0"], how="inner")
d = d[d["up_kazandi"] >= 0]
d["tau"] = d["T0"] + d["W"] - d["t_defter"]
z = np.log(d["S"] / d["K"]) / (d["sigma"] * np.sqrt(d["tau"].clip(lower=1)))
d["q_up"] = norm.cdf(z)
out.append(f"anlık görüntü {len(d):,}, pazar {d[['v','h','T0']].drop_duplicates().shape[0]}, spot→defter gecikme medyan {(d.t_defter - d.t_spot).median():.2f} sn")
F = []
for taraf, q, ask, n, kaz in (("up", d["q_up"], d["up_ask"], d["up_ask_n"], d["up_kazandi"] == 1),
                             ("dn", 1 - d["q_up"], d["dn_ask"], d["dn_ask_n"], d["up_kazandi"] == 0)):
    p = ask
    eski = p * d["rate"].fillna(0) * (p * (1 - p)) ** d["us"].fillna(1)
    fr = np.where(d["v"] == "btc", 0.05, 0.01)
    ucret = np.maximum(eski, fr * p * (1 - p))
    x = pd.DataFrame({"v": d.v, "h": d.h, "T0": d.T0, "t": d.t_defter, "tau": d.tau, "taraf": taraf, "q": q, "ask": p,
                      "n": n, "ucret": ucret, "kazandi": kaz.astype(int)})
    x["kenar"] = x.q - x.ask - x.ucret - 0.005
    F.append(x)
F = pd.concat(F).dropna(subset=["ask"])
out.append(f"ortalama en iyi satış: Up+Down toplamı {(d.up_ask + d.dn_ask).mean():.4f} (1'in üstü = spread)")
f = F[(F.tau >= 30) & (F.kenar >= 0.05)].sort_values("t")
f["blok"] = (f["t"] // 10).astype(int)
f = f.drop_duplicates(["v", "h", "T0", "taraf", "blok"])
f["pay"] = np.minimum(f["n"], 100 / f["ask"])
f["kz"] = (f.kazandi - f.ask - f.ucret - 0.005) * f.pay
f["yat"] = (f.ask + f.ucret + 0.005) * f.pay
out.append(f"P1 fırsat (10 sn tekilleştirilmiş): {len(f)}, pazar {f[['v','h','T0']].drop_duplicates().shape[0]}, "
           f"ort kenar {f.kenar.mean():.3f}, isabet {f.kazandi.mean():.3f}, getiri/yatırım {f.kz.sum() / max(f.yat.sum(), 1e-9):+.4f}, "
           f"K/Z ${f.kz.sum():,.1f} / ${f.yat.sum():,.1f}, ort mevcut miktar {f.n.mean():.1f} pay")
for (v, h), g in f.groupby(["v", "h"]):
    out.append(f"  {v} {h}: {len(g)} fırsat, getiri {g.kz.sum() / g.yat.sum():+.4f}, isabet {g.kazandi.mean():.3f}")
print("\n".join(out))
open(os.path.join(sys.argv[1], "analiz.txt"), "w").write("\n".join(out))
f.to_csv(os.path.join(sys.argv[1], "firsatlar.csv"), index=False)

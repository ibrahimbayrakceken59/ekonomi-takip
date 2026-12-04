"""K-KISA-1 / P analizi (ön kayıt: docs/on_kayit_kisa_2026_12.md). Girdi: pm_kesif.py çıktısı klasörü (islem_*.parquet).
Kullanım: python scripts/kazanc/k_kisa_p.py <klasor> [--p4]"""
import glob, os, sys, numpy as np, pandas as pd
from scipy.stats import norm

KL = sys.argv[1]
W = {"15m": 900, "5m": 300}
parca = []
for f in sorted(glob.glob(os.path.join(KL, "islem_*.parquet"))):
    _, v, h, gun = os.path.basename(f)[:-8].split("_")
    d = pd.read_parquet(f); d["varlik"] = v; d["vade"] = h; d["W"] = W[h]; parca.append(d)
d = pd.concat(parca, ignore_index=True)
d["tau"] = d["T0"] + d["W"] - d["ts"]
d = d[(d["tau"] > 0) & (d["sigma"] > 0) & d["S1"].notna() & d["K"].notna()].copy()
d["ay"] = d["gun"].str[:7]
d["pazar"] = d["varlik"] + d["vade"] + d["T0"].astype(str)
z = np.log(d["S1"] / d["K"]) / (d["sigma"] * np.sqrt(d["tau"]))
d["z"] = z
q_up = norm.cdf(z)
d["q"] = np.where(d["oi"] == 0, q_up, 1 - q_up)
p = d["fiyat"]
eski = p * d["ucret_rate"].fillna(0) * (p * (1 - p)) ** d["ucret_us"].fillna(1)
fr = np.where((d["varlik"] == "btc"), 0.05, 0.01)
d["ucret"] = np.maximum(eski, fr * p * (1 - p))
d["kazandi"] = ((d["oi"] == 0) == (d["up_kazandi"] == 1)).astype(int)
KAY = 0.005
d["kenar"] = d["q"] - p - d["ucret"] - KAY
d["kz_pay"] = d["kazandi"] - p - d["ucret"] - KAY
d["alinan_pay"] = np.minimum(d["pay"], 100 / p.clip(lower=0.01))
d["kz_usd"] = d["kz_pay"] * d["alinan_pay"]
d["yatirim"] = (p + d["ucret"] + KAY) * d["alinan_pay"]
B = d[d["taraf"] == "B"]
gun_sayisi = d["gun"].nunique()
rng = np.random.default_rng(7)


def kume_boot(x, n=2000):
    g = x.groupby("pazar").agg(kz=("kz_usd", "sum"), y=("yatirim", "sum"))
    if len(g) < 5: return np.nan, np.nan
    oran = g["kz"].sum() / g["y"].sum()
    idx = rng.integers(0, len(g), (n, len(g)))
    kz = g["kz"].to_numpy()[idx].sum(1); y = g["y"].to_numpy()[idx].sum(1)
    b = kz / y
    return oran, oran / b.std()


def rapor(ad, x):
    if len(x) == 0: return f"{ad}: olay yok"
    oran, t = kume_boot(x)
    aylik = x.groupby("ay").apply(lambda g: g["kz_usd"].sum() / g["yatirim"].sum(), include_groups=False)
    return (f"{ad}: işlem {len(x):,}, pazar {x['pazar'].nunique():,}, ort kenar {x['kenar'].mean():.3f}, isabet {x['kazandi'].mean():.3f}, "
            f"ort fiyat {x['fiyat'].mean():.3f}, ort ücret {x['ucret'].mean():.4f} | getiri/yatırım {oran:+.4f} (kümeli t {t:.2f}) | "
            f"toplam K/Z ${x['kz_usd'].sum():,.0f} / yatırım ${x['yatirim'].sum():,.0f}, gün başı ${x['kz_usd'].sum() / gun_sayisi:,.0f} | "
            f"aylar pozitif {int((aylik > 0).sum())}/{len(aylik)} " + " ".join(f"{k[5:]}:{v:+.3f}" for k, v in aylik.items()))


out = [f"Taker işlem {len(d):,} (alım {len(B):,}), pazar {d['pazar'].nunique():,}, gün {gun_sayisi}"]
# temel: Binance kapanışı sonucu ne sıklıkta doğru tahmin ediyor (Chainlink farkı)
mk = d.drop_duplicates("pazar")
out.append(f"Binance kapanış yönü = Chainlink sonucu: {(mk['binance_up'] == mk['up_kazandi']).mean():.4f} (n {len(mk)})")
out.append(f"Up kazanma oranı: {mk['up_kazandi'].mean():.3f}")
# kalibrasyon: model vs işlem fiyatı, τ dilimleri
for lo, hi in [(600, 900), (300, 600), (120, 300), (30, 120), (5, 30), (0, 5)]:
    x = B[(B["tau"] >= lo) & (B["tau"] < hi)]
    if len(x) == 0: continue
    out.append(f"τ[{lo},{hi}) alım {len(x):,}: Brier fiyat {((x['fiyat'] - x['kazandi']) ** 2).mean():.4f}, model {((x['q'] - x['kazandi']) ** 2).mean():.4f}; "
               f"ort fiyat {x['fiyat'].mean():.3f} ort q {x['q'].mean():.3f} isabet {x['kazandi'].mean():.3f}")
# model kalibrasyonu (q kovası → isabet), tüm alımlar
B2 = B.assign(kova=pd.cut(B["q"], [0, .1, .3, .5, .7, .9, 1.0]))
out.append("q kovası → isabet / ort fiyat: " + "; ".join(f"{k}: {g['kazandi'].mean():.3f}/{g['fiyat'].mean():.3f} (n {len(g):,})" for k, g in B2.groupby("kova", observed=True)))

P1 = B[(B["tau"] >= 30) & (B["kenar"] >= 0.05)]
out.append(rapor("P1 ANA (τ≥30, kenar≥0,05)", P1))
for e in (0.02, 0.10, 0.20):
    out.append(rapor(f"P2 kenar≥{e}", B[(B["tau"] >= 30) & (B["kenar"] >= e)]))
for (v, h), g in P1.groupby(["varlik", "vade"]):
    out.append(rapor(f"P2 {v} {h}", g))
for lo, hi in [(30, 120), (120, 300), (300, 900)]:
    out.append(rapor(f"P2 τ[{lo},{hi})", P1[(P1["tau"] >= lo) & (P1["tau"] < hi)]))
out.append(rapor("P3 vade sonu (5≤τ<30, q≥0,98, kenar≥0,02)", B[(B["tau"] >= 5) & (B["tau"] < 30) & (B["q"] >= 0.98) & (B["kenar"] >= 0.02)]))
# kontrol: rastgele alım (tüm τ≥30 alımlar)
out.append(rapor("Kontrol: tüm τ≥30 alımlar", B[B["tau"] >= 30]))

# P4: Şubat–Mart'ta lojistik kalibrasyon, Nisan–Haziran'da uygula
import statsmodels.api as sm
egit = B[(B["ay"] <= "2026-03") & (B["tau"] >= 30)].drop_duplicates(["pazar", "ts", "oi"])
egit = egit.sample(min(len(egit), 400000), random_state=1)


def X(x):
    zz = np.where(x["oi"] == 0, x["z"], -x["z"]).clip(-8, 8)
    return np.column_stack([np.ones(len(x)), zz, zz * np.log(x["tau"]), np.log(x["tau"])])


m = sm.Logit(egit["kazandi"].to_numpy(), X(egit)).fit(disp=0)
test = B[(B["ay"] >= "2026-04") & (B["tau"] >= 30)].copy()
test["q"] = m.predict(X(test))
test["kenar"] = test["q"] - test["fiyat"] - test["ucret"] - KAY
out.append(f"P4 lojistik katsayılar {np.round(m.params, 4).tolist()}")
out.append(rapor("P4 (Nis–Haz, kalibre q, kenar≥0,05)", test[test["kenar"] >= 0.05]))
out.append(rapor("P4 kenar≥0,10", test[test["kenar"] >= 0.10]))
print("\n".join(out))
open(os.path.join(KL, "analiz.txt"), "w").write("\n".join(out))

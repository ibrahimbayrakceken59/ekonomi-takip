"""K-KISA-1 / P analizi (ön kayıt: docs/on_kayit_kisa_2026_12.md). Girdi: pm_kesif.py çıktısı klasörü (islem_*.parquet).
Kullanım: python scripts/kazanc/k_kisa_p.py <klasor> [--p4]"""
import glob, os, sys, numpy as np, pandas as pd
from scipy.stats import norm

KL = sys.argv[1]
W = {"15m": 900, "5m": 300}
KAY = 0.005


def hazirla(f):
    _, v, h, gun = os.path.basename(f)[:-8].split("_")
    d = pd.read_parquet(f, filters=[("taraf", "==", "B")], columns=["T0", "ts", "oi", "fiyat", "pay", "up_kazandi", "K", "S1",
                                                                   "sigma", "binance_up", "ucret_rate", "ucret_us"])
    tau = d["T0"].to_numpy() + W[h] - d["ts"].to_numpy()
    ok = (tau > 0) & (d["sigma"].to_numpy() > 0) & d["S1"].notna().to_numpy() & d["K"].notna().to_numpy()
    d = d[ok]; tau = tau[ok]
    z = np.log(d["S1"] / d["K"]).to_numpy() / (d["sigma"].to_numpy() * np.sqrt(tau))
    q_up = norm.cdf(z); oi = d["oi"].to_numpy()
    p = d["fiyat"].to_numpy()
    eski = p * d["ucret_rate"].fillna(0).to_numpy() * (p * (1 - p)) ** d["ucret_us"].fillna(1).to_numpy()
    fr = 0.05 if v == "btc" else 0.01
    return pd.DataFrame({"pazar": v + h + d["T0"].astype(str), "varlik": v, "vade": h, "gun": gun, "ay": gun[:7],
                         "tau": tau.astype("int32"), "z": z.astype("float32"), "oi": oi.astype("int8"),
                         "q": np.where(oi == 0, q_up, 1 - q_up).astype("float32"), "fiyat": p.astype("float32"),
                         "ucret": np.maximum(eski, fr * p * (1 - p)).astype("float32"),
                         "kazandi": ((oi == 0) == (d["up_kazandi"].to_numpy() == 1)).astype("int8"),
                         "pay": np.minimum(d["pay"].to_numpy(), 100 / np.clip(p, 0.01, None)).astype("float32"),
                         "binance_up": d["binance_up"].to_numpy().astype("int8"), "up_kazandi": d["up_kazandi"].to_numpy().astype("int8")})


d = pd.concat([hazirla(f) for f in sorted(glob.glob(os.path.join(KL, "islem_*.parquet")))], ignore_index=True)
for c in ["pazar", "varlik", "vade", "gun", "ay"]: d[c] = d[c].astype("category")
p = d["fiyat"]
d["alinan_pay"] = d["pay"]
d["kenar"] = d["q"] - p - d["ucret"] - KAY
d["kz_pay"] = d["kazandi"] - p - d["ucret"] - KAY
d["kz_usd"] = d["kz_pay"] * d["alinan_pay"]
d["yatirim"] = (p + d["ucret"] + KAY) * d["alinan_pay"]
B = d
gun_sayisi = d["gun"].nunique()
rng = np.random.default_rng(7)


def kume_boot(x, n=2000):
    g = x.groupby("pazar", observed=True).agg(kz=("kz_usd", "sum"), y=("yatirim", "sum"))
    if len(g) < 5: return np.nan, np.nan
    oran = g["kz"].sum() / g["y"].sum()
    idx = rng.integers(0, len(g), (n, len(g)))
    kz = g["kz"].to_numpy()[idx].sum(1); y = g["y"].to_numpy()[idx].sum(1)
    b = kz / y
    return oran, oran / b.std()


def rapor(ad, x):
    if len(x) == 0: return f"{ad}: olay yok"
    oran, t = kume_boot(x)
    aylik = x.groupby("ay", observed=True).apply(lambda g: g["kz_usd"].sum() / g["yatirim"].sum(), include_groups=False)
    return (f"{ad}: işlem {len(x):,}, pazar {x['pazar'].nunique():,}, ort kenar {x['kenar'].mean():.3f}, isabet {x['kazandi'].mean():.3f}, "
            f"ort fiyat {x['fiyat'].mean():.3f}, ort ücret {x['ucret'].mean():.4f} | getiri/yatırım {oran:+.4f} (kümeli t {t:.2f}) | "
            f"toplam K/Z ${x['kz_usd'].sum():,.0f} / yatırım ${x['yatirim'].sum():,.0f}, gün başı ${x['kz_usd'].sum() / gun_sayisi:,.0f} | "
            f"aylar pozitif {int((aylik > 0).sum())}/{len(aylik)} " + " ".join(f"{k[5:]}:{v:+.3f}" for k, v in aylik.items()))


out = [f"Taker alım {len(B):,}, pazar {d['pazar'].nunique():,}, gün {gun_sayisi}"]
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
for (v, h), g in P1.groupby(["varlik", "vade"], observed=True):
    out.append(rapor(f"P2 {v} {h}", g))
for lo, hi in [(30, 120), (120, 300), (300, 900)]:
    out.append(rapor(f"P2 τ[{lo},{hi})", P1[(P1["tau"] >= lo) & (P1["tau"] < hi)]))
out.append(rapor("P3 vade sonu (5≤τ<30, q≥0,98, kenar≥0,02)", B[(B["tau"] >= 5) & (B["tau"] < 30) & (B["q"] >= 0.98) & (B["kenar"] >= 0.02)]))
# kontrol: rastgele alım (tüm τ≥30 alımlar)
out.append(rapor("Kontrol: tüm τ≥30 alımlar", B[B["tau"] >= 30]))

# P4: Şubat–Mart'ta lojistik kalibrasyon, Nisan–Haziran'da uygula
import statsmodels.api as sm
egit = B[(B["ay"].astype(str) <= "2026-03") & (B["tau"] >= 30)].drop_duplicates(["pazar", "tau", "oi"])
egit = egit.sample(min(len(egit), 400000), random_state=1)


def X(x):
    zz = np.where(x["oi"] == 0, x["z"], -x["z"]).clip(-8, 8)
    return np.column_stack([np.ones(len(x)), zz, zz * np.log(x["tau"]), np.log(x["tau"])])


m = sm.Logit(egit["kazandi"].to_numpy(), X(egit)).fit(disp=0)
test = B[(B["ay"].astype(str) >= "2026-04") & (B["tau"] >= 30)].copy()
test["q"] = m.predict(X(test))
test["kenar"] = test["q"] - test["fiyat"] - test["ucret"] - KAY
out.append(f"P4 lojistik katsayılar {np.round(m.params, 4).tolist()}")
out.append(rapor("P4 (Nis–Haz, kalibre q, kenar≥0,05)", test[test["kenar"] >= 0.05]))
out.append(rapor("P4 kenar≥0,10", test[test["kenar"] >= 0.10]))
print("\n".join(out))
open(os.path.join(KL, "analiz.txt"), "w").write("\n".join(out))

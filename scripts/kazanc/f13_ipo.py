"""F13 halka arz eşit dağıtım. python f13_ipo.py tablo.csv fiyat.csv [--dogrula]"""
import sys, json
import numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus")

MAL = 0.004
T = pd.read_csv(sys.argv[1]); F = pd.read_csv(sys.argv[2], parse_dates=["tarih"])
T = T[T.dagitim.fillna("").str.contains("Eşit", case=False) & T.kisi_tl.notna() & T.kod.notna()].copy()
out = []
for _, r in T.iterrows():
    f = F[(F.kod == r.kod) & (F.tarih >= pd.Timestamp(r.ilk_islem))].dropna(subset=["kapanis"]).sort_values("tarih")
    if len(f) < 2: continue
    k = f.kapanis.values
    onceki = np.concatenate([[r.fiyat], k[:-1]])
    tavan = k / onceki - 1 >= 0.095
    j = next((i for i, t in enumerate(tavan[:30]) if not t), min(29, len(k) - 1))
    r1 = k[j] / r.fiyat - 1 - MAL; r0 = k[0] / r.fiyat - 1 - MAL
    out.append({"kod": r.kod, "ilk_islem": r.ilk_islem, "yil": int(str(r.ilk_islem)[:4]), "fiyat": r.fiyat, "kisi_tl": r.kisi_tl,
                "katilimci": r.katilimci, "tavan_gun": int(j), "R1": r1, "R0": r0, "kisi_kazanc_R1_tl": r.kisi_tl * r1})
D = pd.DataFrame(out)
yil = D.groupby("yil").agg(arz=("kod", "size"), R1_ort=("R1", "mean"), R1_medyan=("R1", "median"), R0_ort=("R0", "mean"),
                           kayip_orani=("R1", lambda x: (x < 0).mean()), tavan_gun_ort=("tavan_gun", "mean"),
                           kisi_tl_ort=("kisi_tl", "mean"), kisi_yillik_kazanc_tl=("kisi_kazanc_R1_tl", "sum"), katilimci_ort=("katilimci", "mean"))
pd.set_option("display.width", 200); print(yil.round(3).to_string())
D.to_csv("/tmp/f13_arzlar.csv", index=False)
if "--dogrula" in sys.argv:
    import sicil
    x = D[(D.ilk_islem >= "2023-01-01") & (D.ilk_islem <= "2026-11-30")]["R1"].values
    rng = np.random.default_rng(20261201); xc = x - x.mean()
    bm = np.array([rng.choice(xc, len(x)).mean() for _ in range(2000)])
    p = max(float((bm >= x.mean()).mean()), 1 / 2000)
    k = sicil.sonuclandir("F13-IPO", p, {"n": int(len(x)), "R1_ort_%": float(x.mean() * 100), "R1_medyan_%": float(np.median(x) * 100)}, "hakem: arz düzeyinde bootstrap")
    print(json.dumps(k, ensure_ascii=False, indent=1))

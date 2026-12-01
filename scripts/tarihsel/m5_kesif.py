"""KEŞİF (ön kayıt dışı, başarı sayılmaz): Test C ölçüm hatası kontrolü. Yalnız önceki 4 haftada kesintisiz satışı olan (stokta) ürün-mağazalar ve |fiyat değişimi| <= %50.
Test C (ön kayıt: docs/on_kayit_tarihsel_2026_12.md). Fiyat değişimi -> satış adedi, M5 (Walmart).
Fark-farkı: olay = ürün-mağaza haftalık fiyatı önceki haftaya göre >= %5 düşüş (ayrıca >= %5 artış);
kontrol = aynı ürün, aynı hafta, fiyatı değişmeyen (|Δ| < %0,5) diğer mağazalar."""
import os, subprocess, zipfile, json, pathlib, datetime as dt
import numpy as np, pandas as pd

S = pathlib.Path("sonuc"); S.mkdir(exist_ok=True)
D = pathlib.Path("/tmp/m5"); D.mkdir(exist_ok=True)
RNG = np.random.default_rng(20261201); BOOT = 2000

subprocess.run(["kaggle", "competitions", "download", "-c", "m5-forecasting-accuracy", "-p", str(D)], check=True)
z = next(D.glob("*.zip")); zipfile.ZipFile(z).extractall(D)
cal = pd.read_csv(D / "calendar.csv")
sat = pd.read_csv(D / "sales_train_evaluation.csv")
fiy = pd.read_csv(D / "sell_prices.csv")

gun = [c for c in sat.columns if c.startswith("d_")]
hafta_of_gun = cal.set_index("d").loc[gun, "wm_yr_wk"].values
haftalar = np.unique(hafta_of_gun)
X = sat[gun].values.astype(np.int32)
W = np.zeros((len(sat), len(haftalar)), np.float64)
pos = np.searchsorted(haftalar, hafta_of_gun)
for j in range(len(haftalar)):
    W[:, j] = X[:, pos == j].sum(axis=1)
tam = np.array([(pos == j).sum() == 7 for j in range(len(haftalar))])  # yalnız tam haftalar

anahtar = sat["item_id"] + "|" + sat["store_id"]
fiy["k"] = fiy["item_id"] + "|" + fiy["store_id"]
P = fiy.pivot_table(index="k", columns="wm_yr_wk", values="sell_price").reindex(index=anahtar.values, columns=haftalar).values

lp = np.log(P); dlp = np.full_like(lp, np.nan); dlp[:, 1:] = lp[:, 1:] - lp[:, :-1]
ly = np.log1p(W)
pre = np.full_like(ly, np.nan)
for j in range(4, ly.shape[1]):
    pre[:, j] = ly[:, j - 4:j].mean(axis=1)
item = sat["item_id"].values
item_kod, item_idx = np.unique(item, return_inverse=True)

def olaylar(isaret):
    """isaret=-1 düşüş, +1 artış. Döndürür: olay listesi (satır, hafta) ve her ufuk için DiD."""
    esik = np.log(0.95) if isaret < 0 else np.log(1.05)
    ev = (dlp <= esik) if isaret < 0 else (dlp >= esik)
    ev &= np.abs(dlp) <= np.log(1.5)
    sabit = np.abs(dlp) < np.log(1.005)
    kayit = {0: [], 1: [], 2: []}; dlp_ev = []; itm = []
    df = pd.DataFrame({"item": item_idx})
    for j in range(5, ly.shape[1] - 2):
        if not (tam[j] and tam[j + 1] and tam[j + 2]): continue
        stokta = (W[:, j - 4:j] > 0).all(axis=1) & (W[:, j:j + 3] > 0).all(axis=1)
        e = np.where(ev[:, j] & ~np.isnan(pre[:, j]) & stokta)[0]
        if len(e) == 0: continue
        k = np.where(sabit[:, j] & ~np.isnan(pre[:, j]) & stokta)[0]
        # kontrol ortalamaları ürün bazında
        for h in (0, 1, 2):
            y = ly[:, j + h] - pre[:, j]
            kont = pd.Series(y[k]).groupby(item_idx[k]).mean()
            ky = kont.reindex(item_idx[e]).values
            kayit[h].append(np.where(np.isnan(ky), np.nan, y[e] - ky))
        dlp_ev.append(dlp[e, j]); itm.append(item_idx[e])
    res = {h: np.concatenate(v) for h, v in kayit.items()}
    d = np.concatenate(dlp_ev); it = np.concatenate(itm)
    m = ~np.isnan(res[0]) & ~np.isnan(res[2])
    return {h: res[h][m] for h in res}, d[m], it[m]

def kume_boot(v, it):
    """Ürün kümesine göre bootstrap: ortalama farkı için %95 GA."""
    df = pd.DataFrame({"v": v, "it": it}).groupby("it")["v"].agg(["sum", "count"])
    s, c = df["sum"].values, df["count"].values; n = len(s); out = []
    for _ in range(BOOT):
        w = np.bincount(RNG.integers(0, n, n), minlength=n)
        out.append((w * s).sum() / (w * c).sum())
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]

def oran_boot(v0, v2, it):
    df = pd.DataFrame({"a": v0, "b": v2, "it": it}).groupby("it")[["a", "b"]].sum()
    a, b = df["a"].values, df["b"].values; n = len(a); out = []
    for _ in range(BOOT):
        w = np.bincount(RNG.integers(0, n, n), minlength=n)
        out.append((w * b).sum() / (w * a).sum())
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]

sonuc = {"on_kayit": "docs/on_kayit_tarihsel_2026_12.md", "calisma": dt.datetime.utcnow().isoformat(timespec="minutes"),
         "veri": {"seri": int(len(sat)), "hafta": int(len(haftalar)), "donem": [cal["date"].iloc[0], cal["date"].iloc[len(gun) - 1]]}}
for ad, isaret in [("dusus", -1), ("artis", +1)]:
    r, d, it = olaylar(isaret)
    e0, e1, e2 = (float(np.mean(r[h])) for h in (0, 1, 2))
    esn = r[0] / d
    out = {"olay_sayisi": int(len(d)), "urun_sayisi": int(len(np.unique(it))),
           "ort_fiyat_degisimi_%": round(float(np.mean(np.expm1(d)) * 100), 2),
           "DiD_olay_haftasi_log": round(e0, 4), "DiD_olay_ga": [round(x, 4) for x in kume_boot(r[0], it)],
           "DiD_1_hafta_sonra": round(e1, 4), "DiD_2_hafta_sonra": round(e2, 4),
           "oran_2hafta_olay": round(e2 / e0, 3) if e0 else None, "oran_ga": [round(x, 3) for x in oran_boot(r[0], r[2], it)],
           "ortuk_esneklik_medyan": round(float(np.median(esn)), 3)}
    if isaret < 0:
        out["C1_gecti"] = bool(e0 > 0 and out["DiD_olay_ga"][0] > 0)
        out["C2_gecti"] = bool(out["oran_2hafta_olay"] is not None and out["oran_2hafta_olay"] < 0.5)
        h = len(d) // 2; sira = np.argsort(np.arange(len(d)))  # olaylar zaman sırasıyla eklendi
        out["kararlilik_ilk_ikinci_yari"] = [round(float(np.mean(r[0][:h])), 4), round(float(np.mean(r[0][h:])), 4)]
    sonuc[ad] = out
(S / "m5_kesif_sonuc.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(sonuc, ensure_ascii=False, indent=1))

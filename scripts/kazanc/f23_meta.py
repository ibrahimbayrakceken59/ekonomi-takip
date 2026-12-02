"""F23 mekanizma meta-analizi. python f23_meta.py port_op.csv.gz SignalDoc.csv [--dogrula]"""
import sys, json
import numpy as np, pandas as pd
from scipy.stats import spearmanr, norm
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus")
R = pd.read_csv(sys.argv[1]); R = R[R.port == "LS"].copy(); R["date"] = pd.to_datetime(R.date); R["y"] = R.date.dt.year
Dc = pd.read_csv(sys.argv[2]); Dc = Dc[Dc["Cat.Signal"] == "Predictor"].set_index("Acronym")
Dc = Dc[Dc.index.isin(R.signalname.unique())]
def ort(s, y0, y1):
    x = R[(R.signalname == s) & (R.y >= y0) & (R.y <= y1)].ret; return x.mean() if len(x) >= 12 else np.nan
def ozellik(s, kesim):
    d = Dc.loc[s]; cd = d["Cat.Data"]
    return {"muhasebe": float(cd == "Accounting"), "fiyat": float(cd == "Price"), "analist": float(cd == "Analyst"),
            "vw": float(d["Stock Weight"] == "VW"), "uzun_tutma": float(d["Portfolio Period"] >= 12), "log_t": np.log(max(abs(d["T-Stat"]), 1)) if pd.notna(d["T-Stat"]) else np.nan,
            "acik": float(d["Predictability in OP"] == "1_clear"), "orneklem_uz": d.SampleEndYear - d.SampleStartYear,
            "gecmis_oos": ort(s, int(d.SampleEndYear) + 1, kesim)}
X_cols = ["muhasebe", "fiyat", "analist", "vw", "uzun_tutma", "log_t", "acik", "orneklem_uz", "gecmis_oos"]
ogr, test = [], []
for s, d in Dc.iterrows():
    if d.Year <= 2004:
        f = ozellik(s, 2004); f["sonuc"] = ort(s, 2005, 2012); f["s"] = s; ogr.append(f)
    else:
        f = ozellik(s, 2012); f["sonuc"] = ort(s, max(int(d.Year) + 1, 2013), 2024); f["s"] = s; test.append(f)
O = pd.DataFrame(ogr).dropna(); T = pd.DataFrame(test).dropna(subset=["sonuc"])
T["gecmis_oos"] = T.gecmis_oos.fillna(O.gecmis_oos.median()); T = T.dropna()
mu, sd = O[X_cols].mean(), O[X_cols].std().replace(0, 1)
A = np.column_stack([np.ones(len(O)), ((O[X_cols] - mu) / sd).values]); b = np.linalg.lstsq(A, O.sonuc.values, rcond=None)[0]
T["tahmin"] = np.column_stack([np.ones(len(T)), ((T[X_cols] - mu) / sd).values]) @ b
rho = spearmanr(T.tahmin, T.sonuc).correlation
rng = np.random.default_rng(20261202); perm = np.array([spearmanr(rng.permutation(T.tahmin.values), T.sonuc).correlation for _ in range(10000)])
p = float((perm >= rho).mean()); p = max(p, 1e-4)
# ekonomik: en üst beşte bir vs tüm test sinyalleri, 2013–2024 aylık
ust = T[T.tahmin >= T.tahmin.quantile(0.8)].s.tolist(); hepsi = T.s.tolist()
W = R[R.signalname.isin(hepsi) & (R.y >= 2013)].pivot_table(index="date", columns="signalname", values="ret")
for s in hepsi:  # yayın yılından önceki aylar sayılmaz
    W.loc[W.index.year <= int(Dc.loc[s].Year), s] = np.nan
fark = (W[ust].mean(axis=1) - W.mean(axis=1)).dropna()
def nw(x, L=6):
    x = np.asarray(x, float); n = len(x); e = x - x.mean(); v = (e @ e) / n
    for l in range(1, L + 1): v += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l]) / n
    return x.mean(), x.mean() / np.sqrt(v / n)
mf, tf = nw(fark.values)
# betimleyici: kategori bazında koruma oranı (tüm sinyaller, tüm yayın sonrası)
kor = []
for s, d in Dc.iterrows():
    i = ort(s, int(d.SampleStartYear), int(d.SampleEndYear)); po = ort(s, int(d.Year) + 1, 2024)
    if pd.notna(i) and pd.notna(po) and i > 0: kor.append({"s": s, "veri": d["Cat.Data"], "eko": d["Cat.Economic"], "ic": i, "sonra": po, "vw": d["Stock Weight"]})
K = pd.DataFrame(kor)
kat = K.groupby("veri").agg(n=("s", "size"), ic=("ic", "mean"), sonra=("sonra", "mean")); kat["koruma"] = kat.sonra / kat.ic
eko = K.groupby("eko").agg(n=("s", "size"), ic=("ic", "mean"), sonra=("sonra", "mean")); eko["koruma"] = eko.sonra / eko.ic
eko = eko[eko.n >= 5].sort_values("koruma", ascending=False)
rap = {"ogrenme_n": len(O), "test_n": len(T), "katsayilar_std": dict(zip(["sabit"] + X_cols, np.round(b, 3))),
       "spearman": round(float(rho), 3), "p_perm": p, "ust_besli_n": len(ust), "ust_besli_eksi_hepsi_aylik_%": round(mf, 3), "t": round(tf, 2),
       "test_ort_sonuc_%": round(T.sonuc.mean(), 3), "genel_koruma": round(K.sonra.mean() / K.ic.mean(), 2),
       "veri_turu": kat.round(3).to_dict("index"), "ekonomik_kategori": eko.round(3).to_dict("index")}
print(json.dumps(rap, ensure_ascii=False, indent=0, default=float)); print("p", p)
json.dump(rap, open("data/kazanc/f23_meta.json", "w"), ensure_ascii=False, indent=1, default=float)
if "--dogrula" in sys.argv:
    import sicil
    k = sicil.sonuclandir("F23-META", p, {k: v for k, v in rap.items() if k in ("ogrenme_n", "test_n", "spearman", "ust_besli_eksi_hepsi_aylik_%", "t")}, "hakem: permütasyon 10000")
    print(k["durum"], k["lord_sira"], k["alfa_i"])

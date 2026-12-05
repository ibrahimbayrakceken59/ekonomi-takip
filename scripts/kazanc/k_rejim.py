"""K-REJİM-1 (ön kayıt: docs/on_kayit_trend_2026_12.md §K-REJİM-1). Koşula göre strateji seçimi / işlem yapmama, aylık walk-forward.
Girdi: /tmp/tk/kripto, /tmp/ek, /tmp/tr/trend (metrik), /tmp/trend3/islemler.parquet. Çıktı: /tmp/rejim/{rapor.txt, islemler.parquet}"""
import os, glob, heapq, numpy as np, pandas as pd
from scipy import stats

OUT = os.environ.get("REJIM_OUT", "/tmp/rejim"); os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(5)
ADAY_TREND = ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"]
OZ_TEMEL = ["btc30_y", "oyn_yuzdelik", "oyn_degisim", "trend_verim", "fon3g_y", "hacim24", "alici24_y", "likidite", "r24_y"]
OZ_EK = ["oi24", "tasfiye_y"]
LAM = float(os.environ.get("REJIM_LAM", 10.0))  # duyarlılık: ön kayıt değeri 10
GECIKME = int(os.environ.get("REJIM_GECIKME", 0)) * 3600  # duyarlılık: özellikleri N saat eski kullan (sızıntı kontrolü)
ILK_AY = pd.Timestamp("2023-07-01"); SON_AY = pd.Timestamp("2026-11-01")

# ---------- veri ----------
p = pd.concat([pd.read_parquet(f"{k}/perp_1h.parquet") for k in ("/tmp/tk/kripto", "/tmp/ek")])
t = p.acilis_zamani.astype("int64").to_numpy(); p["t"] = np.where(t > 1e14, t // 10**6, t // 1000) // 3600 * 3600
f = pd.concat([pd.read_parquet(f"{k}/funding.parquet") for k in ("/tmp/tk/kripto", "/tmp/ek")])
t = f.calc_time.astype("int64").to_numpy(); f["t"] = np.where(t > 1e14, t // 10**6, t // 1000); f = f.sort_values("t")
OI = {os.path.basename(x)[7:-8]: pd.read_parquet(x, columns=["t", "sum_open_interest"]).drop_duplicates("t").set_index("t").sort_index()["sum_open_interest"].astype(float)
      for x in glob.glob("/tmp/tr/trend/metrik_*.parquet")}

OZ = {}; SER = {}
btc_c = None
for s, g in p.groupby("sembol"):
    g = g.drop_duplicates("t").set_index("t").sort_index()
    g = g.reindex(np.arange(g.index[0], g.index[-1] + 3600, 3600)).ffill()
    c = g.kapanis.astype(float); lr = np.log(c).diff()
    kap = g.index + 3600  # özellikler mum kapanışında bilinir
    o = pd.DataFrame(index=kap)
    v30 = lr.rolling(720).std(); v7 = lr.rolling(168).std()
    o["oyn_yuzdelik"] = v30.rolling(8760, min_periods=2000).rank(pct=True).to_numpy()
    o["oyn_degisim"] = (v7 / v30).to_numpy()
    o["trend_verim"] = (np.abs(np.log(c / c.shift(720))) / lr.abs().rolling(720).sum()).to_numpy()
    fs = f[f.sembol == s]; fm = fs.set_index("t")["last_funding_rate"].rolling(9).mean()
    o["fon3g"] = fm.reindex(kap, method="ffill").to_numpy() if len(fm) else np.nan
    v = g.hacim.astype(float); qv = g.quote_hacim.astype(float)
    o["hacim24"] = (v.rolling(24).sum() / (v.rolling(720).sum() / 30)).to_numpy()
    o["alici24"] = (g.alici_hacim.astype(float).rolling(24).sum() / v.rolling(24).sum() - 0.5).to_numpy()
    am = (lr.abs() / qv.replace(0, np.nan)).rolling(24).mean()
    o["likidite"] = (am / am.rolling(2160, min_periods=500).median()).to_numpy()
    o["r24"] = (c / c.shift(24) - 1).to_numpy()
    if s in OI:
        oi = OI[s].reindex(kap - 300, method="ffill").to_numpy()
        o["oi24"] = oi / np.r_[np.full(24, np.nan), oi[:-24]] - 1
        doi = np.r_[np.nan, np.diff(oi)]
        zor = (np.abs(lr.to_numpy()) > 1.5 * v30.to_numpy()) & (doi < 0)
        o["tasfiye"] = pd.Series(np.where(zor, np.sign(lr.to_numpy()), 0.0)).rolling(24).sum().to_numpy()
    else:
        o["oi24"] = np.nan; o["tasfiye"] = np.nan
    OZ[s] = o; SER[s] = g
    if s == "BTCUSDT": btc_c = c
btc30 = pd.Series((btc_c / btc_c.shift(720) - 1).to_numpy(), index=btc_c.index + 3600)

# ---------- işlemler ----------
T = pd.read_parquet("/tmp/trend3/islemler.parquet")
T = T[T.strat.isin(ADAY_TREND) & (T.t_giris < pd.Timestamp("2026-12-01").value // 10**9)][["strat", "sembol", "t_giris", "t_cikis", "yon", "stop_pct", "net", "R"]]

# tepki adayı (K-TREND-1 aynası), maliyet K-TREND-3 ile aynı
REV = []
for s, g in SER.items():
    o_, c_ = g.acilis.astype(float).to_numpy(), g.kapanis.astype(float).to_numpy(); idx = g.index.to_numpy()
    h_, l_ = g.yuksek.astype(float), g.dusuk.astype(float)
    g4 = g.assign(b=g.index // 14400 * 14400).groupby("b").agg(h=("yuksek", "max"), l=("dusuk", "min"), c=("kapanis", "last"))
    pc = g4.c.shift(1); tr = np.maximum(g4.h - g4.l, np.maximum((g4.h - pc).abs(), (g4.l - pc).abs()))
    atr4 = tr.ewm(alpha=1 / 14, adjust=False).mean(); atr4.index = atr4.index + 14400
    r24 = np.r_[np.full(24, np.nan), c_[24:] / c_[:-24] - 1]
    ft = f[f.sembol == s]; FT, FR = ft.t.to_numpy(), np.r_[0, np.cumsum(ft.last_funding_rate.to_numpy())]
    i = 24
    while i < len(c_) - 26:
        if abs(r24[i]) >= 0.05:
            d0 = -int(np.sign(r24[i])); E = o_[i + 1]; X = o_[i + 25]
            tg, tc = idx[i + 1], idx[i + 25]
            fon = -d0 * (FR[np.searchsorted(FT, tc)] - FR[np.searchsorted(FT, tg)])
            net = d0 * (X / E - 1) - 0.0016 + fon
            a = atr4.asof(tg)
            sp = 2 * a / E if a == a and a > 0 else np.nan
            REV.append(("TEPKI-24s", s, tg, tc, d0, sp, net, net / sp if sp == sp else np.nan))
            i += 25
        else:
            i += 1
R = pd.DataFrame(REV, columns=T.columns)
A = pd.concat([T, R.dropna(subset=["R"])], ignore_index=True)

# özellikleri ekle (giriş anında bilinen = sinyal mumu kapanışı = t_giris)
parcalar = []
for s, x in A.groupby("sembol"):
    o = OZ[s].reindex(x.t_giris.to_numpy() - GECIKME)
    x = x.copy()
    for k in ["oyn_yuzdelik", "oyn_degisim", "trend_verim", "hacim24", "likidite", "oi24"]: x[k] = o[k].to_numpy()
    x["fon3g_y"] = o["fon3g"].to_numpy() * x.yon; x["alici24_y"] = o["alici24"].to_numpy() * x.yon
    x["r24_y"] = o["r24"].to_numpy() * x.yon; x["tasfiye_y"] = o["tasfiye"].to_numpy() * x.yon
    x["btc30_y"] = btc30.reindex(x.t_giris.to_numpy() - GECIKME).to_numpy() * x.yon
    parcalar.append(x)
A = pd.concat(parcalar, ignore_index=True)
A = A[np.isfinite(A.R)]
A["ay"] = pd.to_datetime(A.t_giris, unit="s").dt.to_period("M").dt.to_timestamp()
A["hafta"] = A.t_giris // (7 * 86400)


def ridge_tahmin(egit, test, oz):
    X = egit[oz].astype(float); mu, sd = X.mean(), X.std().replace(0, 1)
    Xs = ((X - mu) / sd).fillna(0).to_numpy(); y = egit.R.to_numpy()
    Xt = ((test[oz].astype(float) - mu) / sd).fillna(0).to_numpy()
    Xa = np.c_[np.ones(len(Xs)), Xs]; P = np.eye(Xa.shape[1]) * LAM; P[0, 0] = 0
    b = np.linalg.solve(Xa.T @ Xa + P, Xa.T @ y)
    return np.c_[np.ones(len(Xt)), Xt] @ b, b


A["tahmin"] = np.nan; KATSAYI = []
for ad, x in A.groupby("strat"):
    for ay in pd.date_range(ILK_AY, SON_AY, freq="MS"):
        egit = x[x.t_cikis < ay.value // 10**9]; test = x[x.ay == ay]
        if len(test) == 0 or len(egit) < 200: continue
        tah, b = ridge_tahmin(egit, test, OZ_TEMEL)
        A.loc[test.index, "tahmin"] = tah
        KATSAYI.append([ad, ay] + list(b[1:]))
W = A[A.tahmin.notna()].copy(); W["al"] = W.tahmin > 0
if os.environ.get("REJIM_PLASEBO"):  # duyarlılık: tahminleri ay içinde karıştır (seçim oranı aynı, bilgi yok)
    W["al"] = W.groupby(["strat", "ay"]).al.transform(lambda a: rng.permutation(a.to_numpy()))
K = pd.DataFrame(KATSAYI, columns=["strat", "ay"] + OZ_TEMEL)
out = [f"K-REJİM-1 walk-forward {ILK_AY:%Y-%m} – {SON_AY:%Y-%m}; tahmin edilen işlem {len(W):,}"]


def fark_boot(x, B=3000):
    h = x.groupby("hafta"); haf = np.array(list(h.groups.keys()))
    S = h.apply(lambda g: pd.Series({"n": len(g), "s": g.R.sum(), "na": g.al.sum(), "sa": g.R[g.al].sum()}), include_groups=False)
    n, s_, na, sa = S.n.to_numpy(), S.s.to_numpy(), S.na.to_numpy(), S.sa.to_numpy()
    d0 = sa.sum() / max(na.sum(), 1) - s_.sum() / n.sum()
    idx = rng.integers(0, len(S), (B, len(S)))
    d = sa[idx].sum(1) / np.maximum(na[idx].sum(1), 1) - s_[idx].sum(1) / n[idx].sum(1)
    m = sa[idx].sum(1) / np.maximum(na[idx].sum(1), 1)
    return d0, (d <= 0).mean(), (m <= 0).mean()


out.append("\nAna ölçüt (aday başına; Bonferroni α = 0,01): seçilen − tümü ortalama R")
for ad, x in W.groupby("strat"):
    d0, p_fark, p_sec = fark_boot(x)
    out.append(f"  {ad}: işlem {len(x):,}, alınan %{x.al.mean()*100:.0f} | tümü R {x.R.mean():+.3f}, alınan {x.R[x.al].mean():+.3f}, "
               f"atlanan {x.R[~x.al].mean():+.3f} | fark {d0:+.3f} (p {p_fark:.3f}){' GEÇTİ' if p_fark <= 0.01 else ''}; "
               f"alınan > 0 p {p_sec:.3f} | yıllar alınan R: " + " ".join(f"{y}:{v:+.2f}" for y, v in x[x.al].groupby(pd.to_datetime(x[x.al].t_giris, unit='s').dt.year).R.mean().items()))

# katsayı kararlılığı (işlem yapma koşulları)
out.append("\nKatsayı işareti kararlılığı (aylık modellerde pozitif katsayı oranı; 1 = hep pozitif, 0 = hep negatif):")
for ad, k in K.groupby("strat"):
    out.append(f"  {ad}: " + ", ".join(f"{z} {(k[z] > 0).mean():.2f}" for z in OZ_TEMEL))

# değişken başına tek başına açıklayıcılık (walk-forward tek değişkenli ridge)
out.append("\nTek değişkenli walk-forward açıklayıcılık: Spearman(tahmin, gerçekleşen R); haftalık blok bootstrap p; BH %5 (aday × değişken)")
satir = []
for ad, x in A.groupby("strat"):
    for z in OZ_TEMEL + OZ_EK:
        x2 = x.dropna(subset=[z]) if z in OZ_EK else x
        tah = pd.Series(np.nan, index=x2.index)
        for ay in pd.date_range(ILK_AY, SON_AY, freq="MS"):
            egit = x2[x2.t_cikis < ay.value // 10**9]; test = x2[x2.ay == ay]
            if len(test) == 0 or len(egit) < 100: continue
            tah.loc[test.index] = ridge_tahmin(egit, test, [z])[0]
        y = x2.assign(th=tah).dropna(subset=["th"])
        if len(y) < 100: continue
        rho = stats.spearmanr(y.th, y.R).statistic
        hafta = y.hafta.to_numpy(); u = np.unique(hafta); gidx = {h: np.where(hafta == h)[0] for h in u}
        bs = []
        for _ in range(300):
            sec = np.concatenate([gidx[h] for h in rng.choice(u, len(u))])
            bs.append(stats.spearmanr(y.th.to_numpy()[sec], y.R.to_numpy()[sec]).statistic)
        bs = np.array(bs); pv = (bs <= 0).mean() if rho > 0 else (bs >= 0).mean()
        satir.append((ad, z, len(y), rho, min(1, 2 * pv)))
U = pd.DataFrame(satir, columns=["strat", "degisken", "n", "rho", "p"])
m = len(U); sira = np.argsort(U.p.to_numpy()); gec = np.zeros(m, bool)
k_ = np.where(U.p.to_numpy()[sira] <= 0.05 * np.arange(1, m + 1) / m)[0]
if len(k_): gec[sira[:k_.max() + 1]] = True
U["BH"] = gec
out.append(U.sort_values("p").round(4).to_string(index=False))

# portföy: seçilenler vs hepsi (5 aday birlikte), 1.000 $, %1 risk, toplam ≤ %5, nominal ≤ 3×
def portfoy(x, BAS=1000.0):
    x = x.sort_values("t_giris"); eq = BAS; acik = []; an = ar = 0.0; e = []; tepe = BAS; dd = 0.0
    for tg, tc, sp, net in zip(x.t_giris, x.t_cikis, x.stop_pct, x.net):
        while acik and acik[0][0] <= tg:
            c, nom, rk, nt = heapq.heappop(acik); eq += nom * nt; an -= nom; ar -= rk; tepe = max(tepe, eq); dd = min(dd, eq / tepe - 1)
        rk = 0.01 * eq
        if ar + rk > 0.05 * eq: continue
        nom = min(rk / sp, 3 * eq - an)
        if nom <= 0: continue
        heapq.heappush(acik, (tc, nom, nom * sp, net)); an += nom; ar += nom * sp
    while acik:
        c, nom, rk, nt = heapq.heappop(acik); eq += nom * nt; tepe = max(tepe, eq); dd = min(dd, eq / tepe - 1)
    return eq, dd


yil = (W.t_giris.max() - W.t_giris.min()) / 86400 / 365.25
for ad, x in [("5 aday, hepsi", W), ("5 aday, yalnız seçilenler", W[W.al])] + [(f"{a}: hepsi / seçilen", None) for a in []]:
    eq, dd = portfoy(x)
    out.append(f"Portföy {ad}: işlem {len(x):,}, 1.000 $ → {eq:,.0f} $ (yıllık %{((eq/1000)**(1/yil)-1)*100:+.1f}), max düşüş %{dd*100:.0f}")
for ad, x in W.groupby("strat"):
    e1, d1 = portfoy(x); e2, d2 = portfoy(x[x.al])
    out.append(f"  {ad}: hepsi {e1:,.0f} $ (düşüş %{d1*100:.0f}) | seçilen {e2:,.0f} $ (düşüş %{d2*100:.0f})")

# "işlem yapma" kararlarının dağılımı: hangi koşullarda hiçbir aday seçilmedi
W["gun"] = W.t_giris // 86400
gun = W.groupby("gun").agg(sinyal=("al", "size"), secilen=("al", "sum"))
out.append(f"\nSinyal olan günlerin %{(gun.secilen == 0).mean()*100:.0f}'inde hiçbir sinyal seçilmedi (işlem yapma).")
print("\n".join(out))
open(f"{OUT}/rapor.txt", "w").write("\n".join(out))
W.to_parquet(f"{OUT}/islemler.parquet", index=False); U.to_csv(f"{OUT}/degisken.csv", index=False)

# canlı deneysel uyarı için dondurulmuş model anlık görüntüsü (tüm 2022-01 – 2026-11 işlemleriyle; walk-forward testinde KULLANILMAZ)
if os.environ.get("REJIM_DISA"):
    import json
    M = {"olusturma": "2026-12-05", "ozellikler": OZ_TEMEL, "lam": LAM, "not": "K-REJİM-1 son model; perp verisiyle eğitildi, canlıda spot vekilleriyle kullanılır (deneysel)", "aday": {}}
    for ad, x in A.groupby("strat"):
        X = x[OZ_TEMEL].astype(float); mu, sd = X.mean(), X.std().replace(0, 1)
        _, b = ridge_tahmin(x, x.iloc[:1], OZ_TEMEL)
        wx = W[W.strat == ad]
        M["aday"][ad] = {"mu": mu.round(6).tolist(), "sd": sd.round(6).tolist(), "b": np.round(b, 6).tolist(),
                         "gecmis": {"tum_R": round(float(wx.R.mean()), 3), "secilen_R": round(float(wx.R[wx.al].mean()), 3),
                                    "atlanan_R": round(float(wx.R[~wx.al].mean()), 3), "secilen_isabet": round(float((wx.net[wx.al] > 0).mean()), 3),
                                    "n": int(len(wx))}}
    json.dump(M, open("/home/claude/repo/config/rejim_model.json", "w"), ensure_ascii=False, indent=1)
    print("model yazıldı")

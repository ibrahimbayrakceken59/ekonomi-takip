"""K-TREND-3 rapor: portföy sermaye simülasyonu (1.000 $, işlem başı risk, toplam risk ≤ %5, nominal ≤ 3×), ölçütler, çoklu test.
Kullanım: python scripts/kazanc/k_trend3_rapor.py <islemler.parquet> <cikti_klasoru>"""
import sys, os, heapq, numpy as np, pandas as pd
from scipy import stats

T = pd.read_parquet(sys.argv[1]); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
ARALIK = pd.Timestamp("2026-12-01").value // 10**9
T.loc[T.t_giris >= ARALIK, "donem"] = "ARALIK"  # olay dönemi: hiçbir testte kullanılmaz
T = T[T.donem != "ARALIK"]
rng = np.random.default_rng(11)
BAS = 1000.0


def portfoy(x, risk=0.01, maxrisk=0.05, maxnom=3.0):
    x = x.sort_values("t_giris")
    eq = BAS; acik = []  # (t_cikis, nominal, risk_tutari, net)
    acik_nom = acik_risk = 0.0
    kayit = []
    for tg, tc, sp, net, yon in zip(x.t_giris.to_numpy(), x.t_cikis.to_numpy(), x.stop_pct.to_numpy(), x.net.to_numpy(), x.yon.to_numpy()):
        while acik and acik[0][0] <= tg:
            c, nom, rk, nt, e0 = heapq.heappop(acik)
            eq += nom * nt; acik_nom -= nom; acik_risk -= rk
        if eq <= 0: break
        rk = risk * eq
        if acik_risk + rk > maxrisk * eq + 1e-9: continue
        nom = rk / sp
        kalan = maxnom * eq - acik_nom
        if nom > kalan:
            if kalan < 0.1 * nom: continue
            nom = kalan; rk = nom * sp
        heapq.heappush(acik, (tc, nom, rk, net, eq)); acik_nom += nom; acik_risk += rk
        kayit.append((tg, tc, yon, net, nom * net / eq, nom, eq))
    while acik:
        c, nom, rk, nt, e0 = heapq.heappop(acik); eq += nom * nt
    K = pd.DataFrame(kayit, columns=["tg", "tc", "yon", "net", "f", "nom", "eq0"])
    # kapalı işlem sermaye eğrisi (çıkış sırasına göre)
    k2 = K.sort_values("tc"); e = BAS + np.cumsum(k2.nom.to_numpy() * k2.net.to_numpy())
    return K, e, eq


def en_uzun_kayip(net):
    m = c = 0
    for v in net:
        c = c + 1 if v <= 0 else 0; m = max(m, c)
    return m


def pencere(f, N):
    if len(f) < N: return None
    lg = np.log1p(np.clip(f, -0.99, None)); c = np.r_[0, np.cumsum(lg)]
    w = BAS * np.exp(c[N:] - c[:-N])
    return np.median(w), np.percentile(w, 5), np.percentile(w, 95), (w < BAS).mean(), len(w)


def kayip_olasiligi(f, H, B=4000, blok=20):
    if len(f) < 50: return np.nan, np.nan
    n = len(f); lg = np.log1p(np.clip(f, -0.99, None))
    p25 = p50 = 0
    for _ in range(B):
        idx = [];
        while len(idx) < H:
            s = rng.integers(0, n); L = rng.geometric(1 / blok)
            idx.extend(((s + np.arange(L)) % n).tolist())
        yol = np.cumsum(lg[idx[:H]]); mn = np.exp(yol.min())
        p25 += mn <= 0.75; p50 += mn <= 0.5
    return p25 / B, p50 / B


def hafta_t(x):
    if len(x) < 20: return np.nan, np.nan
    w = x.groupby(x.t_giris // (7 * 86400))["R"].sum() / x.groupby(x.t_giris // (7 * 86400))["R"].size().mean()
    t = w.mean() / (w.std() / np.sqrt(len(w)))
    return t, 1 - stats.t.cdf(t, len(w) - 1)


satir = []
for ad, x in T.groupby("strat"):
    r = {"strat": ad}
    for d in ("IS", "OOS1", "OOS2"):
        y = x[x.donem == d]
        r[f"n_{d}"] = len(y); r[f"R_{d}"] = y.R.mean() if len(y) else np.nan
        r[f"t_{d}"], r[f"p_{d}"] = hafta_t(y)
    K, e, son = portfoy(x)
    yil = (x.t_giris.max() - x.t_giris.min()) / 86400 / 365.25
    kaz, kay = K.net[K.net > 0], K.net[K.net <= 0]
    tepe = np.maximum.accumulate(np.r_[BAS, e])
    r.update({"islem_port": len(K), "isabet": (K.net > 0).mean(), "ort_kazanan_%": kaz.mean() * 100, "ort_kaybeden_%": kay.mean() * 100,
              "beklenti_R": x.R.mean(), "beklenti_net_%": x.net.mean() * 100,
              "son_sermaye": son, "yillik_%": ((max(son, 1e-9) / BAS) ** (1 / yil) - 1) * 100,
              "max_dusus_%": (np.r_[BAS, e] / tepe - 1).min() * 100, "en_uzun_kayip": en_uzun_kayip(K.net.to_numpy()),
              "long_R": x[x.yon > 0].R.mean(), "short_R": x[x.yon < 0].R.mean(),
              "long_n": int((x.yon > 0).sum()), "short_n": int((x.yon < 0).sum())})
    for N in (10, 100, 1000):
        pw = pencere(K.f.to_numpy(), N)
        if pw: r.update({f"w{N}_medyan": pw[0], f"w{N}_kotu5": pw[1], f"w{N}_iyi5": pw[2], f"w{N}_zarar_ol": pw[3], f"w{N}_pencere": pw[4]})
    r["P25_1000"], r["P50_1000"] = kayip_olasiligi(K.f.to_numpy(), 1000)
    for rj in ("ayı", "yatay", "boğa"):
        z = x[x.rejim_trend == rj]; r[f"R_{rj}"] = z.R.mean() if len(z) else np.nan
    for rj in ("yüksek", "düşük"):
        z = x[x.rejim_oyn == rj]; r[f"R_oyn_{rj}"] = z.R.mean() if len(z) else np.nan
    satir.append(r); print(ad, round(r["beklenti_R"], 3), round(son, 1), flush=True)
O = pd.DataFrame(satir)
# çoklu test: OOS1, BH %5
p = O["p_OOS1"].fillna(1).to_numpy(); m = len(p); sira = np.argsort(p)
bh = np.zeros(m, bool); esik = 0.05 * np.arange(1, m + 1) / m
gec = np.where(p[sira] <= esik)[0]
if len(gec): bh[sira[:gec.max() + 1]] = True
O["BH_OOS1"] = bh
O["IS_ilk5"] = O["strat"].isin(O.nlargest(5, "R_IS")["strat"])
O["Bonf_OOS1"] = O["IS_ilk5"] & (O["p_OOS1"] <= 0.01)
O["Bonf_OOS2"] = O["IS_ilk5"] & (O["p_OOS2"] <= 0.01)
O.to_csv(f"{OUT}/ozet.csv", index=False)
print("BH OOS1 geçen:", O[O.BH_OOS1].strat.tolist())
print("IS ilk 5:", O[O.IS_ilk5][["strat", "R_IS", "R_OOS1", "p_OOS1", "R_OOS2", "p_OOS2"]].to_string())

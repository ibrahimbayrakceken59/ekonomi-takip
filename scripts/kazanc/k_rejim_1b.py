"""K-REJİM-1b (ön kayıt: docs/on_kayit_trend_2026_12.md §K-REJİM-1b). Güvenilirlik sürümü.
Bağımsız sinyal simülasyonu, tepkiye gerçek stop, sembol başına tek pozisyon + yön riski ≤ %3, saatlik MTM düşüş, karşılaştırmalar.
Girdi: /tmp/tk/kripto, /tmp/ek, /tmp/tr/trend. Çıktı: /tmp/rejim1b/{rapor.txt, sinyaller.parquet, portfoy_*.csv}"""
import os, sys, heapq, numpy as np, pandas as pd
from numba import njit

OUT = "/tmp/rejim1b"; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(17)
YON_MAL, STOP_EK = 0.0008, 0.0005

# --- K-REJİM-1 özellikleri (aynı kod) ---
src = open("/home/claude/repo/scripts/kazanc/k_rejim.py").read()
g1 = {"__name__": "rejim"}; exec(compile(src[:src.index("# ---------- işlemler ----------")], "k_rejim", "exec"), g1)
OZ, btc30, SER, f = g1["OZ"], g1["btc30"], g1["SER"], g1["f"]
OZ_TEMEL, ridge_tahmin = g1["OZ_TEMEL"], None
LAM = 10.0
# --- K-TREND-3 göstergeleri ---
src3 = open("/home/claude/repo/scripts/kazanc/k_trend3.py").read()
sys.argv = ["x", "/tmp/tk/kripto", "/tmp/ek", "/tmp/tr/trend"]
g3 = {"__name__": "t3"}; exec(compile(src3[:src3.index("TUM = []")].replace("@njit(cache=True)", "@njit"), "k_trend3", "exec"), g3)
hazir, isaretler, FS = g3["hazir"], g3["isaretler"], g3["FS"]
ARALIK = pd.Timestamp("2026-12-01").value // 10**9


@njit
def sim_tek(o, h, l, c, at, idx_sig, yon, stop_tip, fix, cikis, maxh, tbL, tbS, atr_dis):
    n = len(o); m = len(idx_sig)
    cik_i = np.full(m, -1); X = np.full(m, np.nan); E = np.full(m, np.nan); D = np.full(m, np.nan); ND = np.full(m, -1)
    for j in range(m):
        i = idx_sig[j]; d0 = yon[j]
        if i + 1 >= n: continue
        e = o[i + 1]; a = atr_dis[j] if atr_dis[j] > 0 else at[i]
        dist = fix * e if stop_tip == 0 else 2.0 * a
        if not dist > 0: continue
        st = e - d0 * dist; uc = e; k = i + 1
        while k < n:
            if k > i + 1 and ((d0 == 1 and o[k] <= st) or (d0 == -1 and o[k] >= st)):
                X[j] = o[k]; ND[j] = 1; break
            if (d0 == 1 and l[k] <= st) or (d0 == -1 and h[k] >= st):
                X[j] = st; ND[j] = 0; break
            if cikis == 1:
                if d0 == 1:
                    uc = max(uc, h[k]); st = max(st, uc - 3.0 * at[k])
                else:
                    uc = min(uc, l[k]); st = min(st, uc + 3.0 * at[k])
            if cikis == 3 and k - i >= maxh and k + 1 < n:  # süre çıkışı
                X[j] = o[k + 1]; ND[j] = 5; k += 1; break
            k += 1
        if ND[j] < 0: continue
        cik_i[j] = k; E[j] = e; D[j] = dist
    return cik_i, E, X, D, ND


def fon(s, t0, t1):
    ft, fr = FS[s]; cc = np.r_[0, np.cumsum(fr)]
    return cc[np.searchsorted(ft, t1)] - cc[np.searchsorted(ft, t0)]


SIG = []
for s in SER:
    for gr in ("D20", "D55", "EMAX", "PB"):
        G = hazir[(s, 4)]; sL, sS, tbL, tbS = isaretler(G, gr, 20 if gr == "D20" else 55)
        ii = np.where(sL | sS)[0]; yn = np.where(sL[ii], 1, -1)
        ci, E, X, D, ND = sim_tek(G.o.to_numpy(), G.h.to_numpy(), G.l.to_numpy(), G.c.to_numpy(), G.atr.to_numpy(), ii, yn, 1, 0.0, 1, 0,
                                  np.asarray(tbL, np.bool_), np.asarray(tbS, np.bool_), np.zeros(len(ii)))
        ok = ci >= 0; idx = G.index.to_numpy()
        tg = idx[ii[ok] + 1]; tc = idx[np.minimum(ci[ok], len(idx) - 1)] + np.where(ND[ok] == 5, 0, 4 * 3600)
        SIG.append(pd.DataFrame({"strat": f"{gr}-4s-A-TR", "sembol": s, "t_giris": tg, "t_cikis": tc, "yon": yn[ok], "E": E[ok], "X": X[ok],
                                 "stop_pct": D[ok] / E[ok], "neden": ND[ok]}))
    # tepki: saatlik, 24 s ≥ %5, gerçek 2×ATR(4 s) stop + 24 s süre
    G1 = hazir[(s, 1)]; c = G1.c.to_numpy(); idx = G1.index.to_numpy()
    r24 = np.r_[np.full(24, np.nan), c[24:] / c[:-24] - 1]
    ii = np.where(np.abs(r24) >= 0.05)[0]; yn = -np.sign(r24[ii]).astype(np.int64)
    G4 = hazir[(s, 4)]; a4 = pd.Series(G4.atr.to_numpy(), index=G4.index + 4 * 3600)
    atrd = a4.reindex(idx[ii] + 3600, method="ffill").to_numpy()
    ci, E, X, D, ND = sim_tek(G1.o.to_numpy(), G1.h.to_numpy(), G1.l.to_numpy(), c, G1.atr.to_numpy(), ii, yn, 1, 0.0, 3, 24,
                              np.zeros(len(c), np.bool_), np.zeros(len(c), np.bool_), np.nan_to_num(atrd))
    ok = ci >= 0
    tg = idx[ii[ok] + 1]; tc = idx[np.minimum(ci[ok], len(idx) - 1)] + np.where(ND[ok] == 5, 0, 3600)
    SIG.append(pd.DataFrame({"strat": "TEPKI-24s", "sembol": s, "t_giris": tg, "t_cikis": tc, "yon": yn[ok], "E": E[ok], "X": X[ok],
                             "stop_pct": D[ok] / E[ok], "neden": ND[ok]}))
S = pd.concat(SIG, ignore_index=True)
S = S[S.t_giris < ARALIK].reset_index(drop=True)
S["brut"] = S.yon * (S.X / S.E - 1)
S["fon"] = [-d * fon(s, a, b) for d, s, a, b in zip(S.yon, S.sembol, S.t_giris, S.t_cikis)]
S["mal"] = 2 * YON_MAL + np.where(S.neden.isin([0, 1]), STOP_EK, 0)
S["net"] = S.brut + S.fon - S.mal; S["R"] = S.net / S.stop_pct

# özellikler
P = []
for s, x in S.groupby("sembol"):
    o = OZ[s].reindex(x.t_giris.to_numpy()); x = x.copy()
    for k in ["oyn_yuzdelik", "oyn_degisim", "trend_verim", "hacim24", "likidite"]: x[k] = o[k].to_numpy()
    x["fon3g_y"] = o["fon3g"].to_numpy() * x.yon; x["alici24_y"] = o["alici24"].to_numpy() * x.yon
    x["r24_y"] = o["r24"].to_numpy() * x.yon; x["btc30_y"] = btc30.reindex(x.t_giris.to_numpy()).to_numpy() * x.yon
    P.append(x)
S = pd.concat(P).sort_values("t_giris").reset_index(drop=True)
S = S[np.isfinite(S.R)]
S["ay"] = pd.to_datetime(S.t_giris, unit="s").dt.to_period("M").dt.to_timestamp(); S["hafta"] = S.t_giris // (7 * 86400)


def ridge(egit, test):
    X = egit[OZ_TEMEL].astype(float); mu, sd = X.mean(), X.std().replace(0, 1)
    Xs = ((X - mu) / sd).fillna(0).to_numpy(); Xa = np.c_[np.ones(len(Xs)), Xs]
    Pn = np.eye(Xa.shape[1]) * LAM; Pn[0, 0] = 0
    b = np.linalg.solve(Xa.T @ Xa + Pn, Xa.T @ egit.R.to_numpy())
    Xt = ((test[OZ_TEMEL].astype(float) - mu) / sd).fillna(0).to_numpy()
    return np.c_[np.ones(len(Xt)), Xt] @ b


S["tahmin"] = np.nan; S["tahmin_donuk"] = np.nan
DONUK = pd.Timestamp("2025-01-01").value // 10**9
for ad, x in S.groupby("strat"):
    for ay in pd.date_range("2023-07-01", "2026-11-01", freq="MS"):
        egit = x[x.t_cikis < ay.value // 10**9]; test = x[x.ay == ay]
        if len(test) and len(egit) >= 200: S.loc[test.index, "tahmin"] = ridge(egit, test)
    test = x[x.t_giris >= DONUK]; egit = x[x.t_cikis < DONUK]
    S.loc[test.index, "tahmin_donuk"] = ridge(egit, test)
W = S[S.tahmin.notna()].copy(); W["al"] = W.tahmin > 0
out = [f"K-REJİM-1b: bağımsız sinyal sayısı (2023-07 – 2026-11, tahminli) {len(W):,}; adaylara göre: " +
       ", ".join(f"{k} {v:,}" for k, v in W.strat.value_counts().items())]
out.append(f"Tepki adayı gerçek stopla: R < −1 oranı %{(W[W.strat=='TEPKI-24s'].R < -1.05).mean()*100:.1f}, en kötü R {W[W.strat=='TEPKI-24s'].R.min():.2f} (boşluk + maliyet)")

out.append("\nSinyal düzeyi (her sinyal bağımsız; portföy kısıtı yok): tümü / seçilen / atlanan ortalama R")
for ad, x in W.groupby("strat"):
    out.append(f"  {ad}: n {len(x):,}, seçilen %{x.al.mean()*100:.0f} | {x.R.mean():+.3f} / {x.R[x.al].mean():+.3f} / {x.R[~x.al].mean():+.3f}")
out.append(f"  hepsi: {W.R.mean():+.3f} / {W.R[W.al].mean():+.3f} / {W.R[~W.al].mean():+.3f}")

# ---------- portföy ----------
CL = {s: (SER[s].index.to_numpy(), SER[s].kapanis.astype(float).to_numpy()) for s in SER}
SAAT = np.arange(pd.Timestamp("2023-07-01").value // 10**9, ARALIK + 86400 * 30, 3600)


def portfoy(x, mal_kat=1.0, mtm=True, maruziyet=False):
    x = x.sort_values(["t_giris", "strat"])
    net = (x.brut + x.fon - x.mal * mal_kat).to_numpy()
    eq = 1000.0; acik = []; an = ar = 0.0; yr = {1: 0.0, -1: 0.0}; sem = set()
    neden = {"alındı": 0, "sembolde açık pozisyon": 0, "toplam risk %5": 0, "yön riski %3": 0, "nominal 3×": 0}
    al = []
    for j, (tg, tc, sp, s, d, stt) in enumerate(zip(x.t_giris.to_numpy(), x.t_cikis.to_numpy(), x.stop_pct.to_numpy(), x.sembol.to_numpy(), x.yon.to_numpy(), x.strat.to_numpy())):
        while acik and acik[0][0] <= tg:
            c_, nom, rk, nt, ss, dd = heapq.heappop(acik); eq += nom * nt; an -= nom; ar -= rk; yr[dd] -= rk; sem.discard(ss)
        if s in sem: neden["sembolde açık pozisyon"] += 1; continue
        rk = 0.01 * eq
        if ar + rk > 0.05 * eq + 1e-9: neden["toplam risk %5"] += 1; continue
        if yr[d] + rk > 0.03 * eq + 1e-9: neden["yön riski %3"] += 1; continue
        nom = rk / sp
        if nom > 3 * eq - an:
            nom = 3 * eq - an; rk = nom * sp
            if nom <= 0.1 * rk / sp: neden["nominal 3×"] += 1; continue
        heapq.heappush(acik, (tc, nom, rk, net[j], s, d)); an += nom; ar += rk; yr[d] += rk; sem.add(s)
        neden["alındı"] += 1; al.append((j, tg, tc, s, d, nom, eq, net[j], stt))
    while acik:
        c_, nom, rk, nt, ss, dd = heapq.heappop(acik); eq += nom * nt
    A = pd.DataFrame(al, columns=["j", "tg", "tc", "sembol", "yon", "nom", "eq0", "net", "strat"])
    A["f"] = A.nom * A.net / A.eq0
    sonuc = {"son": eq, "neden": neden, "islem": A}
    if mtm:
        gercek = np.zeros(len(SAAT)); acikd = np.zeros(len(SAAT)); mar = np.zeros(len(SAAT))
        for r in A.itertuples():
            ti, cc = CL[r.sembol]
            i0 = np.searchsorted(SAAT, r.tc); gercek[i0:] += r.nom * r.net
            a, b = np.searchsorted(ti, r.tg), np.searchsorted(ti, r.tc)
            if b > a:
                E0 = x.E.iloc[int(r.j)]
                u = r.nom * (r.yon * (cc[a:b] / E0 - 1) - YON_MAL * mal_kat)
                k = np.searchsorted(SAAT, ti[a:b] + 3600); m = k < len(SAAT)
                np.add.at(acikd, k[m], u[m]); np.add.at(mar, k[m], r.yon * r.nom)
        e = 1000 + gercek + acikd
        sonuc["mtm"] = pd.Series(e, index=pd.to_datetime(SAAT, unit="s")); sonuc["maruziyet"] = pd.Series(mar, index=sonuc["mtm"].index)
    return sonuc


def ozet(ad, r):
    e = r["mtm"]; e = e[e.index < pd.Timestamp("2026-12-01")]
    dd = (e / e.cummax() - 1).min(); A = r["islem"]
    yil = (e.index[-1] - e.index[0]).days / 365.25
    return (f"{ad}: alınan işlem {len(A):,}, 1.000 $ → {e.iloc[-1]:,.0f} $ (yıllık %{((e.iloc[-1]/1000)**(1/yil)-1)*100:+.1f}), "
            f"MTM max düşüş %{dd*100:.0f}, alınan işlem ort net %{A.net.mean()*100:+.3f}")


SEC = W[W.al]
R0 = portfoy(W); R1 = portfoy(SEC)
out.append("\nPortföy 1b (sembol başına tek pozisyon, toplam risk ≤ %5, yön riski ≤ %3, nominal ≤ 3×; MTM):")
for ad, r, x in (("filtresiz", R0, W), ("seçilen", R1, SEC)):
    out.append("  " + ozet(ad, r)); out.append(f"    sinyal {len(x):,} → " + ", ".join(f"{k} {v:,}" for k, v in r["neden"].items()))
A1 = R1["islem"]
out.append(f"  seçilen portföyde alınan işlemler: isabet %{(A1.net > 0).mean()*100:.0f}, ort net %{A1.net.mean()*100:+.3f}, "
           f"long {int((A1.yon>0).sum())} / short {int((A1.yon<0).sum())}; strateji dağılımı: " +
           ", ".join(f"{k} {v}" for k, v in A1.strat.value_counts().items()))

e = R1["mtm"][R1["mtm"].index < pd.Timestamp("2026-12-01")]
yg = e.resample("YE").last(); yg = yg / pd.concat([pd.Series([1000.0]), yg.iloc[:-1]]).values - 1
out.append("  seçilen yıllık getiri: " + " ".join(f"{i.year}: %{v*100:+.1f}" for i, v in yg.items()))
ag = e.resample("ME").last(); ag = ag / pd.concat([pd.Series([1000.0]), ag.iloc[:-1]]).values - 1
out.append(f"  aylık: pozitif ay {int((ag>0).sum())}/{len(ag)}, medyan %{ag.median()*100:+.1f}, en kötü %{ag.min()*100:.1f}, en iyi %{ag.max()*100:+.1f}")
ag.to_csv(f"{OUT}/secilen_aylik.csv")
e0 = R0["mtm"][R0["mtm"].index < pd.Timestamp("2026-12-01")]
ag0 = e0.resample("ME").last(); ag0 = ag0 / pd.concat([pd.Series([1000.0]), ag0.iloc[:-1]]).values - 1
yg0 = e0.resample("YE").last(); yg0 = yg0 / pd.concat([pd.Series([1000.0]), yg0.iloc[:-1]]).values - 1
out.append("  filtresiz yıllık: " + " ".join(f"{i.year}: %{v*100:+.1f}" for i, v in yg0.items()) + f"; pozitif ay {int((ag0>0).sum())}/{len(ag0)}")

lg = np.log1p(A1.f.to_numpy()); cc = np.r_[0, np.cumsum(lg)]
for N in (10, 100, 1000):
    if len(lg) >= N:
        w = 1000 * np.exp(cc[N:] - cc[:-N])
        out.append(f"  {N} alınan işlem pencereleri ({len(w):,}): medyan {np.median(w):,.0f} $, %5 {np.percentile(w,5):,.0f}, %95 {np.percentile(w,95):,.0f}, zarar olasılığı %{(w<1000).mean()*100:.0f}")
for k in (0.5, 1.5, 2.0):
    r = portfoy(SEC, mal_kat=k); ee = r["mtm"][r["mtm"].index < pd.Timestamp("2026-12-01")]
    r0 = portfoy(W, mal_kat=k); e00 = r0["mtm"][r0["mtm"].index < pd.Timestamp("2026-12-01")]
    out.append(f"  maliyet ×{k}: seçilen {ee.iloc[-1]:,.0f} $ (düşüş %{(ee/ee.cummax()-1).min()*100:.0f}) | filtresiz {e00.iloc[-1]:,.0f} $")

# ---------- karşılaştırmalar ----------
out.append("\nKarşılaştırmalar (aynı portföy kuralı):")
son_rs, R_rs = [], []
sayi = W.groupby(["strat", "ay"]).al.sum()
for b in range(int(os.environ.get("REJIM_TEKRAR", 500))):  # ön kayıt: 500 (ilk çalıştırmada yanlışlıkla 200)
    secim = []
    for (ad, ay), x in W.groupby(["strat", "ay"]):
        n = int(sayi.loc[(ad, ay)])
        if n: secim.append(rng.choice(x.index.to_numpy(), n, replace=False))
    X = W.loc[np.concatenate(secim)]
    r = portfoy(X, mtm=False); son_rs.append(r["son"]); R_rs.append(X.R.mean())
son_rs = np.array(son_rs)
out.append(f"  (a) rastgele aynı sayı ({len(son_rs)} tekrar): sinyal ort R {np.mean(R_rs):+.3f} (seçici {SEC.R.mean():+.3f}); portföy son sermaye medyan {np.median(son_rs):,.0f} $ "
           f"[%5 {np.percentile(son_rs,5):,.0f} – %95 {np.percentile(son_rs,95):,.0f}]; seçici {R1['son']:,.0f} $ → rastgelelerin %{(son_rs >= R1['son']).mean()*100:.1f}'i seçiciye eşit/üstün")
V = W[W.oyn_yuzdelik < 0.5]; rv = portfoy(V); ev = rv["mtm"][rv["mtm"].index < pd.Timestamp("2026-12-01")]
out.append(f"  (b) oynaklık yüzdeliği < 0,5: sinyal {len(V):,}, ort R {V.R.mean():+.3f}; portföy {ev.iloc[-1]:,.0f} $ (düşüş %{(ev/ev.cummax()-1).min()*100:.0f})")
# (c) maruziyet eşleşmeli endeks
idx_r = []
for s in SER:
    ti, cc_ = CL[s]; idx_r.append(pd.Series(np.r_[np.nan, cc_[1:] / cc_[:-1] - 1], index=pd.to_datetime(ti + 3600, unit="s")))
EW = pd.concat(idx_r, axis=1).mean(axis=1).reindex(R1["mtm"].index).fillna(0)
mar = (R1["maruziyet"] / R1["mtm"]).shift(1).fillna(0)
r_e = mar * EW - mar.diff().abs().fillna(0) * YON_MAL
ee = 1000 * (1 + r_e).cumprod(); ee = ee[ee.index < pd.Timestamp("2026-12-01")]
out.append(f"  (c) seçicinin saatlik net yön maruziyeti × 20 coin eşit ağırlıklı endeks: {ee.iloc[-1]:,.0f} $ (düşüş %{(ee/ee.cummax()-1).min()*100:.0f}); "
           f"ortalama net maruziyet {mar.mean():+.2f}×, ortalama brüt {(R1['maruziyet'].abs()/R1['mtm']).mean():.2f}×")
out.append(f"  (d) filtresiz: {e0.iloc[-1]:,.0f} $")

# dondurma etkisi
Z = W[W.t_giris >= DONUK]
out.append(f"\nDondurma etkisi (2025-01 – 2026-11): aylık yeniden eğitim seçilen R {Z.R[Z.tahmin > 0].mean():+.3f} (n {(Z.tahmin>0).sum():,}) | "
           f"2024 sonunda dondurulmuş seçilen R {Z.R[Z.tahmin_donuk > 0].mean():+.3f} (n {(Z.tahmin_donuk>0).sum():,}) | tümü {Z.R.mean():+.3f}; "
           f"iki modelin karar uyumu %{((Z.tahmin>0)==(Z.tahmin_donuk>0)).mean()*100:.0f}")
print("\n".join(out)); open(f"{OUT}/rapor.txt", "w").write("\n".join(out))
W.to_parquet(f"{OUT}/sinyaller.parquet", index=False); R1["islem"].to_csv(f"{OUT}/portfoy_secilen_islemler.csv", index=False)

# canlı uyarı v2 için model (bağımsız sinyallerle, tüm 2022-01 – 2026-11; walk-forward testinde kullanılmaz)
import json
M = {"surum": "1b", "olusturma": "2026-12-05", "ozellikler": OZ_TEMEL, "lam": LAM,
     "not": "K-REJİM-1b; vadeli verisiyle eğitildi, canlı v2 de vadeli veri kullanır. Aylık yeniden eğitim elle/otonom turla yapılır; tarih alanına bakın.",
     "aday": {}}
for ad, x in S.groupby("strat"):
    X = x[OZ_TEMEL].astype(float); mu, sd = X.mean(), X.std().replace(0, 1)
    Xs = ((X - mu) / sd).fillna(0).to_numpy(); Xa = np.c_[np.ones(len(Xs)), Xs]; Pn = np.eye(Xa.shape[1]) * LAM; Pn[0, 0] = 0
    b = np.linalg.solve(Xa.T @ Xa + Pn, Xa.T @ x.R.to_numpy())
    wx = W[W.strat == ad]
    M["aday"][ad] = {"mu": mu.round(8).tolist(), "sd": sd.round(8).tolist(), "b": np.round(b, 6).tolist(), "egitim_n": int(len(x)),
                     "gecmis": {"tum_R": round(float(wx.R.mean()), 3), "secilen_R": round(float(wx.R[wx.al].mean()), 3),
                                "atlanan_R": round(float(wx.R[~wx.al].mean()), 3), "secilen_isabet": round(float((wx.net[wx.al] > 0).mean()), 3)}}
json.dump(M, open("/home/claude/repo/config/rejim_model_v2.json", "w"), ensure_ascii=False, indent=1)

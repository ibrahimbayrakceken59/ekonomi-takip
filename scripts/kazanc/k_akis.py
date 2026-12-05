"""K-AKIS-1 (ön kayıt: docs/on_kayit_akis_2026_12.md). Yöntem 1–15 + K1–K5; yöntem 16 defter verisi gelince (--defter <parquet>).
Girdi: /tmp/tk/kripto + /tmp/ek (1 s perp, fonlama), /tmp/tr/trend (metrik). Çıktı: /tmp/akis/{rapor.txt, olaylar.parquet}"""
import os, sys, glob, numpy as np, pandas as pd
from scipy import stats

OUT = "/tmp/akis"; os.makedirs(OUT, exist_ok=True)
IS_SON = pd.Timestamp("2025-01-01").value // 10**9; OOS_SON = pd.Timestamp("2026-12-01").value // 10**9
MAL = 0.0016
p = pd.concat([pd.read_parquet(f"{k}/perp_1h.parquet") for k in ("/tmp/tk/kripto", "/tmp/ek")])
t = p.acilis_zamani.astype("int64").to_numpy(); p["t"] = np.where(t > 1e14, t // 10**6, t // 1000) // 3600 * 3600
f = pd.concat([pd.read_parquet(f"{k}/funding.parquet") for k in ("/tmp/tk/kripto", "/tmp/ek")])
t = f.calc_time.astype("int64").to_numpy(); f["t"] = np.where(t > 1e14, t // 10**6, t // 1000); f = f.sort_values("t")
OI = {os.path.basename(x)[7:-8]: pd.read_parquet(x, columns=["t", "sum_open_interest"]).drop_duplicates("t").set_index("t").sort_index()["sum_open_interest"].astype(float)
      for x in glob.glob("/tmp/tr/trend/metrik_*.parquet")}


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def roll_q(x, n, q):
    return pd.Series(x).rolling(n, min_periods=n // 2).quantile(q).shift(1).to_numpy()


def dort_saat(g):
    k = g.copy(); k["b"] = k.index // 14400 * 14400
    r = k.groupby("b").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), n=("o", "size"))
    return r[r.n == 4]


def isaret_1s(g, s):
    """Her yöntem için (long, short) olay dizileri: mum KAPANIŞ zamanı = g.index + 3600 hizasında, uzunluk len(g)."""
    o, h, l, c, v, bv = (g[k].to_numpy() for k in ("o", "h", "l", "c", "v", "bv"))
    n = len(c); A = atr(h, l, c); vort = pd.Series(v).rolling(48).mean().shift(1).to_numpy()
    pay = np.where(v > 0, bv / np.where(v > 0, v, 1), 0.5)
    ph = pd.Series(h).rolling(72).max().shift(1).to_numpy(); pl = pd.Series(l).rolling(72).min().shift(1).to_numpy()
    E = {}
    E["1_supurme"] = ((l < pl) & (c > pl), (h > ph) & (c < ph))
    bL, bS = c > ph, c < pl
    E["2_kirilim"] = (bL, bS)
    fL = np.zeros(n, bool); fS = np.zeros(n, bool); rL = np.zeros(n, bool); rS = np.zeros(n, bool)
    for i in np.where(bL)[0]:
        L = ph[i]
        for j in range(i + 1, min(i + 4, n)):
            if c[j] < L: fS[j] = True; break
        for j in range(i + 1, min(i + 13, n)):
            if l[j] <= L and c[j] > L: rL[j] = True; break
    for i in np.where(bS)[0]:
        L = pl[i]
        for j in range(i + 1, min(i + 4, n)):
            if c[j] > L: fL[j] = True; break
        for j in range(i + 1, min(i + 13, n)):
            if h[j] >= L and c[j] < L: rS[j] = True; break
    E["3_sahte_kirilim"] = (fL, fS); E["4_yeniden_test"] = (rL, rS)
    d = 2 * bv - v
    dr4 = pd.Series(d).rolling(4).sum().to_numpy() / pd.Series(v).rolling(4).sum().replace(0, np.nan).to_numpy()
    E["5_akis_devam"] = (dr4 > roll_q(dr4, 720, 0.95), dr4 < roll_q(dr4, 720, 0.05))
    cvd = pd.Series(d).rolling(24).sum().to_numpy(); cvd_o = np.r_[np.full(24, np.nan), cvd[:-24]]
    yt = c > pd.Series(c).rolling(23).max().shift(1).to_numpy(); yd = c < pd.Series(c).rolling(23).min().shift(1).to_numpy()
    E["6_cvd_uyumsuz"] = (yd & (cvd > cvd_o), yt & (cvd < cvd_o))
    ar = h - l; orta = (h + l) / 2
    E["7_emilim"] = ((v > 2 * vort) & (pay < 0.40) & (ar < 0.5 * A) & (c > orta), (v > 2 * vort) & (pay > 0.60) & (ar < 0.5 * A) & (c < orta))
    ex = (ar > 2.5 * A) & (v > 3 * vort)
    E["8_tukenme"] = (ex & (c < o), ex & (c > o))
    # FVG
    gL = np.zeros(n, bool); gS = np.zeros(n, bool)
    for i in np.where(l[2:] > h[:-2])[0] + 2:
        alt = h[i - 2]
        for j in range(i + 1, min(i + 25, n)):
            if l[j] <= alt: gL[j] = True; break
    for i in np.where(h[2:] < l[:-2])[0] + 2:
        ust = l[i - 2]
        for j in range(i + 1, min(i + 25, n)):
            if h[j] >= ust: gS[j] = True; break
    E["10_fvg_test"] = (gL, gS)
    # VWAP
    gun = g.index.to_numpy() // 86400; tp = (h + l + c) / 3
    df = pd.DataFrame({"g": gun, "pv": tp * v, "v": v})
    vw = df.groupby("g").pv.cumsum().to_numpy() / df.groupby("g").v.cumsum().replace(0, np.nan).to_numpy()
    z = (c - vw) / A
    E["12_vwap"] = (z < -2, z > 2)
    # POC (önceki 168 mum, günlük güncellenir)
    poc = np.full(n, np.nan)
    for i in range(168, n, 24):
        hh, ll, tt, vv = h[i - 168:i], l[i - 168:i], tp[i - 168:i], v[i - 168:i]
        kenar = np.linspace(ll.min(), hh.max(), 51)
        k = np.clip(np.searchsorted(kenar, tt) - 1, 0, 49); prof = np.bincount(k, weights=vv, minlength=50)
        poc[i:i + 24] = (kenar[prof.argmax()] + kenar[prof.argmax() + 1]) / 2
    uz = (c - poc) / A
    E["13_poc"] = (uz < -3, uz > 3)
    # OI ve fonlama
    kap = g.index.to_numpy() + 3600
    fs = f[f.sembol == s].drop_duplicates("t").set_index("t").last_funding_rate
    fon3 = fs.rolling(9).mean().reindex(kap, method="ffill").to_numpy() if len(fs) else np.full(n, np.nan)
    f90, f10, f80, f20 = (roll_q(fon3, 8760, q) for q in (0.9, 0.1, 0.8, 0.2))
    r1 = np.r_[np.nan, np.diff(np.log(c))]; sig = pd.Series(r1).rolling(720).std().shift(1).to_numpy()
    r24 = np.r_[np.full(24, np.nan), c[24:] / c[:-24] - 1]
    if s in OI:
        oi = OI[s].reindex(kap - 300, method="ffill").to_numpy()
        doi1 = oi / np.r_[np.nan, oi[:-1]] - 1; oi24 = oi / np.r_[np.full(24, np.nan), oi[:-24]] - 1
        liq = (np.abs(r1) > 3 * sig) & (doi1 < -0.02)
        E["14_tasfiye_vekili"] = (liq & (r1 < 0), liq & (r1 > 0))
        E["15_kaldirac"] = ((r24 < 0) & (oi24 > 0.05) & (fon3 < f10), (r24 > 0) & (oi24 > 0.05) & (fon3 > f90))
        E["K2_kirilim_akis_oi"] = (bL & (dr4 > 0.1) & (oi24 > 0), bS & (dr4 < -0.1) & (oi24 > 0))
        E["K3_tasfiye_kalabalik"] = (liq & (r1 < 0) & (fon3 >= f80), liq & (r1 > 0) & (fon3 <= f20))
    E["K1_supurme_emilim"] = (E["1_supurme"][0] & E["7_emilim"][0], E["1_supurme"][1] & E["7_emilim"][1])
    son4 = lambda x: pd.Series(x.astype(float)).rolling(4, min_periods=1).max().to_numpy() > 0
    E["K5_vwap_tukenme"] = (E["12_vwap"][0] & son4(E["8_tukenme"][0]), E["12_vwap"][1] & son4(E["8_tukenme"][1]))
    return E, {"cvdL": E["6_cvd_uyumsuz"][0], "cvdS": E["6_cvd_uyumsuz"][1]}


def isaret_4s(g):
    """CHoCH ve emir bloğu (4 s), olay zamanları = 4 s mum kapanışı."""
    G = dort_saat(g); o, h, l, c = (G[k].to_numpy() for k in "ohlc"); n = len(c); A = atr(h, l, c)
    tepe, dip = [], []; chL = np.zeros(n, bool); chS = np.zeros(n, bool)
    for i in range(4, n):
        k = i - 2  # 5 mumluk fraktal k, i'de onaylanır
        if h[k] == h[k - 2:k + 3].max(): tepe.append(h[k])
        if l[k] == l[k - 2:k + 3].min(): dip.append(l[k])
        if len(tepe) >= 2 and len(dip) >= 2:
            if tepe[-1] < tepe[-2] and dip[-1] < dip[-2] and c[i] > tepe[-1] and c[i - 1] <= tepe[-1]: chL[i] = True
            if tepe[-1] > tepe[-2] and dip[-1] > dip[-2] and c[i] < dip[-1] and c[i - 1] >= dip[-1]: chS[i] = True
    obL = np.zeros(n, bool); obS = np.zeros(n, bool)
    for k in range(5, n):
        if (h[k] - l[k]) > 2 * A[k - 1] and c[k] > o[k]:
            j = [q for q in range(k - 1, k - 6, -1) if c[q] < o[q]]
            if j:
                ust = h[j[0]]
                for q in range(k + 1, min(k + 31, n)):
                    if l[q] <= ust: obL[q] = True; break
        if (h[k] - l[k]) > 2 * A[k - 1] and c[k] < o[k]:
            j = [q for q in range(k - 1, k - 6, -1) if c[q] > o[q]]
            if j:
                alt = l[j[0]]
                for q in range(k + 1, min(k + 31, n)):
                    if h[q] >= alt: obS[q] = True; break
    kap = G.index.to_numpy() + 14400
    return {"9_choch": (kap[chL], kap[chS]), "11_emir_blogu": (kap[obL], kap[obS])}


FS = {s: (g.t.to_numpy(), np.r_[0, np.cumsum(g.last_funding_rate.to_numpy())]) for s, g in f.groupby("sembol")}


def olaylar(s, g, zaman_L, zaman_S, ad, H):
    """zaman: olay mumu kapanış zamanları; giriş o zamandaki açılış (sonraki mum), çıkış H saat sonra açılış. Çakışmasız."""
    idx = g.index.to_numpy(); o = g.o.to_numpy(); pos = {t_: i for i, t_ in enumerate(idx)}
    ev = sorted([(t_, 1) for t_ in zaman_L] + [(t_, -1) for t_ in zaman_S])
    out, serbest = [], -1
    ft, fc = FS.get(s, (np.array([0]), np.array([0.0, 0.0])))
    for t_, d in ev:
        if t_ < serbest or t_ not in pos: continue
        i = pos[t_]; j = i + H
        if j >= len(o): continue
        E_, X = o[i], o[j]
        fon = fc[np.searchsorted(ft, idx[j])] - fc[np.searchsorted(ft, t_)]
        out.append((ad, s, H, t_, d, d * (X / E_ - 1) - MAL - d * fon))
        serbest = t_ + H * 3600
    return out


TUM = []
for s, g in p.groupby("sembol"):
    g = g.drop_duplicates("t").set_index("t").sort_index()
    g = g.rename(columns={"acilis": "o", "yuksek": "h", "dusuk": "l", "kapanis": "c", "hacim": "v", "alici_hacim": "bv"})[["o", "h", "l", "c", "v", "bv"]].astype(float)
    g = g[g.index < OOS_SON + 30 * 86400]
    E, ek = isaret_1s(g, s); E4 = isaret_4s(g)
    kap = g.index.to_numpy() + 3600
    # K4: CHoCH + son 24 mumda aynı yönde CVD uyumsuzluğu
    cvdL = pd.Series(ek["cvdL"].astype(float), index=kap).rolling(24, min_periods=1).max()
    cvdS = pd.Series(ek["cvdS"].astype(float), index=kap).rolling(24, min_periods=1).max()
    k4L = [t_ for t_ in E4["9_choch"][0] if cvdL.get(t_, 0) > 0]; k4S = [t_ for t_ in E4["9_choch"][1] if cvdS.get(t_, 0) > 0]
    for H in (4, 24):
        for ad, (L, S_) in E.items():
            TUM += olaylar(s, g, kap[np.nan_to_num(L).astype(bool)], kap[np.nan_to_num(S_).astype(bool)], ad, H)
        for ad, (L, S_) in E4.items():
            TUM += olaylar(s, g, L, S_, ad, H)
        TUM += olaylar(s, g, k4L, k4S, "K4_choch_cvd", H)
    print(s, len(TUM), flush=True)

if "--defter" in sys.argv:  # yöntem 16
    Dd = pd.read_parquet(sys.argv[sys.argv.index("--defter") + 1])
    for s, x in Dd.groupby("sembol"):
        g = p[p.sembol == s].drop_duplicates("t").set_index("t").sort_index().rename(columns={"acilis": "o"})[["o"]].astype(float)
        im = x.set_index("t").imb_son.sort_index()
        q95 = im.rolling(720, min_periods=360).quantile(0.95).shift(1); q05 = im.rolling(720, min_periods=360).quantile(0.05).shift(1)
        kapL = (im.index[(im > q95).to_numpy()] + 3600).to_numpy(); kapS = (im.index[(im < q05).to_numpy()] + 3600).to_numpy()
        for H in (1, 4):
            TUM += olaylar(s, g, kapL, kapS, "16_defter_dengesizlik", H)

T = pd.DataFrame(TUM, columns=["yontem", "sembol", "H", "t", "yon", "net"])
T = T[T.t < OOS_SON]; T["donem"] = np.where(T.t < IS_SON, "IS", "OOS"); T["gun"] = T.t // 86400
T.to_parquet(f"{OUT}/olaylar.parquet", index=False)
satir = []
for (ad, H), x in T.groupby(["yontem", "H"]):
    r = {"yontem": ad, "H": H}
    for d in ("IS", "OOS"):
        y = x[x.donem == d]; gn = y.groupby("gun").net.mean()
        r[f"n_{d}"] = len(y); r[f"net_bp_{d}"] = y.net.mean() * 1e4 if len(y) else np.nan
        r[f"isabet_{d}"] = (y.net > 0).mean() if len(y) else np.nan
        tt = gn.mean() / (gn.std() / np.sqrt(len(gn))) if len(gn) > 2 else np.nan
        r[f"t_{d}"] = tt; r[f"p_{d}"] = 1 - stats.t.cdf(tt, len(gn) - 1) if len(gn) > 2 else np.nan
    satir.append(r)
R = pd.DataFrame(satir)
pv = R.p_OOS.fillna(1).to_numpy(); m = len(pv); sira = np.argsort(pv); bh = np.zeros(m, bool)
k = np.where(pv[sira] <= 0.05 * np.arange(1, m + 1) / m)[0]
if len(k): bh[sira[:k.max() + 1]] = True
R["BH_OOS"] = bh; R["ADAY"] = bh & (R.net_bp_IS > 0)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 100)
rapor = f"K-AKIS-1: olay {len(T):,}; test {m}; BH geçen {int(bh.sum())}; aday {int(R.ADAY.sum())}\n" + R.round(3).sort_values(["yontem", "H"]).to_string(index=False)
print(rapor); open(f"{OUT}/rapor.txt", "w").write(rapor); R.to_csv(f"{OUT}/ozet.csv", index=False)

"""K-TREND-3 motoru (ön kayıt: docs/on_kayit_trend_2026_12.md). Mevcut 1 s perp + fonlama (+ metrik, + bekletme) verisiyle
152 stratejinin işlem listesi, portföy sermaye simülasyonu ve çoklu test.
Kullanım: python scripts/kazanc/k_trend3.py <kripto klasörü> [<bekletme klasörü>] [<metrik klasörü>] [--iyimser]
Çıktı: /tmp/trend3/{ozet.csv, islemler.parquet, rapor.txt}"""
import os, sys, numpy as np, pandas as pd
from numba import njit

KL = sys.argv[1]
BK = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != "-" else None
MT = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "-" else None
IYIMSER = "--iyimser" in sys.argv
OUT = "/tmp/trend3" + ("_iyimser" if IYIMSER else ""); os.makedirs(OUT, exist_ok=True)
YON_MAL = 0.0008; STOP_EK = 0.0005
IS_SON = pd.Timestamp("2025-01-01").value // 10**9
OOS1_SON = pd.Timestamp("2026-07-01").value // 10**9


def oku(kl):
    p = pd.read_parquet(f"{kl}/perp_1h.parquet", columns=["acilis_zamani", "acilis", "yuksek", "dusuk", "kapanis", "hacim", "alici_hacim", "sembol"])
    f = pd.read_parquet(f"{kl}/funding.parquet")
    return p, f


p, f = oku(KL)
if BK and os.path.exists(f"{BK}/perp_1h.parquet"):
    p2, f2 = oku(BK); p = pd.concat([p, p2]); f = pd.concat([f, f2])
t = p["acilis_zamani"].astype("int64").to_numpy(); p["t"] = np.where(t > 1e14, t // 10**6, t // 1000) // 3600 * 3600
t = f["calc_time"].astype("int64").to_numpy(); f["t"] = np.where(t > 1e14, t // 10**6, t // 1000)
f = f.sort_values("t")


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().to_numpy()


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def zaman_dilimi(g, saat):
    if saat == 1: return g
    k = g.copy(); k["b"] = k.index // (saat * 3600) * (saat * 3600)
    r = k.groupby("b").agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), bv=("bv", "sum"), n=("o", "size"))
    return r[r["n"] == saat].drop(columns="n")


# BTC rejim serileri (giriş anında bilinen)
VERI = {}
for s, g in p.groupby("sembol"):
    g = g.drop_duplicates("t").set_index("t").sort_index()
    g = g.rename(columns={"acilis": "o", "yuksek": "h", "dusuk": "l", "kapanis": "c", "hacim": "v", "alici_hacim": "bv"})[["o", "h", "l", "c", "v", "bv"]]
    VERI[s] = g
btc = VERI["BTCUSDT"]
b4 = zaman_dilimi(btc, 4)
btc_trend = pd.Series(np.where(ema(b4.c.to_numpy(), 50) > ema(b4.c.to_numpy(), 200), 1, -1), index=b4.index + 4 * 3600)  # mum kapanışında bilinir
gun = btc.c[btc.index % 86400 == 0]
btc_r30 = (gun / gun.shift(30) - 1); btc_r30.index = btc_r30.index  # gün açılışında bilinen
lr = np.log(btc.c).diff()
vol30 = lr.rolling(24 * 30).std(); vol_med = vol30.rolling(24 * 365, min_periods=24 * 90).median()

OI = None
if MT and os.path.exists(MT):
    import glob
    OI = {}
    for fp in glob.glob(os.path.join(MT, "metrik_*.parquet")):
        m = pd.read_parquet(fp, columns=["t", "sum_open_interest"])
        OI[os.path.basename(fp)[7:-8]] = m.drop_duplicates("t").set_index("t").sort_index()["sum_open_interest"].astype(float)


@njit(cache=True)
def sim(o, h, l, c, at, sL, sS, tbL, tbS, stop_tip, fix, cikis, R, maxh, iyimser):
    n = len(o); res = []
    i = 0
    while i < n - 2:
        d0 = 1 if sL[i] else (-1 if sS[i] else 0)
        if d0 == 0 or np.isnan(at[i]):
            i += 1; continue
        E = o[i + 1]
        dist = fix * E if stop_tip == 0 else 2.0 * at[i]
        if dist <= 0:
            i += 1; continue
        st = E - d0 * dist; tp = E + d0 * R * dist
        uc = E
        k = i + 1; X = np.nan; neden = -1
        while k < n:
            if k > i + 1 and ((d0 == 1 and o[k] <= st) or (d0 == -1 and o[k] >= st)):
                X = o[k]; neden = 1; break
            stop_vur = (d0 == 1 and l[k] <= st) or (d0 == -1 and h[k] >= st)
            tp_vur = cikis == 0 and ((d0 == 1 and h[k] >= tp) or (d0 == -1 and l[k] <= tp))
            if stop_vur and tp_vur:
                if iyimser:
                    X = tp; neden = 2
                else:
                    X = st; neden = 0
                break
            if stop_vur:
                X = st; neden = 0; break
            if tp_vur:
                X = tp; neden = 2; break
            if cikis == 1:  # hareketli stop
                if d0 == 1:
                    uc = max(uc, h[k]); st = max(st, uc - 3.0 * at[k])
                else:
                    uc = min(uc, l[k]); st = min(st, uc + 3.0 * at[k])
            if cikis == 2 and ((d0 == 1 and tbL[k]) or (d0 == -1 and tbS[k])) and k + 1 < n:
                X = o[k + 1]; neden = 4; k += 1; break
            if cikis == 0 and k - i >= maxh and k + 1 < n:
                X = o[k + 1]; neden = 5; k += 1; break
            k += 1
        if neden < 0: break
        res.append((i, k, d0, E, X, dist, neden))
        i = k
    return res


def isaretler(g, giris, N):
    o, h, l, c = (g[x].to_numpy() for x in "ohlc")
    if giris in ("D20", "D55"):
        hh = pd.Series(h).rolling(N).max().shift(1).to_numpy(); ll = pd.Series(l).rolling(N).min().shift(1).to_numpy()
        m = N // 2
        hh2 = pd.Series(h).rolling(m).max().shift(1).to_numpy(); ll2 = pd.Series(l).rolling(m).min().shift(1).to_numpy()
        return c > hh, c < ll, c < ll2, c > hh2
    if giris == "EMAX":
        a, b = ema(c, 12), ema(c, 48)
        up = a > b; upp = np.r_[False, up[:-1]]; dn = a < b; dnp = np.r_[False, dn[:-1]]
        return up & ~upp, dn & ~dnp, dn, up
    if giris == "PB":
        e20, e50 = ema(c, 20), ema(c, 50)
        return ((e20 > e50) & (c > e50) & (l <= e20) & (c > e20), (e20 < e50) & (c < e50) & (h >= e20) & (c < e20), c < e50, c > e50)


GIRIS = [(g, tf) for tf in (1, 4) for g in ("D20", "D55", "EMAX", "PB")]
CIKIS = [("R1", 0, 1.0), ("R1.5", 0, 1.5), ("R2", 0, 2.0), ("R3", 0, 3.0), ("R4", 0, 4.0), ("TR", 1, 0.0), ("TB", 2, 0.0)]
STRAT = [(g, tf, st, cad, ck, R, "-") for (g, tf) in GIRIS for st in ("F", "A") for (cad, ck, R) in CIKIS]
STRAT += [(g, tf, "A", "TR", 1, 0.0, fl) for (g, tf) in GIRIS for fl in ("V", "FU", "TK", "BT", "OI")]
FS = {s: (g["t"].to_numpy(), g["last_funding_rate"].to_numpy()) for s, g in f.groupby("sembol")}


def fon_kesik(s, t0, t1):
    ft, fr = FS[s]; c = np.r_[0, np.cumsum(fr)]
    a = np.searchsorted(ft, t0); b = np.searchsorted(ft, t1)
    return c[b] - c[a]


hazir = {}
for s, g in VERI.items():
    for tf in (1, 4):
        G = zaman_dilimi(g, tf).copy()
        G["atr"] = atr(G.h.to_numpy(), G.l.to_numpy(), G.c.to_numpy())
        G["kapanis_t"] = G.index + tf * 3600
        ft, fr = FS.get(s, (np.array([0]), np.array([0.0])))
        j = np.searchsorted(ft, G["kapanis_t"].to_numpy(), side="right") - 1
        G["fon_son"] = np.where(j >= 0, fr[np.clip(j, 0, None)], np.nan)
        G["vort"] = G.v.rolling(20).mean().shift(1)
        G["btc_tr"] = btc_trend.reindex(G["kapanis_t"].to_numpy(), method="ffill").to_numpy()
        if OI is not None and s in OI:
            oi = OI[s]; tk = G["kapanis_t"].to_numpy()
            a = oi.reindex(tk, method="ffill").to_numpy(); b = oi.reindex(tk - 86400, method="ffill").to_numpy()
            G["oi24"] = a / b - 1
        else:
            G["oi24"] = np.nan
        hazir[(s, tf)] = G

TUM = []
for si, (g, tf, st, cad, ck, R, fl) in enumerate(STRAT):
    ad = f"{g}-{tf}s-{st}-{cad}" + (f"+{fl}" if fl != "-" else "")
    for s in VERI:
        if fl == "OI" and (OI is None or s not in OI): continue
        G = hazir[(s, tf)]
        N = 20 if g == "D20" else 55
        sL, sS, tbL, tbS = isaretler(G, g, N)
        if fl == "V":
            k = (G.v > 1.5 * G.vort).to_numpy(); sL, sS = sL & k, sS & k
        elif fl == "FU":
            sL, sS = sL & (G.fon_son <= 0.0001).to_numpy(), sS & (G.fon_son >= 0.0001).to_numpy()
        elif fl == "TK":
            pay = (G.bv / G.v).to_numpy(); sL, sS = sL & (pay > 0.55), sS & (pay < 0.45)
        elif fl == "BT":
            sL, sS = sL & (G.btc_tr == 1).to_numpy(), sS & (G.btc_tr == -1).to_numpy()
        elif fl == "OI":
            k = (G.oi24 > 0).to_numpy(); sL, sS = sL & k, sS & k
        fix = 0.02 if tf == 1 else 0.04
        r = sim(G.o.to_numpy(), G.h.to_numpy(), G.l.to_numpy(), G.c.to_numpy(), G.atr.to_numpy(), sL, sS,
                np.asarray(tbL, dtype=np.bool_), np.asarray(tbS, dtype=np.bool_), 0 if st == "F" else 1, fix, ck, R, 200, IYIMSER)
        if not r: continue
        a = np.array(r, dtype=float); idx = G.index.to_numpy()
        i0, k1, d0, E, X, dist, nd = a.T
        t_g = idx[(i0 + 1).astype(int)]
        t_c = idx[np.minimum(k1.astype(int), len(idx) - 1)] + np.where(np.isin(nd, (4, 5)), 0, tf * 3600)
        brut = d0 * (X / E - 1)
        fon = np.array([-dd * fon_kesik(s, a_, b_) for dd, a_, b_ in zip(d0, t_g, t_c)])
        net = brut + fon - 2 * YON_MAL - np.where(np.isin(nd, (0, 1)), STOP_EK, 0)
        TUM.append(pd.DataFrame({"strat": ad, "sid": si, "sembol": s, "t_giris": t_g, "t_cikis": t_c, "yon": d0.astype(int),
                                 "stop_pct": dist / E, "net": net, "R": net / (dist / E), "neden": nd.astype(int)}))
    if si % 20 == 0: print(si, ad, flush=True)
T = pd.concat(TUM, ignore_index=True)
T["donem"] = np.where(T.t_giris < IS_SON, "IS", np.where(T.t_giris < OOS1_SON, "OOS1", "OOS2"))
# rejim
gt = (T.t_giris // 86400 * 86400)
T["rejim_trend"] = pd.cut(btc_r30.reindex(gt.to_numpy()).to_numpy(), [-9, -0.10, 0.10, 9], labels=["ayı", "yatay", "boğa"])
vt = vol30.reindex((T.t_giris // 3600 * 3600).to_numpy()).to_numpy(); vm = vol_med.reindex((T.t_giris // 3600 * 3600).to_numpy()).to_numpy()
T["rejim_oyn"] = np.where(np.isnan(vm), "?", np.where(vt > vm, "yüksek", "düşük"))
T.to_parquet(f"{OUT}/islemler.parquet", index=False)
print("işlem", len(T))

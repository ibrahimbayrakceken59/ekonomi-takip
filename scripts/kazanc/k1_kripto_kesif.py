"""K-KRIPTO-1 keşif ailesi (plan: docs/on_kayit_kripto_2026_12.md). Yalnız ≤ 2026-06-30 veri.
python scripts/kazanc/k1_kripto_kesif.py <kripto_dizini> > data/kazanc/k1_kripto_kesif.json"""
import sys, json
import numpy as np, pandas as pd
from scipy.stats import norm

D = sys.argv[1]
SON = pd.Timestamp("2026-07-01")
C_SPOT, C_PERP, KAY = 0.0010, 0.0005, 0.0002
TUR = (C_SPOT + KAY) + (C_PERP + KAY)          # delta-nötr tek yön (iki bacak)
C_LS = C_PERP + KAY                            # perp tek bacak tek yön


def ts(x):
    x = pd.to_numeric(x, errors="coerce"); x = np.where(x > 1e14, x / 1000, x)
    return pd.Series(pd.to_datetime(x, unit="ms"))


def nw_t(x, L):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x)
    if n < 30: return np.nan, n
    u = x - x.mean(); g = (u @ u) / n
    for l in range(1, L + 1): g += 2 * (1 - l / (L + 1)) * (u[l:] @ u[:-l]) / n
    return x.mean() / np.sqrt(g / n), n


def ozet(seri, L, yil_carpan, yon="iki"):
    t, n = nw_t(seri, L); m = float(np.nanmean(seri))
    p = (1 - norm.cdf(t)) if yon == "pozitif" else (norm.cdf(t) if yon == "negatif" else 2 * (1 - norm.cdf(abs(t))))
    sd = float(np.nanstd(seri))
    return {"ort": m, "t": round(float(t), 2), "p": float(p), "n": int(n), "yillik": m * yil_carpan,
            "sharpe": (m / sd * np.sqrt(yil_carpan)) if sd > 0 else None}


F = pd.read_parquet(f"{D}/funding.parquet"); F["t"] = ts(F.calc_time).dt.floor("h").values
F = F[F.t < SON].rename(columns={"last_funding_rate": "f"})[["sembol", "t", "f"]].drop_duplicates(["sembol", "t"])


def mum(ad):
    K = pd.read_parquet(f"{D}/{ad}.parquet"); K["t"] = ts(K.acilis_zamani).values
    for c in ("kapanis", "hacim", "alici_hacim"): K[c] = pd.to_numeric(K[c], errors="coerce")
    K = K[K.t < SON].drop_duplicates(["sembol", "t"])
    return K.pivot(index="t", columns="sembol", values="kapanis"), K.pivot(index="t", columns="sembol", values="hacim"), \
        K.pivot(index="t", columns="sembol", values="alici_hacim")


P, PV, PB = mum("perp_1h"); Sp, _, _ = mum("spot_1h")
idx = pd.date_range(P.index.min(), P.index.max(), freq="h"); P = P.reindex(idx); Sp = Sp.reindex(idx); PV = PV.reindex(idx); PB = PB.reindex(idx)
R = np.log(P).diff()
baz = P / Sp - 1
Ff = F.pivot(index="t", columns="sembol", values="f")
rap = {"veri": {"saat": len(idx), "bas": str(idx.min()), "son": str(idx.max()), "sembol": int(P.shape[1]),
                "funding_olay": int(F.shape[0])}, "maliyet": {"delta_notr_tek_yon": TUR, "perp_tek_yon": C_LS}}
H = {}

# ---------- E1 fonlama taşıması ----------
for n in (3, 9):
    for c in (0.0001, 0.0003):
        port = []
        for s in Ff.columns:
            f = Ff[s].dropna()
            if len(f) < 50: continue
            b = baz[s].reindex(f.index)
            sig = f.rolling(n).mean() > c
            acik = sig.shift(1).fillna(False).astype(bool)                 # karar t_k'da, kazanç t_{k+1}'de
            pnl = (f - b.diff()).where(acik, 0.0)                          # kısa perp + uzun spot: fonlama − Δbaz
            deg = acik.astype(int).diff().abs().fillna(0)
            pnl = pnl - deg * TUR
            port.append(pnl.rename(s))
        M = pd.concat(port, axis=1)
        aktif = M.ne(0).sum(1).replace(0, np.nan)
        r = (M.sum(1) / aktif).fillna(0) / 2                                # sermaye: spot + 1x perp teminatı
        H[f"E1_n{n}_c{c}"] = ozet(r.values, 9, 3 * 365, "pozitif") | {"aktif_oran": float(M.ne(0).any(axis=1).mean()),
                                                                    "maks_dusus": float((r.cumsum() - r.cumsum().cummax()).min())}

# ---------- 8 saatlik ızgara kesitleri ----------
g8 = Ff.index.intersection(P.index)
def kesit(sinyal, ileri, yon, ad, kantil=0.2, L=None, adim=None):
    rr = []
    for t in sinyal.index:
        x = sinyal.loc[t].dropna()
        if len(x) < 10: continue
        q1, q5 = x.quantile(kantil), x.quantile(1 - kantil)
        hi, lo = x[x >= q5].index, x[x <= q1].index
        f = ileri.loc[t] if t in ileri.index else None
        if f is None: continue
        rr.append(f[hi].mean() - f[lo].mean())
    rr = np.array(rr); net = rr - 2 * 2 * C_LS                               # iki bacak, aç+kapa (tam devir varsayımı, tutucu)
    o = ozet(rr, L or 3, 1, yon); o.pop("yillik"); o.pop("sharpe")
    o["net_ort_tam_devir"] = float(np.nanmean(net)); H[ad] = o

for h in (8, 24, 72):
    ileri = (np.log(P).shift(-h) - np.log(P)).reindex(g8)
    sec = Ff.reindex(g8).iloc[::max(1, h // 8)]
    kesit(sec, ileri, "negatif", f"E2_h{h}", L=3)

# ---------- E3 BTC → alt ----------
alt = R.drop(columns=["BTCUSDT"]).mean(1)
for L in (1, 2):
    x = R["BTCUSDT"].shift(L); m = pd.concat([alt, x], axis=1).dropna()
    b = np.polyfit(m.iloc[:, 1], m.iloc[:, 0], 1)[0]
    s = np.sign(x) * alt                                                    # alt endeksinde BTC'nin L saat önceki yönünde pozisyon
    deg = np.sign(x).diff().abs() / 2
    net = s - deg * 2 * C_LS
    o = ozet(s.dropna().values, 24, 24 * 365); o["egim"] = float(b)
    o["net_ort"] = float(net.mean()); o["net_yillik"] = float(net.mean() * 24 * 365); H[f"E3_L{L}"] = o

# ---------- E4 baz geri dönüşü ----------
for zs in (2, 3):
    for yon in ("kisa_baz", "uzun_baz"):
        port = []
        for s in baz.columns:
            b = baz[s]; z = (b - b.rolling(168).mean()) / b.rolling(168).std()
            ac = (z > zs) if yon == "kisa_baz" else (z < -zs)
            kap = (z < 0) if yon == "kisa_baz" else (z > 0)
            poz = pd.Series(np.nan, index=b.index); poz[ac] = 1; poz[kap] = 0; poz = poz.ffill().fillna(0).shift(1)
            fsaat = Ff[s].reindex(b.index).fillna(0) if s in Ff else 0
            sgn = -1 if yon == "kisa_baz" else 1
            pnl = poz * (sgn * b.diff() - sgn * fsaat) - poz.diff().abs() * TUR
            port.append(pnl.rename(s))
        M = pd.concat(port, axis=1); r = M.sum(1) / M.ne(0).sum(1).replace(0, np.nan)
        r = r.fillna(0) / 2
        H[f"E4_z{zs}_{yon}"] = ozet(r.values, 24, 24 * 365, "pozitif") | {"aktif_oran": float(M.ne(0).any(axis=1).mean())}

# ---------- E5 alıcı dengesizliği, E6 hacim şoku (saatlik kesit; örneklem her h saatte bir) ----------
oran1 = PB / PV; oran24 = PB.rolling(24).sum() / PV.rolling(24).sum()
for ad, sig in (("son1", oran1), ("son24", oran24)):
    for h in (1, 8, 24):
        ileri = np.log(P).shift(-h) - np.log(P)
        kesit(sig.iloc[::h], ileri, "iki", f"E5_{ad}_h{h}", L=2)
hs = PV / PV.rolling(720).mean()
for h in (8, 24, 72):
    ileri = np.log(P).shift(-h) - np.log(P)
    kesit(hs.iloc[::h], ileri, "iki", f"E6_h{h}", L=2)

# ---------- E7 fonlama ödemesi çevresi ----------
on, son = [], []
for s in Ff.columns:
    f = Ff[s].dropna(); yuksek = f[f >= 0.0003].index
    on += [R[s].get(t) for t in yuksek]                                     # t'de kapanan saat = ödeme öncesi son saat (açılış t−1)
    son += [R[s].get(t + pd.Timedelta(hours=1)) for t in yuksek]
for ad, x in (("E7_once", on), ("E7_sonra", son)):
    x = np.array([v for v in x if v is not None and not np.isnan(v)]); o = ozet(x, 0, 1, "iki"); o.pop("yillik"); o.pop("sharpe")
    o["net_ort_tek_islem"] = float(np.abs(np.mean(x)) - 2 * C_LS); H[ad] = o

rap["hipotez"] = H; rap["aile_buyuklugu"] = len(H); rap["bonferroni_esik"] = 0.05 / len(H)
rap["bonferroni_gecen"] = [k for k, v in H.items() if v["p"] <= 0.05 / len(H)]
print(json.dumps(rap, ensure_ascii=False, indent=1, default=float))

"""K-KESİT-1 (ön kayıt: docs/on_kayit_kesit_2026_12.md). Coinler arası piyasa-nötr haftalık portföyler; M7 günlük olay.
Girdi: /tmp/tk/kripto (perp_1h, spot_1h, funding 2022-01–2026-06), /tmp/kb/kripto_bekletme (2026-07–11). Çıktı: /tmp/kesit/"""
import os, numpy as np, pandas as pd
from scipy import stats
OUT = "/tmp/kesit"; os.makedirs(OUT, exist_ok=True)
IS_SON = pd.Timestamp("2025-01-01"); SON = pd.Timestamp("2026-12-01")
MAL = 0.0008


def oku(ad):
    x = pd.concat([pd.read_parquet(f"/tmp/tk/kripto/{ad}.parquet"), pd.read_parquet(f"/tmp/kb/kripto_bekletme/{ad}.parquet")])
    return x


def saatlik(ad, kol):
    x = oku(ad); t = x.acilis_zamani.astype("int64").to_numpy()
    x["t"] = pd.to_datetime(np.where(t > 1e14, t // 10**6, t // 1000) // 3600 * 3600, unit="s")
    return x.drop_duplicates(["t", "sembol"]).pivot(index="t", columns="sembol", values=kol).astype(float).sort_index()


O = saatlik("perp_1h", "acilis"); C = saatlik("perp_1h", "kapanis"); V = saatlik("perp_1h", "quote_hacim")
SC = saatlik("spot_1h", "kapanis")
fu = oku("funding"); t = fu.calc_time.astype("int64").to_numpy()
fu["t"] = pd.to_datetime(np.where(t > 1e14, t // 10**6, t // 1000), unit="s").floor("h")
FU = fu.drop_duplicates(["t", "sembol"]).pivot(index="t", columns="sembol", values="last_funding_rate").astype(float).reindex(O.index).fillna(0)
r1 = np.log(C).diff()
BTC = "BTCUSDT"


def secim(skor, n=5, yuksek_long=True):
    s = skor.dropna()
    if len(s) < 2 * n: return pd.Series(dtype=float)
    s = s.sort_values()
    alt, ust = s.index[:n], s.index[-n:]
    w = pd.Series(0.0, index=s.index)
    w[ust] = (1 / n) if yuksek_long else (-1 / n); w[alt] = (-1 / n) if yuksek_long else (1 / n)
    return w


def sinyaller(T):
    """T: karar anı (pazartesi 00:00 UTC). Yalnız T'den önce kapanmış saatler."""
    gecmis = C.loc[:T - pd.Timedelta(hours=1)]
    yeterli = gecmis.notna().sum() >= 60 * 24
    S = {}
    c_ = gecmis.iloc[-1]
    def ret(g, atla=0):
        a = gecmis.iloc[-1 - atla * 24]; b = gecmis.iloc[-1 - (g + atla) * 24] if len(gecmis) > (g + atla) * 24 else np.nan
        return (a / b - 1).where(yeterli)
    S["M1_momentum"] = (ret(27, 1), True)
    S["M2_tersine"] = (ret(7), False)
    rr = r1.loc[gecmis.index[-30 * 24]:gecmis.index[-1]]
    b = rr[BTC]; beta = rr.apply(lambda y: np.cov(y.fillna(0), b.fillna(0))[0, 1] / b.var())
    son7 = rr.iloc[-7 * 24:]
    art = (son7.sum() - beta * son7[BTC].sum()).where(yeterli).drop(BTC, errors="ignore")
    S["M3_artik_tersine"] = (art, False)
    fon7 = FU.loc[gecmis.index[-7 * 24]:gecmis.index[-1]].mean().where(yeterli)
    S["M4_fonlama"] = (fon7, False)
    prim = (gecmis.iloc[-24:] / SC.loc[gecmis.index[-24]:gecmis.index[-1]] - 1).mean().where(yeterli)
    S["M5_baz"] = (prim, False)
    vg = V.loc[:T - pd.Timedelta(hours=1)]
    hacim = (vg.iloc[-7 * 24:].sum() / (vg.iloc[-97 * 24:-7 * 24].sum() / 90 * 7)).where(yeterli)
    S["M6_anormal_hacim"] = (hacim, True)
    return S


def tut(w, T0, T1):
    """w ağırlıklarıyla T0 açılışından T1 açılışına: fiyat getirisi − fonlama."""
    if w.empty or T0 not in O.index or T1 not in O.index: return np.nan
    g = (O.loc[T1, w.index] / O.loc[T0, w.index] - 1).fillna(0)
    f = FU.loc[T0:T1 - pd.Timedelta(hours=1), w.index].sum()
    return float((w * g).sum() - (w * f).sum())


pazartesi = pd.date_range("2022-03-07", SON - pd.Timedelta(days=7), freq="W-MON")
R = {}; onceki = {}
for i in range(len(pazartesi) - 1):
    T = pazartesi[i]; T0 = T + pd.Timedelta(hours=1); T1 = pazartesi[i + 1] + pd.Timedelta(hours=1)
    for ad, (skor, yl) in sinyaller(T).items():
        w = secim(skor, 5, yl)
        ow = onceki.get(ad, pd.Series(dtype=float))
        devir = (w.reindex(w.index.union(ow.index), fill_value=0) - ow.reindex(w.index.union(ow.index), fill_value=0)).abs().sum()
        g = tut(w, T0, T1)
        R.setdefault(ad, []).append((T, g, g - devir * MAL, devir)); onceki[ad] = w
# M7 günlük olay
gC = C.resample("D").last(); gr = np.log(gC).diff(); sd = gr[BTC].rolling(30).std().shift(1)
for gun in gr.index[40:]:
    if gun >= SON - pd.Timedelta(days=2) or not abs(gr.loc[gun, BTC]) > 2 * sd.loc[gun]: continue
    rr = r1.loc[gun - pd.Timedelta(days=30):gun - pd.Timedelta(hours=1)]
    b = rr[BTC]; beta = rr.apply(lambda y: np.cov(y.fillna(0), b.fillna(0))[0, 1] / b.var())
    yon = np.sign(gr.loc[gun, BTC]); geri = ((gr.loc[gun] - beta * gr.loc[gun, BTC]) * yon).drop(BTC).dropna()
    w = secim(geri, 5, yuksek_long=False) * 1.0  # gerisinde kalan (düşük) hareket yönünde: yon ile çarpılmış artık düşük → long (yon>0)
    w = w * yon if yon != 0 else w
    T0 = gun + pd.Timedelta(days=1, hours=1); T1 = T0 + pd.Timedelta(hours=24)
    g = tut(w, T0, T1); R.setdefault("M7_yayilim", []).append((gun, g, g - 2 * w.abs().sum() * MAL, 2 * w.abs().sum()))

out = ["K-KESİT-1 sonuçları (haftalık net = maliyet ve fonlama sonrası; t Newey-West 4 gecikme)"]
satir = []
for ad, L in R.items():
    d = pd.DataFrame(L, columns=["T", "brut", "net", "devir"]).dropna(); d["donem"] = np.where(d["T"] < IS_SON, "IS", "OOS")
    r = {"mekanizma": ad}
    for dn in ("IS", "OOS"):
        x = d[d.donem == dn].net.to_numpy(); n = len(x)
        if n < 5: continue
        m = x.mean(); e = x - m; g0 = (e @ e) / n
        nw = g0 + sum(2 * (1 - k / 5) * (e[k:] @ e[:-k]) / n for k in range(1, 5))
        tt = m / np.sqrt(nw / n); r.update({f"n_{dn}": n, f"net_ort_%_{dn}": m * 100, f"brut_ort_%_{dn}": d[d.donem == dn].brut.mean() * 100,
                                           f"yillik_%_{dn}": ((1 + x).prod() ** (52 / n) - 1) * 100 if ad != "M7_yayilim" else np.nan,
                                           f"t_{dn}": tt, f"p_{dn}": 1 - stats.t.cdf(tt, n - 1), f"isabet_{dn}": (x > 0).mean()})
    r["devir_ort"] = d.devir.mean(); satir.append(r)
    yillar = d.groupby(pd.to_datetime(d["T"]).dt.year).net.apply(lambda x: (1 + x).prod() - 1)
    out.append(f"  {ad} yıllık bileşik net: " + " ".join(f"{k}:%{v*100:+.0f}" for k, v in yillar.items()))
S_ = pd.DataFrame(satir); pv = S_.p_OOS.fillna(1).to_numpy(); m_ = len(pv); sira = np.argsort(pv); bh = np.zeros(m_, bool)
kk = np.where(pv[sira] <= 0.05 * np.arange(1, m_ + 1) / m_)[0]
if len(kk): bh[sira[:kk.max() + 1]] = True
S_["BH_OOS"] = bh; S_["ADAY"] = bh & (S_["net_ort_%_IS"] > 0)
pd.set_option("display.width", 250)
out.insert(1, S_.round(3).to_string(index=False))
print("\n".join(out)); open(f"{OUT}/rapor.txt", "w").write("\n".join(out))

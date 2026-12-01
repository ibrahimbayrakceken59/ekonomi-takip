"""Kazanç araştırması F1–F6. Kullanım: python kesif.py <db> <donem: kesif|dogrulama|sinav> [secim.json]
Protokol: docs/on_kayit_kazanc_2026_12.md. Sinyaller t-1 kapanışıyla, pozisyon t kapanışından itibaren."""
import json, sqlite3, sys
import numpy as np, pandas as pd

DONEM = {"kesif": ("2005-01-01", "2014-12-31"), "dogrulama": ("2015-01-01", "2021-12-31"),
         "sinav": ("2022-01-01", "2026-11-27")}
MAL = {"xu100": 0.0015, "xbank": 0.0015, "usd": 0.0030}
STOPAJ = 0.175
rng_tohum = 20261201


def yukle(db):
    c = sqlite3.connect(db)
    def s(k):
        d = pd.read_sql("select tarih, deger from gozlem where seri=?", c, params=(k,))
        d["tarih"] = pd.to_datetime(d["tarih"])
        return d.groupby("tarih")["deger"].last().sort_index()
    p = pd.DataFrame({"xu100": s("a_xu100"), "xbank": s("v401"), "usd": s("a_usdtry"),
                      "spx": s("v25"), "vix": s("v21"), "zar": s("v47"), "brl": s("v46"), "mxn": s("v45")})
    mev = s("v245")
    return p, mev


def hazirla(p, mev):
    # Takvim: BIST işlem günleri (XU100 kapanışı olan günler)
    idx = p["xu100"].dropna().index
    P = p.reindex(p.index.union(idx)).ffill().reindex(idx)
    m = mev.reindex(mev.index.union(idx)).ffill().reindex(idx)
    rf = m / 100 * (1 - STOPAJ) / 252  # günlük net mevduat getirisi
    R = P.pct_change()
    return P, R, rf


def strateji(w, r, rf, mal):
    """w: t günü kapanışında alınan ağırlık (0..1), t+1 getirisini kazanır. Kalan mevduatta."""
    w = w.fillna(0).clip(0, 1)
    brut = w.shift(1) * r + (1 - w.shift(1)) * rf
    maliyet = w.diff().abs().fillna(0) * mal
    return (brut - maliyet - rf).dropna()  # mevduata göre net fazla getiri, günlük


def tut5(sinyal, n=5):
    """Sinyal günü kapanışında gir, n gün tut (sinyaller üst üste binerse süre uzar)."""
    w = pd.Series(0.0, index=sinyal.index)
    a = sinyal.fillna(False).values
    k = 0
    out = np.zeros(len(a))
    for i, v in enumerate(a):
        if v:
            k = n
        out[i] = 1.0 if k > 0 else 0.0
        k = max(k - 1, 0)
    return pd.Series(out, index=sinyal.index)


def aileler(P, R, rf):
    S = {}
    # F1 oynaklık hedefleme, haftalık ayar
    for v in ("xu100", "xbank"):
        for L in (20, 60):
            sig = R[v].rolling(L).std().shift(1) * np.sqrt(252)
            hedef = sig.expanding(250).median()
            w = (hedef / sig).clip(upper=1.0)
            w = w.where(w.index.to_series().dt.dayofweek == 4).ffill()  # cuma ayarı
            S[("F1", v, f"L{L}")] = (w, v)
    # F2 VIX yüzdelik -> USD
    vix = P["vix"].shift(1)
    for q in (0.8, 0.9):
        esik = vix.rolling(252).quantile(q)
        S[("F2", "usd", f"q{q}")] = ((vix > esik).astype(float).where(esik.notna()), "usd")
    # F3 S&P yavaş yayılım
    for k in (1, 5):
        sg = P["spx"].pct_change(k).shift(1)
        w = sg.gt(0).astype(float).where(sg.notna())
        w = w.where(np.arange(len(w)) % 5 == 0).ffill()  # 5 günlük tutuş
        S[("F3", "xu100", f"k{k}")] = (w, "xu100")
    # F4 EM kur öncülüğü
    em = (np.log(P[["zar", "brl", "mxn"]]).diff(5).mean(axis=1)).shift(1)
    for e in (0.01, 0.02):
        S[("F4", "usd", f"e{e}")] = (tut5(em > e), "usd")
    # F5 ay dönümü
    ay = pd.Series(P.index.to_period("M"), index=P.index)
    sira = ay.groupby(ay).cumcount() + 1
    ters = ay.groupby(ay).cumcount(ascending=False)  # 0 = ayın son günü
    for d in (1, 2):
        w = ((ters <= d) & (ters >= 1)) | (sira <= 2)  # t kapanışında elde: son günden d gün önce .. 2. gün
        S[("F5", "xu100", f"d{d}")] = (w.astype(float), "xu100")
    # F6 aşırı düşüş tepkisi
    for v in ("xu100", "xbank"):
        s60 = R[v].rolling(60).std().shift(1)
        for z in (2, 3):
            S[("F6", v, f"z{z}")] = (tut5(R[v] < -z * s60), v)
    return S


def boot_p(x, B=2000, blok=20, seed=rng_tohum):
    x = np.asarray(x); n = len(x); rng = np.random.default_rng(seed)
    nb = int(np.ceil(n / blok)); mu = []
    xc = x - x.mean()  # sıfır hipotezi altında
    for _ in range(B):
        st = rng.integers(0, n - blok, nb)
        mu.append(np.concatenate([xc[s:s + blok] for s in st])[:n].mean())
    return float((np.array(mu) >= x.mean()).mean())


def boot_fark_p(a, b, f, B=2000, blok=20, seed=rng_tohum):
    a, b = np.asarray(a), np.asarray(b); n = len(a); rng = np.random.default_rng(seed)
    gozlenen = f(a) - f(b); nb = int(np.ceil(n / blok)); fs = []
    for _ in range(B):
        st = rng.integers(0, n - blok, nb)
        ii = np.concatenate([np.arange(s, s + blok) for s in st])[:n]
        fs.append(f(a[ii]) - f(b[ii]))
    fs = np.array(fs)
    return float(((fs - fs.mean()) >= gozlenen).mean())


def sharpe(x):
    return x.mean() / x.std() * np.sqrt(252) if x.std() > 0 else 0.0


def maxdd(x):
    e = (1 + x).cumprod(); return float((e / e.cummax() - 1).min())


def degerlendir(S, R, rf, bas, son, mal_kat=1.0, usd_mal=None):
    satir = []
    for (aile, v, ayar), (w, varlik) in S.items():
        mal = (usd_mal if (usd_mal and varlik == "usd") else MAL[varlik]) * mal_kat
        x = strateji(w, R[varlik], rf, mal).loc[bas:son]
        bh = (R[varlik] - rf).loc[x.index]
        yil = len(x) / 252
        d = {"aile": aile, "varlik": v, "ayar": ayar, "gun": len(x),
             "pozisyon_orani": round(float(w.shift(1).loc[x.index].fillna(0).mean()), 3),
             "yillik_fazla_%": round(float(x.mean() * 252 * 100), 2),
             "sharpe": round(float(sharpe(x)), 2), "altut_sharpe": round(float(sharpe(bh)), 2),
             "maxdd": round(maxdd(x + rf.loc[x.index]), 3), "altut_maxdd": round(maxdd(R[varlik].loc[x.index]), 3),
             "islem_yil": round(float((w.diff().abs() > 0).loc[x.index].sum() / yil), 1)}
        if aile == "F1":
            d["olcut"] = round(d["sharpe"] - d["altut_sharpe"], 3)
            d["p"] = boot_fark_p(x.values, bh.values, sharpe)
        else:
            d["olcut"] = d["yillik_fazla_%"]
            d["p"] = boot_p(x.values)
        # alt dönemler
        orta = x.index[len(x) // 2]
        a1, a2 = x.loc[:orta], x.loc[orta:]
        if aile == "F1":
            d["yari1"] = round(sharpe(a1) - sharpe(bh.loc[a1.index]), 3); d["yari2"] = round(sharpe(a2) - sharpe(bh.loc[a2.index]), 3)
        else:
            d["yari1"] = round(a1.mean() * 25200, 2); d["yari2"] = round(a2.mean() * 25200, 2)
        satir.append(d)
    return pd.DataFrame(satir)


if __name__ == "__main__":
    db, donem = sys.argv[1], sys.argv[2]
    p, mev = yukle(db); P, R, rf = hazirla(p, mev); S = aileler(P, R, rf)
    if len(sys.argv) > 3:
        sec = json.load(open(sys.argv[3]))
        S = {k: v for k, v in S.items() if f"{k[0]}|{k[1]}|{k[2]}" in sec}
    bas, son = DONEM[donem]
    pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30)
    t = degerlendir(S, R, rf, bas, son)
    print(t.to_string(index=False))
    if donem != "kesif":
        print("\n-- duyarlılık: maliyet x2 / USD makası %0,50 --")
        t2 = degerlendir(S, R, rf, bas, son, mal_kat=2.0); t3 = degerlendir(S, R, rf, bas, son, usd_mal=0.005)
        print(t2[["aile", "varlik", "ayar", "olcut"]].assign(olcut_usd050=t3["olcut"]).to_string(index=False))
        if donem == "dogrulama":
            for ad, (b2, s2) in {"2015-2017": ("2015-01-01", "2017-12-31"), "2018-2021": ("2018-01-01", "2021-12-31")}.items():
                print(ad); print(degerlendir(S, R, rf, b2, s2)[["aile", "varlik", "ayar", "olcut", "p"]].to_string(index=False))

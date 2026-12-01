"""F12 hipotez üretici arenası (ayrı araştırma ortamı). python arena.py <db> <cikti.json>
Üreticiler yalnız Hakem.geri_bildirim()'e erişir (2004–2013). Doğrulama ve mühürlü dönem yalnız en sonda hakem tarafından hesaplanır."""
import json, sqlite3, sys, time
import numpy as np, pandas as pd

VARLIK = ["v41", "v42", "v43", "v44", "v45", "v46", "v47", "v48", "v49", "v50", "v51", "v52", "v59", "a_usdtry",  # döviz
          "v61", "v62", "v69", "v81", "v82", "v89", "v101", "v102", "v103", "v105", "v106", "v107",            # emtia
          "v25", "v27", "v38", "a_xu100", "v401", "v32"]                                                      # endeks/ETF
GERI, DOG, SON = ("2004-01-01", "2013-12-31"), ("2014-01-01", "2019-12-31"), ("2020-01-01", "2026-11-30")
MAL = 0.001
PENCERE = (5, 10, 21, 63, 126, 252)


def yukle(db):
    c = sqlite3.connect(db); s = {}
    for k in VARLIK:
        d = pd.read_sql("select tarih, deger from gozlem where seri=?", c, params=(k,))
        d["tarih"] = pd.to_datetime(d["tarih"]); s[k] = d.groupby("tarih")["deger"].last()
    P = pd.DataFrame(s).sort_index()
    P = P[P.index.dayofweek < 5].ffill(limit=5)
    return P.loc["2002-01-01":]


class Hakem:
    def __init__(self, P):
        self.P = P; self.r = P.pct_change(fill_method=None)
        ay = P.groupby(P.index.to_period("M")).tail(1)
        self.ay_tarih = ay.index
        self.Ram = ay.pct_change(fill_method=None).shift(-1)  # t ay sonundan t+1 ay sonuna getiri (ileri)
        self.sayac = 0; self.sure = 0.0

    def _portfoy(self, S):
        S = S.reindex(self.ay_tarih)
        rk = S.rank(axis=1, pct=True)
        ok = S.notna() & self.Ram.notna()
        n = ok.sum(axis=1)
        w = pd.DataFrame(0.0, index=S.index, columns=S.columns)
        w[(rk > 2 / 3) & ok] = 1.0; w[(rk <= 1 / 3) & ok] = -1.0
        w = w.div(w.abs().sum(axis=1).replace(0, np.nan) / 2, axis=0).fillna(0)  # her bacak 1
        brut = (w * self.Ram.fillna(0)).sum(axis=1)
        maliyet = w.diff().abs().sum(axis=1) * MAL
        net = (brut - maliyet).where(n >= 9)
        return net

    @staticmethod
    def _ozet(x):
        x = x.dropna(); n = len(x)
        if n < 24 or x.std() == 0: return {"ort_%": np.nan, "t": np.nan, "sharpe": np.nan, "n": n}
        e = x - x.mean(); v = (e @ e) / n
        for l in range(1, 4): v += 2 * (1 - l / 4) * (e.values[l:] @ e.values[:-l]) / n
        return {"ort_%": x.mean() * 100, "t": x.mean() / np.sqrt(v / n), "sharpe": x.mean() / x.std() * np.sqrt(12), "n": n}

    def geri_bildirim(self, S):
        """Üreticilerin göreceği TEK sonuç: 2004–2013."""
        t0 = time.time(); self.sayac += 1
        net = self._portfoy(S).loc[GERI[0]:GERI[1]]
        self.sure += time.time() - t0
        return self._ozet(net)

    def hakem_raporu(self, sinyaller):
        """Yalnız en sonda, teslim edilen hipotezler için."""
        out = []
        nets = []
        for ad, S in sinyaller:
            net = self._portfoy(S); nets.append(net)
            out.append({"ad": ad, **{k: {kk: (None if pd.isna(vv) else round(float(vv), 3)) for kk, vv in self._ozet(net.loc[a:b]).items()}
                                    for k, (a, b) in (("geri", GERI), ("dogrulama", DOG), ("son", SON))}})
        port = pd.concat(nets, axis=1).mean(axis=1, skipna=True)
        bil = {k: {kk: (None if pd.isna(vv) else round(float(vv), 3)) for kk, vv in self._ozet(port.loc[a:b]).items()} for k, (a, b) in (("geri", GERI), ("dogrulama", DOG), ("son", SON))}
        # Holm (kol içi) doğrulama
        from scipy.stats import norm
        ps = sorted([(1 - norm.cdf(o["dogrulama"]["t"] or -9), i) for i, o in enumerate(out)])
        gec = 0
        for j, (pv, i) in enumerate(ps):
            if pv < 0.05 / (len(ps) - j): gec += 1
            else: break
        return {"hipotezler": out, "esit_agirlikli_portfoy": bil, "dogrulamada_holm_gecen": gec}


# ---------- ifade dili (B ve C) ----------
class Ozellik:
    def __init__(self, P):
        self.P = P; self.r = P.pct_change(fill_method=None); self.c = {}

    def yaprak(self, ad, n):
        k = (ad, n)
        if k not in self.c:
            P, r = self.P, self.r
            f = {"getiri": lambda: P / P.shift(n) - 1, "oynaklik": lambda: r.rolling(n).std(),
                 "ort_orani": lambda: P / P.rolling(n).mean() - 1, "tepe_orani": lambda: P / P.rolling(n).max() - 1,
                 "dip_orani": lambda: P / P.rolling(n).min() - 1, "carpiklik": lambda: r.rolling(max(n, 21)).skew(),
                 "zskor": lambda: (P - P.rolling(n).mean()) / P.rolling(n).std(), "gecikmeli_getiri": lambda: P.shift(21) / P.shift(21 + n) - 1}[ad]
            self.c[k] = f()
        return self.c[k]


YAPRAK = ["getiri", "oynaklik", "ort_orani", "tepe_orani", "dip_orani", "carpiklik", "zskor", "gecikmeli_getiri"]
IKILI = ["topla", "cikar", "carp", "bol"]
TEKLI = ["neg", "sira", "isaret", "mutlak"]


def rastgele_agac(rng, d=0, maxd=3):
    if d >= maxd or (d > 0 and rng.random() < 0.35):
        return ("y", YAPRAK[rng.integers(len(YAPRAK))], int(PENCERE[rng.integers(len(PENCERE))]))
    if rng.random() < 0.3:
        return ("t", TEKLI[rng.integers(len(TEKLI))], rastgele_agac(rng, d + 1, maxd))
    return ("i", IKILI[rng.integers(len(IKILI))], rastgele_agac(rng, d + 1, maxd), rastgele_agac(rng, d + 1, maxd))


def hesapla(a, O):
    if a[0] == "y": return O.yaprak(a[1], a[2])
    if a[0] == "t":
        x = hesapla(a[2], O)
        return {"neg": lambda: -x, "sira": lambda: x.rank(axis=1, pct=True), "isaret": lambda: np.sign(x), "mutlak": lambda: x.abs()}[a[1]]()
    x, y = hesapla(a[2], O), hesapla(a[3], O)
    if a[1] == "topla": return x.rank(axis=1, pct=True) + y.rank(axis=1, pct=True)
    if a[1] == "cikar": return x.rank(axis=1, pct=True) - y.rank(axis=1, pct=True)
    if a[1] == "carp": return x * y
    return x / y.where(y.abs() > 1e-9)


def yaz(a):
    if a[0] == "y": return f"{a[1]}({a[2]})"
    if a[0] == "t": return f"{a[1]}({yaz(a[2])})"
    return f"{a[1]}({yaz(a[2])}, {yaz(a[3])})"


def boyut(a):
    return 1 if a[0] == "y" else 1 + sum(boyut(b) for b in a[2:])


# ---------- kollar ----------
def kol_A(P, H):
    O = Ozellik(P)
    hip = [("kesitsel momentum 12-1", O.yaprak("gecikmeli_getiri", 231)),
           ("3 ay momentum", O.yaprak("getiri", 63)),
           ("1 ay dönüş", -O.yaprak("getiri", 21)),
           ("5 yıl dönüş (değer vekili)", -(P.shift(252) / P.shift(1260) - 1)),
           ("düşük oynaklık", -O.yaprak("oynaklik", 63)),
           ("52 hafta tepeye yakınlık", O.yaprak("tepe_orani", 252)),
           ("200 gün trend", O.yaprak("ort_orani", 200)),
           ("düşük çarpıklık", -O.yaprak("carpiklik", 252)),
           ("oynaklığa göre momentum", O.yaprak("getiri", 252) / O.yaprak("oynaklik", 252)),
           ("momentum + kısa dönüş", O.yaprak("gecikmeli_getiri", 231).rank(axis=1, pct=True) + (-O.yaprak("getiri", 21)).rank(axis=1, pct=True))]
    for ad, S in hip: H.geri_bildirim(S)
    return hip


def kol_B(P, H, butce, rng):
    O = Ozellik(P); aday = []
    for _ in range(butce):
        a = rastgele_agac(rng)
        try:
            S = hesapla(a, O); g = H.geri_bildirim(S)
        except Exception:
            continue
        if np.isfinite(g["t"]): aday.append((g["t"], a))
    aday.sort(key=lambda x: -x[0])
    return [(yaz(a), hesapla(a, O)) for _, a in aday[:10]]


def alt_agaclar(a, yol=()):
    yield yol, a
    if a[0] == "t": yield from alt_agaclar(a[2], yol + (2,))
    if a[0] == "i":
        yield from alt_agaclar(a[2], yol + (2,)); yield from alt_agaclar(a[3], yol + (3,))


def degistir(a, yol, yeni):
    if not yol: return yeni
    l = list(a); l[yol[0]] = degistir(a[yol[0]], yol[1:], yeni); return tuple(l)


def kol_C(P, H, butce, rng, pop=100):
    O = Ozellik(P); onbellek = {}
    def uygunluk(a):
        k = yaz(a)
        if k not in onbellek:
            try:
                g = H.geri_bildirim(hesapla(a, O)); t = g["t"] if np.isfinite(g["t"]) else -9
            except Exception:
                t = -9
            onbellek[k] = t - 0.02 * boyut(a)  # sadelik cezası
        return onbellek[k]
    nufus = [rastgele_agac(rng) for _ in range(pop)]
    while H.sayac < butce:
        puan = [uygunluk(a) for a in nufus]
        if H.sayac >= butce: break
        yeni = [nufus[int(np.argmax(puan))]]
        while len(yeni) < pop:
            def turnuva():
                i = rng.choice(len(nufus), 4, replace=False); return nufus[max(i, key=lambda j: puan[j])]
            p1 = turnuva()
            if rng.random() < 0.7:
                p2 = turnuva(); y1 = list(alt_agaclar(p1)); y2 = list(alt_agaclar(p2))
                yol, _ = y1[rng.integers(len(y1))]; _, parca = y2[rng.integers(len(y2))]
                c = degistir(p1, yol, parca)
            else:
                y1 = list(alt_agaclar(p1)); yol, _ = y1[rng.integers(len(y1))]; c = degistir(p1, yol, rastgele_agac(rng, 1, 3))
            if boyut(c) <= 15: yeni.append(c)
        nufus = yeni
    en = sorted(onbellek.items(), key=lambda x: -x[1])[:10]
    ifade = {yaz(a): a for a in nufus}
    # en iyi 10'un ağacını yeniden kur: önbellek anahtarından ağaç tutulmadığı için nüfus + tekrar arama
    sonuc = []
    for k, _ in en:
        a = ifade.get(k)
        if a is None:
            a = _cozumle(k)
        sonuc.append((k, hesapla(a, O)))
    return sonuc


def _cozumle(s):
    import re
    s = s.strip()
    m = re.fullmatch(r"(\w+)\((\d+)\)", s)
    if m and m.group(1) in YAPRAK: return ("y", m.group(1), int(m.group(2)))
    ad, ic = s.split("(", 1); ic = ic[:-1]
    if ad in TEKLI: return ("t", ad, _cozumle(ic))
    d = 0
    for i, ch in enumerate(ic):
        d += ch == "("; d -= ch == ")"
        if ch == "," and d == 0: return ("i", ad, _cozumle(ic[:i]), _cozumle(ic[i + 1:]))
    raise ValueError(s)


if __name__ == "__main__":
    P = yukle(sys.argv[1]); out = {}
    for kol in ("A", "B", "C"):
        H = Hakem(P); rng = np.random.default_rng(20261201); t0 = time.time()
        hip = kol_A(P, H) if kol == "A" else kol_B(P, H, 2000, rng) if kol == "B" else kol_C(P, H, 2000, rng)
        sure = time.time() - t0
        rap = H.hakem_raporu(hip)
        out[kol] = {"degerlendirme": H.sayac, "islemci_sn": round(sure, 1), **rap}
        e = rap["esit_agirlikli_portfoy"]
        print(kol, H.sayac, f"{sure:.0f}s", "holm", rap["dogrulamada_holm_gecen"], "portföy geri", e["geri"], "dog", e["dogrulama"], "son", e["son"], flush=True)
    json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False, indent=1, default=str)

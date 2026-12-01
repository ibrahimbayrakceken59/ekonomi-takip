"""Donmuş hakem: sabit test türleri, sabit pencereler. Üretici (insan ya da model) yalnız `gelistir()` sonucunu görür;
`dogrula()` yalnız sicilde 'kayitli' bir doğrulayıcı hipotez için ve bir kez çalışır.
Test türleri:
- olay: olay tarihleri + seri → olay penceresinde getiri; plasebo = aynı yıl/ay dağılımında rastgele tarihler (1000 çekiliş).
- sinyal: günlük sinyal (−1..1) → t+1'den itibaren h günlük getiri; mevduata göre (TL) ya da sıfıra göre (USD) net.
- kesit: aylık tema/faktör getirisi → ortalama, NW t.
Pencere: gelistirme ≤ 2013-12-31; dogrulama 2014-01-01 sonrası (tarihsel); ileriye dönük gölge kayıt ayrı."""
import numpy as np, pandas as pd
import sicil

GELISTIRME_SON = "2013-12-31"


def _nw_t(x, L=6):
    x = np.asarray(pd.Series(x).dropna(), float); n = len(x)
    if n < 12 or x.std() == 0: return np.nan, n
    e = x - x.mean(); v = (e @ e) / n
    for l in range(1, L + 1): v += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l]) / n
    return x.mean() / np.sqrt(v / n), n


def olay(seri, tarihler, pencere=(0, 5), maliyet=0.0, rng_tohum=20261201, n_plasebo=1000):
    s = seri.dropna(); idx = s.index
    def getiri(t):
        i = idx.searchsorted(t)
        if i + pencere[1] >= len(idx) or i + pencere[0] < 1: return np.nan
        return s.iloc[i + pencere[1]] / s.iloc[i + pencere[0] - 1] - 1 - maliyet
    g = pd.Series([getiri(pd.Timestamp(t)) for t in tarihler]).dropna()
    rng = np.random.default_rng(rng_tohum)
    pl = []
    for _ in range(n_plasebo):
        tt = [idx[min(max(idx.searchsorted(pd.Timestamp(t)) + rng.integers(-250, 250), 1), len(idx) - pencere[1] - 1)] for t in tarihler]
        pl.append(np.nanmean([getiri(t) for t in tt]))
    pl = np.array(pl)
    p = float((pl >= g.mean()).mean()) if len(g) else np.nan
    return {"n": int(len(g)), "ort_%": float(g.mean() * 100), "plasebo_ort_%": float(np.nanmean(pl) * 100), "p_tek": max(p, 1 / n_plasebo)}


def kesit(getiri):
    t, n = _nw_t(getiri)
    from scipy.stats import norm
    return {"n": n, "ort_%": float(pd.Series(getiri).mean() * 100), "t": float(t), "p_tek": float(1 - norm.cdf(t))}


def gelistir(fonk, veri, *a, **k):
    """Geliştirme penceresi: veri GELISTIRME_SON'a kadar kesilir."""
    return fonk(veri.loc[:GELISTIRME_SON], *a, **k)


def dogrula(id_, fonk, veri, *a, baslangic="2014-01-01", **k):
    s = sicil.oku(); kayit = next(x for x in s if x["id"] == id_)
    assert kayit["tur"] == "dogrulayici" and kayit["durum"] == "kayitli", "yalnız kayıtlı doğrulayıcı hipotez"
    r = fonk(veri.loc[baslangic:], *a, **k)
    return sicil.sonuclandir(id_, r["p_tek"], r, "hakem")

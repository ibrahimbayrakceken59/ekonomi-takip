"""E-SANAL-1 sanal işlem motoru — saf fonksiyonlar (ağ erişimi yok; testlenebilir).
Kurallar backtest ile aynı (k_rejim_1b sim_tek, trend çıkışı cikis=1):
  giriş: sinyal mumu kapandıktan sonraki ilk çalışmada, gerçek emir defterini yürüyerek (taker);
  ilk stop = giriş − yön × 2 × ATR(sinyal anı, 4 s);
  her TAMAMLANMIŞ 4 s mumdan sonra iz süren stop: tepe/dip = max/min(uç), stop = max/min(stop, uç ∓ 3 × ATR(o mum));
  mum içinde: açılış stopun ötesindeyse (giriş mumu hariç) açılıştan çıkış (boşluk), değilse fiyat stopa değerse stoptan çıkış.
Sanal motorda stop tetiklemesi 1 dakikalık mumlarla izlenir; dolum = tetik fiyatı (ya da boşlukta dakika açılışı) ± defter etkisi."""
import numpy as np


def defter_yuru(seviyeler, nominal_usd):
    """seviyeler: [(fiyat, miktar_dayanak), ...] en iyiden kötüye. nominal_usd kadar alım/satımın ağırlıklı ortalama fiyatı ve doluluk oranı."""
    kalan = float(nominal_usd); maliyet = 0.0; adet = 0.0
    for p, q in seviyeler:
        p, q = float(p), float(q)
        if q <= 0 or p <= 0: continue
        al = min(q, kalan / p); maliyet += al * p; adet += al; kalan -= al * p
        if kalan <= 1e-9: break
    if adet == 0: return np.nan, 0.0
    return maliyet / adet, 1.0 - max(kalan, 0.0) / nominal_usd


def etki_bp(seviyeler, nominal_usd, orta):
    """orta fiyata göre yürüme etkisi (baz puan, pozitif = aleyhe)"""
    v, dol = defter_yuru(seviyeler, nominal_usd)
    if not np.isfinite(v): return np.nan
    return abs(v / orta - 1) * 1e4


def stop_tara(stop, yon, dakikalar, giris_mumu_bitis=None):
    """dakikalar: [(t, o, h, l, c), ...] zaman sıralı. Stop tetiklenirse (t, temel_dolum, bosluk) döner, yoksa None.
    Boşluk: dakika açılışı stopun ötesinde (giriş mumu içinde backtest boşluk saymaz; burada da 4 s giriş mumu bitene kadar boşluk = stop fiyatı)."""
    for t, o, h, l, c in dakikalar:
        if yon > 0:
            if o <= stop and (giris_mumu_bitis is None or t >= giris_mumu_bitis): return t, o, True
            if l <= stop: return t, stop, False
        else:
            if o >= stop and (giris_mumu_bitis is None or t >= giris_mumu_bitis): return t, o, True
            if h >= stop: return t, stop, False
    return None


def iz_guncelle(uc, stop, yon, h, l, atr):
    """tamamlanmış bir 4 s mumdan sonra (backtest cikis=1): uç ve stop"""
    if yon > 0:
        uc = max(uc, h); stop = max(stop, uc - 3.0 * atr)
    else:
        uc = min(uc, l); stop = min(stop, uc + 3.0 * atr)
    return uc, stop


def atr_seri(o, h, l, c, n=14):
    """k_trend3.atr ile birebir (ilk mumda önceki kapanış = kendi kapanışı)"""
    import pandas as pd
    h, l, c = (np.asarray(v, dtype=float) for v in (h, l, c))
    pc = np.r_[c[0], c[:-1]]; tr = np.maximum(h - l, np.maximum(abs(h - pc), abs(l - pc)))
    return pd.Series(tr).ewm(alpha=1 / n, adjust=False).mean().to_numpy()


def miktar_yuvarla(adet, adim, en_az):
    """borsa adımına aşağı yuvarla; en az miktarın altındaysa 0"""
    if adim > 0: adet = np.floor(adet / adim + 1e-9) * adim
    return adet if adet >= en_az else 0.0


def portfoy_kabul(acik, sembol, yon, risk, nominal, ozkaynak, k=1.0):
    """1b kuralları (k ölçekli). acik: [{'sembol','yon','risk','nominal'}]. Dönüş: (kabul, neden)"""
    if any(a["sembol"] == sembol for a in acik): return False, "sembolde_acik_pozisyon"
    rt = sum(a["risk"] for a in acik); ry = sum(a["risk"] for a in acik if a["yon"] == yon); nt = sum(a["nominal"] for a in acik)
    if rt + risk > 0.05 * k * ozkaynak + 1e-9: return False, "toplam_risk"
    if ry + risk > 0.03 * k * ozkaynak + 1e-9: return False, "yon_riski"
    if nt + nominal > 3 * k * ozkaynak + 1e-9: return False, "nominal"
    return True, "alindi"


def net_getiri(yon, giris, cikis, ucret_orani, fon_toplam_orani):
    """nominal başına net getiri: fiyat − iki taraf ücret − fonlama (fon_toplam_orani: long öder pozitif oran)"""
    return yon * (cikis / giris - 1) - 2 * ucret_orani - yon * fon_toplam_orani


def isaret(c, h, l):
    """v3 isaret() ile aynı (4 s mumlar, son eleman sinyal mumu). Dönüş {strateji: yön}."""
    import pandas as pd
    c = pd.Series(c, dtype=float); h = pd.Series(h, dtype=float); l = pd.Series(l, dtype=float); s = {}
    for N, ad in ((20, "D20"), (55, "D55")):
        s[ad] = 1 if c.iloc[-1] > h.iloc[-N - 1:-1].max() else (-1 if c.iloc[-1] < l.iloc[-N - 1:-1].min() else 0)
    em = lambda x, n: x.ewm(span=n, adjust=False).mean()
    a, b = em(c, 12), em(c, 48)
    s["EMAX"] = 1 if (a.iloc[-1] > b.iloc[-1] and a.iloc[-2] <= b.iloc[-2]) else (-1 if (a.iloc[-1] < b.iloc[-1] and a.iloc[-2] >= b.iloc[-2]) else 0)
    e20, e50 = em(c, 20), em(c, 50)
    if e20.iloc[-1] > e50.iloc[-1] and c.iloc[-1] > e50.iloc[-1] and l.iloc[-1] <= e20.iloc[-1] and c.iloc[-1] > e20.iloc[-1]: s["PB"] = 1
    elif e20.iloc[-1] < e50.iloc[-1] and c.iloc[-1] < e50.iloc[-1] and h.iloc[-1] >= e20.iloc[-1] and c.iloc[-1] < e20.iloc[-1]: s["PB"] = -1
    else: s["PB"] = 0
    return s


def backtest_cikis(yon, E, stop0, mumlar, atr):
    """backtest (sim_tek, cikis=1) çıkışı: mumlar [(t,o,h,l,c)] giriş mumundan başlar; atr aynı uzunlukta. Dönüş (t, X, neden) ya da None."""
    st = stop0; uc = E
    for k, (t, o, h, l, c) in enumerate(mumlar):
        if k > 0 and ((yon == 1 and o <= st) or (yon == -1 and o >= st)): return t, o, "bosluk"
        if (yon == 1 and l <= st) or (yon == -1 and h >= st): return t, st, "stop"
        uc, st = iz_guncelle(uc, st, yon, h, l, atr[k])
    return None


def posterior(xbar, se, mu0, tau):
    """normal-normal: (sonsal ort, sonsal sd, P(μ>0))"""
    from scipy.stats import norm
    p = 1 / tau ** 2 + 1 / se ** 2; m = (mu0 / tau ** 2 + xbar / se ** 2) / p; sd = p ** -0.5
    return m, sd, float(1 - norm.cdf(0, m, sd))

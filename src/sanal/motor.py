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


def stop_tara(stop, yon, dakikalar):
    """dakikalar: [(t, o, h, l, c), ...] zaman sıralı (eksik dakikalar olabilir). Stop-market emri borsada durur:
    dakika açılışı stopun ötesindeyse (önceki dakikadan beri boşluk ya da eksik veri) temel dolum = açılış; değilse fiyat stopa değerse temel = stop.
    Dönüş (t, temel, bosluk, dakika_en_kotu) ya da None. dakika_en_kotu = tetik dakikasının aleyhe ucu (kötümser dolum sınırı).
    v1.1: giriş mumu istisnası kaldırıldı — 1 dk çözünürlükte girişten sonraki boşluk gerçek boşluktur."""
    for t, o, h, l, c in dakikalar:
        if yon > 0:
            if o <= stop: return t, o, True, min(o, l)
            if l <= stop: return t, stop, False, l
        else:
            if o >= stop: return t, o, True, max(o, h)
            if h >= stop: return t, stop, False, h
    return None


def kapsama(dakikalar, t0, t1):
    """[t0, t1) aralığında beklenen dakikaların bulunma oranı"""
    beklenen = max(1, (int(t1) - int(t0)) // 60)
    return sum(1 for x in dakikalar if t0 <= x[0] < t1) / beklenen


def etki_tahmini(gecmis, nominal):
    """gecmis: [(nominal_usd, etki_bp), ...] aynı sembolün kayıtlı defter görüntülerinden (medyanlar). log-nominalde doğrusal ara değer, uçlarda sabit."""
    g = sorted((float(n), float(e)) for n, e in gecmis if np.isfinite(e))
    if not g: return np.nan
    x = np.log([n for n, _ in g]); y = [e for _, e in g]
    return float(np.interp(np.log(max(nominal, 1e-9)), x, y))


def kume_se(R, grup):
    """ortalamanın küme-sağlam standart hatası (CR1), kümeler farklı büyüklükte olabilir:
    V = G/(G−1) · Σ_g (Σ_{i∈g} (R_i − R̄))² / n²"""
    import pandas as pd
    R = pd.Series(np.asarray(R, dtype=float)); g = pd.Series(np.asarray(grup))
    n = len(R); G = g.nunique()
    if n < 2 or G < 2: return np.nan
    e = (R - R.mean()).groupby(g.values).sum()
    return float(np.sqrt(G / (G - 1) * (e ** 2).sum()) / n)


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


def onsel_duyarlilik(xbar, se):
    """P(μ>0) farklı önseller altında: ortalama {0, backtestin yarısı, backtest} × sd {0,05, 0,087, 0,20} ve düz önsel (= Φ(x̄/se))"""
    from scipy.stats import norm
    sat = {}
    for mu0 in (0.0, 0.0435, 0.087):
        for tau in (0.05, 0.087, 0.20):
            sat[(mu0, tau)] = posterior(xbar, se, mu0, tau)[2]
    sat[("duz", None)] = float(norm.cdf(xbar / se)) if se > 0 else np.nan
    return sat


def posterior(xbar, se, mu0, tau):
    """normal-normal: (sonsal ort, sonsal sd, P(μ>0))"""
    from scipy.stats import norm
    se = max(float(se), 1e-9); p = 1 / tau ** 2 + 1 / se ** 2; m = (mu0 / tau ** 2 + xbar / se ** 2) / p; sd = p ** -0.5
    return m, sd, float(1 - norm.cdf(0, m, sd))


def bitisik(dakikalar, t0):
    """t0'dan başlayan kesintisiz dakika dizisi (ilk eksik dakikada durur) — oluşmakta olan mumda eksik dakika atlanmasın diye"""
    out = []; beklenen = int(t0)
    for x in sorted(dakikalar):
        if x[0] < beklenen: continue
        if x[0] != beklenen: break
        out.append(x); beklenen += 60
    return out


def ilk_eksik(dakikalar, t0, t1):
    """[t0, t1) içinde verisi olmayan ilk dakika (yoksa None)"""
    var = {x[0] for x in dakikalar if t0 <= x[0] < t1}
    for t in range(int(t0) // 60 * 60, int(t1), 60):
        if t >= t0 and t not in var: return t
    return None


def pozisyon_adim(yon, giris_ts, stop, uc, son4, bas, m4, atr, dk, simdi, esik=0.95, yedek_sn=86400):
    """Bir çalışmadaki açık pozisyon adımı (saf). m4: TAMAMLANMIŞ 4 s mumlar [(tb,o,h,l,c)], atr aynı uzunlukta; dk: dakikalar.
    son4: işlenmiş son 4 s mumun bitişi (başta giriş mumunun başlangıcı); bas: stop taramasının ulaştığı zaman.
    Kurallar: giriş dakikası (işlem öncesi fiyatlar içerir) taramaya ve iz süren güncellemeye GİRMEZ; giriş mumunda iz süren stop giriş sonrası
    TÜM dakikaların uçlarıyla; diğer mumlarda 4 s mumun tamamı. Oluşmakta olan mumda yalnız kesintisiz dakikalar taranır.
    Tamamlanmış mumda: kapsama < esik → bekle (yedek_sn sonra devam). Mevcut dakikalar tetiklemediyse ve taranan pencerede EKSİK dakika varken 4 s mumun
    ucu stopa ulaştıysa tetik eksik dakikadadır → çıkış ilk eksik dakikada (s1.3; kapsama ≥ esik olsa bile), temel = stop (mum açılışında boşluk varsa açılış),
    kötümser = mum ucu, eksik_tetik işaretlenir. Giriş mumunda mum ucu giriş öncesine ait olabilir → muhafazakâr olarak tetik sayılır; çıkış zamanı girişten önce olamaz.
    Dönüş dict(cikis=(t, temel, bosluk, en_kotu, stop) | None, stop, uc, son4, bas, yedek, tamam, eksik_tetik)."""
    g_dk = int(giris_ts) // 60 * 60 + 60
    bas = max(int(bas), g_dk); cikis = None; yedek = False; tamam = True; eksik_tetik = False
    for q, (tb, o_, h_, l_, c_) in enumerate(m4):
        if tb < son4: continue
        w0, w1 = max(tb, bas), tb + 14400
        giris_mumu = tb <= giris_ts < w1
        if w0 < w1:
            kap = kapsama(dk, w0, w1)
            if kap < esik:
                if simdi - w1 < yedek_sn: tamam = False; break
                yedek = True
            z = stop_tara(stop, yon, [x for x in dk if w0 <= x[0] < w1])
            if z: cikis = z + (stop,); break
            t_eks = ilk_eksik(dk, w0, w1)
            ucf = l_ if yon > 0 else h_
            if t_eks is not None and ((yon > 0 and ucf <= stop) or (yon < 0 and ucf >= stop)):
                eksik_tetik = True
                if not giris_mumu and w0 == tb and t_eks == tb and ((yon > 0 and o_ <= stop) or (yon < 0 and o_ >= stop)):
                    cikis = (tb, o_, True, ucf, stop)
                else:
                    cikis = (max(t_eks, g_dk), stop, False, ucf, stop)
                break
        if giris_mumu:
            sonra = [x for x in dk if g_dk <= x[0] < w1]
            if g_dk < w1 and kapsama(dk, g_dk, w1) < esik and not yedek:
                tamam = False; break
            if sonra: uc, stop = iz_guncelle(uc, stop, yon, max(x[2] for x in sonra), min(x[3] for x in sonra), float(atr[q]))
        else:
            uc, stop = iz_guncelle(uc, stop, yon, h_, l_, float(atr[q]))
        son4 = w1; bas = max(bas, w1)
    if cikis is None and tamam:
        ard = bitisik(dk, max(son4, bas))
        z = stop_tara(stop, yon, ard)
        if z: cikis = z + (stop,)
        elif ard: bas = ard[-1][0] + 60
    return dict(cikis=cikis, stop=stop, uc=uc, son4=son4, bas=bas, yedek=yedek, tamam=tamam, eksik_tetik=eksik_tetik)

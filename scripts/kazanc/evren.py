"""F9 dev kural evreni. python evren.py <db> [cikti_klasoru]
Her varlık için binlerce al/boşta kuralı üretir, keşifte SPA + StepM, sonra doğrulama ve sınav."""
import itertools, json, os, sys
import numpy as np, pandas as pd
import kesif as k

ESIK = {"kesif": ("2005-01-01", "2014-12-31"), "dogrulama": ("2015-01-01", "2021-12-31"), "sinav": ("2022-01-01", "2026-11-27")}
MAL = {"xu100": 0.0015, "xbank": 0.0015, "usd": 0.0030, "altin": 0.0100}
B, BLOK = 1000, 20


# ---------- yardımcılar ----------
def histerezis(ust, alt):
    """ust True -> 1, alt True -> 0, ikisi de değilse önceki durum."""
    s = np.where(ust, 1.0, np.where(alt, 0.0, np.nan))
    return pd.DataFrame(s).ffill().fillna(0).values[:, 0]


def tut(giris, h):
    """giris olayından sonra h gün pozisyon."""
    c = np.cumsum(giris.astype(np.int32))
    c0 = np.concatenate([np.zeros(h, np.int32), c[:-h]])
    return ((c - c0) > 0).astype(float)


def rsi(f, n):
    d = f.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); a = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + u / a)


# ---------- kural üretimi ----------
def kurallar(f):
    """f: fiyat Series. (ad, pozisyon ndarray) üretir."""
    x = f.values; lg = np.log(f)
    # 1 Filtre kuralları: son n gün dibinden %x yukarı -> al; tepesinden %y aşağı -> çık
    for n in (5, 10, 20, 50, 100):
        dip = f.rolling(n).min().values; tepe = f.rolling(n).max().values
        for xx in (0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.10, 0.15, 0.20):
            for yy in (0.005, 0.01, 0.02, 0.05, 0.10, 0.20):
                yield f"filtre_n{n}_x{xx}_y{yy}", histerezis(x >= dip * (1 + xx), x <= tepe * (1 - yy))
    # 2 Hareketli ortalama kesişimleri (bant, sabit tutma)
    kisa = (1, 2, 5, 10, 15, 20, 30, 50)
    uzun = (10, 20, 30, 50, 75, 100, 150, 200, 250)
    MA = {n: f.rolling(n).mean().values for n in set(kisa) | set(uzun)}
    EMA = {n: f.ewm(span=n, adjust=False).mean().values for n in set(kisa) | set(uzun)}
    for tip, M in (("sma", MA), ("ema", EMA)):
        for s, l in itertools.product(kisa, uzun):
            if s >= l:
                continue
            a, b = M[s], M[l]
            for bant in (0, 0.001, 0.005, 0.01, 0.02, 0.05):
                yield f"{tip}_{s}_{l}_b{bant}", histerezis(a > b * (1 + bant), a < b * (1 - bant))
            capraz = (a > b) & (np.roll(a, 1) <= np.roll(b, 1))
            for h in (5, 10, 25, 50):
                yield f"{tip}_{s}_{l}_tut{h}", tut(capraz, h)
    # 3 Destek/direnç kırılımı
    for n in (5, 10, 15, 20, 25, 50, 100, 150, 200, 250):
        tepe = f.shift(1).rolling(n).max().values; dip = f.shift(1).rolling(n).min().values
        for bant in (0, 0.005, 0.01, 0.02, 0.05):
            yield f"dd_n{n}_b{bant}", histerezis(x > tepe * (1 + bant), x < dip * (1 - bant))
            for h in (5, 10, 25, 50):
                yield f"dd_n{n}_b{bant}_tut{h}", tut(x > tepe * (1 + bant), h)
    # 4 Kanal kırılımı (kanal dar ise)
    for n in (5, 10, 20, 50, 100):
        tepe = f.shift(1).rolling(n).max().values; dip = f.shift(1).rolling(n).min().values
        for gen in (0.01, 0.02, 0.05, 0.10, 0.15):
            dar = tepe <= dip * (1 + gen)
            for h in (5, 10, 25, 50):
                yield f"kanal_n{n}_g{gen}_tut{h}", tut(dar & (x > tepe), h)
    # 5 RSI
    for n in (2, 3, 5, 7, 9, 14, 21, 28):
        r = rsi(f, n).values
        for alt, ust in itertools.product((10, 20, 25, 30, 40), (60, 70, 75, 80, 90)):
            yield f"rsi_donus_n{n}_{alt}_{ust}", histerezis(r < alt, r > ust)
            yield f"rsi_trend_n{n}_{alt}_{ust}", histerezis(r > ust, r < alt)
        for e in (30, 40, 50, 60, 70):
            yield f"rsi_ust_n{n}_{e}", (r > e).astype(float)
    # 6 Bollinger
    for n in (10, 20, 30, 50, 100):
        m = f.rolling(n).mean().values; sd = f.rolling(n).std().values
        for kk in (1, 1.5, 2, 2.5, 3):
            yield f"boll_donus_n{n}_k{kk}_orta", histerezis(x < m - kk * sd, x > m)
            yield f"boll_donus_n{n}_k{kk}_ust", histerezis(x < m - kk * sd, x > m + kk * sd)
            yield f"boll_kirilim_n{n}_k{kk}_orta", histerezis(x > m + kk * sd, x < m)
            for h in (5, 10, 25):
                yield f"boll_donus_n{n}_k{kk}_tut{h}", tut(x < m - kk * sd, h)
    # 7 MACD
    for hz, yv, sg in itertools.product((5, 8, 12, 19), (17, 26, 39, 52), (5, 9, 15)):
        if hz >= yv:
            continue
        mac = f.ewm(span=hz, adjust=False).mean() - f.ewm(span=yv, adjust=False).mean()
        sig = mac.ewm(span=sg, adjust=False).mean()
        yield f"macd_{hz}_{yv}_{sg}", (mac > sig).values.astype(float)
        yield f"macd_sifir_{hz}_{yv}_{sg}", ((mac > sig) & (mac > 0)).values.astype(float)
    # 8 Stokastik (kapanışla)
    for n in (5, 9, 14, 21, 50):
        lo = f.rolling(n).min(); hi = f.rolling(n).max(); kk = (100 * (f - lo) / (hi - lo)).rolling(3).mean().values
        for alt, ust in itertools.product((10, 20, 30), (70, 80, 90)):
            yield f"stok_donus_n{n}_{alt}_{ust}", histerezis(kk < alt, kk > ust)
            yield f"stok_trend_n{n}_{alt}_{ust}", histerezis(kk > ust, kk < alt)
    # 9 Değişim oranı / momentum
    for n in (1, 2, 3, 5, 10, 20, 40, 60, 120, 250):
        roc = f.pct_change(n).values
        for e in (-0.10, -0.05, -0.02, 0, 0.02, 0.05, 0.10):
            yield f"roc_n{n}_e{e}_ust", (roc > e).astype(float)
            yield f"roc_n{n}_e{e}_alt", (roc < e).astype(float)
    # 10 Ardışık gün
    d = np.sign(f.diff().values)
    for N in (2, 3, 4, 5, 6, 7):
        yukari = pd.Series(d > 0).rolling(N).sum().values == N; asagi = pd.Series(d < 0).rolling(N).sum().values == N
        for h in (1, 3, 5, 10):
            yield f"ardisik_dus{N}_tut{h}", tut(asagi, h)
            yield f"ardisik_yuk{N}_tut{h}", tut(yukari, h)
    # 11 z-skor dönüşü (log fiyat)
    for n in (5, 10, 20, 50, 100):
        z = ((lg - lg.rolling(n).mean()) / lg.rolling(n).std()).values
        for gz, cz in itertools.product((-1, -1.5, -2, -2.5, -3), (0, 0.5, 1)):
            yield f"z_n{n}_g{gz}_c{cz}", histerezis(z < gz, z > cz)
    # 12 Bileşik: trend filtresi + geri çekilme (sitelerde en sık paylaşılan tür), Turtle/Donchian giriş-çıkış
    for tn in (50, 100, 200):
        trend = x > f.rolling(tn).mean().values
        for n in (2, 3, 5):
            r = rsi(f, n).values
            for g, c in itertools.product((5, 10, 20, 30), (50, 70)):
                yield f"bilesik_ma{tn}_rsi{n}_{g}_{c}", histerezis(trend & (r < g), (r > c) | ~trend)
        for n, kk in itertools.product((10, 20), (1.5, 2)):
            m = f.rolling(n).mean().values; sd = f.rolling(n).std().values
            yield f"bilesik_ma{tn}_boll{n}_{kk}", histerezis(trend & (x < m - kk * sd), (x > m) | ~trend)
    for gn, cn in itertools.product((10, 20, 40, 55, 100), (5, 10, 20, 40)):
        if cn >= gn:
            continue
        tepe = f.shift(1).rolling(gn).max().values; dip = f.shift(1).rolling(cn).min().values
        yield f"turtle_{gn}_{cn}", histerezis(x > tepe, x < dip)
    # 13 Takvim
    dow = f.index.dayofweek.values; ay = f.index.month.values; gun = f.index.day.values
    for g in range(5):
        yield f"gun_{g}", (dow == g).astype(float)  # t kapanışında elde; gecikmeyle (t+1) getirisi
    for m in range(1, 13):
        yield f"ay_{m}", (ay == m).astype(float)
    for g1, g2 in ((1, 5), (1, 10), (11, 20), (21, 31), (25, 31)):
        yield f"ayici_{g1}_{g2}", ((gun >= g1) & (gun <= g2)).astype(float)


# ---------- istatistik ----------
def durağan_agirlik(T, B, blok, seed):
    rng = np.random.default_rng(seed); W = np.zeros((B, T), np.float32); p = 1 / blok
    for b in range(B):
        i = rng.integers(T); idx = np.empty(T, np.int64)
        for t in range(T):
            if t > 0:
                i = rng.integers(T) if rng.random() < p else (i + 1) % T
            idx[t] = i
        W[b] = np.bincount(idx, minlength=T)
    return W / T


def spa_stepm(D, W):
    """D: (T, K) kayıp farkı (pozitif = kural daha iyi). Hansen SPA (tutarlı) p ve StepM %5 reddedilenler."""
    T, K = D.shape
    mu = D.mean(0); Mb = W @ D  # (B, K) bootstrap ortalamaları
    sd = (Mb - mu).std(0) + 1e-12
    t = mu / sd
    # SPA tutarlı: alt eşik
    esik = -np.sqrt(2 * np.log(np.log(T)))
    mu_c = np.where(t >= esik, 0.0, mu)
    stat = max(t.max(), 0)
    boot = ((Mb - mu + mu_c) / sd).max(1).clip(min=0)
    p_spa = float((boot >= stat).mean())
    # StepM (Romano–Wolf), studentize
    red = np.zeros(K, bool)
    while True:
        aktif = ~red
        if not aktif.any():
            break
        kd = np.quantile(((Mb[:, aktif] - mu[aktif]) / sd[aktif]).max(1), 0.95)
        yeni = aktif & (t > kd)
        if not yeni.any():
            break
        red |= yeni
    return p_spa, red, t


def calis(db, cikti):
    p, mev = k.yukle(db)
    c = sqlite3_seri(db, "v81")
    P, R, rf = k.hazirla(p.assign(altin=c), mev)
    P["altin"] = P["altin"] * P["usd"] / 31.1035
    R = P.pct_change()
    os.makedirs(cikti, exist_ok=True)
    W_cache = {}
    ozet = {}
    for v in ("xu100", "xbank", "usd", "altin"):
        f = P[v].dropna(); r = R[v].reindex(f.index).fillna(0).values; rff = rf.reindex(f.index).ffill().values
        adlar, getiriler = [], []
        for ad, poz in kurallar(f):
            poz = np.nan_to_num(poz, nan=0.0)
            w = np.concatenate([[0, 0], poz[:-2]])  # t kapanışı sinyal, t+1 kapanış işlem, t+2 getirisi
            mal = np.abs(np.diff(np.concatenate([[0, 0], poz[:-1]]))) * MAL[v]
            net = w * r + (1 - w) * rff - mal - rff  # mevduata göre net fazla
            adlar.append(ad); getiriler.append(net.astype(np.float32))
        G = np.vstack(getiriler).T  # (T, K)
        bh = (r - rff).astype(np.float32)
        idx = f.index
        sonuc = {"kural_sayisi": len(adlar)}
        donem_G = {}
        for dn, (b, e) in ESIK.items():
            m = (idx >= b) & (idx <= e) & np.isfinite(rff)
            donem_G[dn] = (G[m], bh[m])
        Gk, bhk = donem_G["kesif"]
        T = len(Gk)
        if T not in W_cache:
            W_cache[T] = durağan_agirlik(T, B, BLOK, k.rng_tohum)
        W = W_cache[T]
        Gk = np.nan_to_num(Gk)
        for ref_ad, ref in (("altut", bhk), ("mevduat", np.zeros_like(bhk))):
            p_spa, red, t = spa_stepm(Gk - ref[:, None], W)
            sonuc[f"kesif_spa_p_{ref_ad}"] = p_spa
            sonuc[f"kesif_stepm_{ref_ad}"] = [adlar[i] for i in np.where(red)[0]]
            sonuc[f"kesif_en_iyi_{ref_ad}"] = [(adlar[i], round(float(t[i]), 2), round(float((Gk[:, i] - ref).mean() * 25200), 2))
                                               for i in np.argsort(-t)[:10]]
        # kalıcılık: keşifte en iyi %1 (mevduata göre) sonraki dönemlerde
        yk = Gk.mean(0); ust = np.argsort(-yk)[: max(1, len(adlar) // 100)]
        for dn in ("kesif", "dogrulama", "sinav"):
            g, bb = donem_G[dn]; g = np.nan_to_num(g)
            sonuc[f"{dn}_yillik_%"] = {"en_iyi_%1": round(float(g[:, ust].mean() * 25200), 2),
                                       "evren_ort": round(float(g.mean() * 25200), 2),
                                       "altut": round(float(np.nanmean(bb) * 25200), 2),
                                       "altuttan_iyi_kural_orani": round(float((g.mean(0) > np.nanmean(bb)).mean()), 3)}
        # doğrulama: StepM (al-tuta göre) seçilenler
        sec = [adlar.index(a) for a in sonuc["kesif_stepm_altut"]] or [adlar.index(a) for a in sonuc["kesif_stepm_mevduat"]]
        if sec:
            for dn in ("dogrulama", "sinav"):
                g, bb = donem_G[dn]; g = np.nan_to_num(g)
                sonuc[f"{dn}_secilenler"] = [(adlar[i], round(float(g[:, i].mean() * 25200), 2), round(float((g[:, i] - bb).mean() * 25200), 2)) for i in sec[:30]]
            g, bb = donem_G["dogrulama"]; g = np.nan_to_num(g); Td = len(g)
            Wd = W_cache.setdefault(Td, durağan_agirlik(Td, B, BLOK, k.rng_tohum + 1))
            sonuc["dogrulama_spa_p_secilenler_mevduat"] = spa_stepm(g[:, sec], Wd)[0]
            sonuc["dogrulama_spa_p_secilenler_altut"] = spa_stepm(g[:, sec] - bb[:, None], Wd)[0]
        ozet[v] = sonuc
        print(v, json.dumps({kk: vv for kk, vv in sonuc.items() if not kk.endswith("secilenler")}, ensure_ascii=False)[:1500], flush=True)
    json.dump(ozet, open(os.path.join(cikti, "evren_ozet.json"), "w"), ensure_ascii=False, indent=1)


def sqlite3_seri(db, kod):
    import sqlite3
    d = pd.read_sql("select tarih, deger from gozlem where seri=?", sqlite3.connect(db), params=(kod,))
    d["tarih"] = pd.to_datetime(d["tarih"]); return d.groupby("tarih")["deger"].last().sort_index()


if __name__ == "__main__":
    calis(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "/tmp/evren")

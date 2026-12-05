"""K-AKIS-2 (ön kayıt: docs/on_kayit_akis2_2026_12.md). SÜRÜM 1.1 (5 Ara, GPT incelemesi): günlük σ yalnız tamamlanmış günlerden; S5 hedefi
girişte zaten geçilmişse işlem açılmaz; yarı kâr alma sonrası fonlama kalan yarıya göre.
 Beş tam işlem sistemi × 2 rejim, 1 dk veri (BTC/ETH/SOL), parametreler ön kayıttaki tek değerler.
Girdi: /tmp/dk/dakika/<SEMBOL>_<YIL>.parquet, /tmp/tr/trend/metrik_<SEMBOL>.parquet, fonlama /tmp/tk/kripto + /tmp/ek. Çıktı: /tmp/akis2/"""
import os, sys, glob, numpy as np, pandas as pd
from numba import njit
from scipy import stats

OUT = "/tmp/akis2"; os.makedirs(OUT, exist_ok=True)
IS_SON = pd.Timestamp("2025-01-01").value // 10**9; SON = pd.Timestamp("2026-12-01").value // 10**9
YM, SE = 0.0008, 0.0005
GECIKME = int(os.environ.get("AKIS2_GECIKME", 0))  # 0: teyit kapanışından sonraki ilk dk; 4: +4 dk (duyarlılık, test değil)
f = pd.concat([pd.read_parquet(f"{k}/funding.parquet") for k in ("/tmp/tk/kripto", "/tmp/ek")])
t_ = f.calc_time.astype("int64").to_numpy(); f["t"] = np.where(t_ > 1e14, t_ // 10**6, t_ // 1000); f = f.sort_values("t")


@njit
def yol(t, o, h, l, c, i0, yon, E, stop, Rd, tp_k, trail, maxdk, hedef_tam):
    """1 dk mumlarla tek işlem. Dönüş: (çıkış_dk_idx, net_getiri_oransal_brut_maliyetsiz, stop_ile_cikis_payi, tp_vuruldu)
    Yarı kâr: tp_k > 0 ise E + yon·tp_k·Rd'de yarısı kapanır, stop E'ye çekilir, kalan hareketli stop (trail mesafesi, 5 dk kapanışlarında güncellenir).
    hedef_tam > 0 ise o fiyatta TAMAMI kapanır (S5). Aynı dakikada stop ve hedef → stop."""
    n = len(o); st = stop; tp_ok = False; uc = E; parca1 = 0.0; k = i0; k_tp = -1
    tp = E + yon * tp_k * Rd if tp_k > 0 else np.nan
    while k < n and k - i0 < maxdk:
        if k > i0 and ((yon == 1 and o[k] <= st) or (yon == -1 and o[k] >= st)):
            X = o[k]; kalan = yon * (X / E - 1)
            return k, (0.5 * parca1 + 0.5 * kalan) if tp_ok else kalan, 1.0 if not tp_ok else 0.5, tp_ok, k_tp
        sv = (yon == 1 and l[k] <= st) or (yon == -1 and h[k] >= st)
        if sv:
            kalan = yon * (st / E - 1)
            return k, (0.5 * parca1 + 0.5 * kalan) if tp_ok else kalan, 1.0 if not tp_ok else 0.5, tp_ok, k_tp
        if hedef_tam > 0 and ((yon == 1 and h[k] >= hedef_tam) or (yon == -1 and l[k] <= hedef_tam)):
            return k, yon * (hedef_tam / E - 1), 0.0, False, k_tp
        if (not tp_ok) and tp_k > 0 and ((yon == 1 and h[k] >= tp) or (yon == -1 and l[k] <= tp)):
            tp_ok = True; parca1 = yon * (tp / E - 1); st = E; k_tp = k
        if tp_ok and trail > 0 and (t[k] // 60) % 5 == 4:  # 5 dk kapanışı
            uc = max(uc, c[k]) if yon == 1 else min(uc, c[k])
            st = max(st, uc - trail) if yon == 1 else min(st, uc + trail)
        k += 1
    k = min(k, n - 1); kalan = yon * (c[k] / E - 1)
    return k, (0.5 * parca1 + 0.5 * kalan) if tp_ok else kalan, 0.0, tp_ok, k_tp


def yukle(s):
    D = pd.concat([pd.read_parquet(x) for x in sorted(glob.glob(f"/tmp/dk/dakika/{s}_*.parquet"))]).drop_duplicates("t").sort_values("t")
    D = D.set_index("t"); D = D.reindex(np.arange(D.index[0], D.index[-1] + 60, 60)); D[["o", "h", "l", "c"]] = D[["o", "h", "l", "c"]].ffill()
    D[["v", "bv"]] = D[["v", "bv"]].fillna(0)
    return D.astype(float)


def topla(D, dk):
    b = (D.index // (dk * 60)) * (dk * 60)
    G = D.groupby(b).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), bv=("bv", "sum"))
    G["d"] = 2 * G.bv - G.v; G["dr"] = G.d / G.v.replace(0, np.nan)
    return G


def sistemler(s, D):
    t = D.index.to_numpy(); o, h, l, c = (D[k].to_numpy() for k in "ohlc")
    H1 = topla(D, 60); pc = H1.c.shift(1)
    tr = np.maximum(H1.h - H1.l, np.maximum((H1.h - pc).abs(), (H1.l - pc).abs()))
    atr1 = pd.Series(tr.ewm(alpha=1 / 14, adjust=False).mean().to_numpy(), index=H1.index + 3600)  # kapanışta bilinir
    lv = pd.Series(l).rolling(1425, min_periods=1000).min().shift(15).to_numpy()  # önceki 24 s, son 15 dk hariç
    hv = pd.Series(h).rolling(1425, min_periods=1000).max().shift(15).to_numpy()
    pos = {tt: i for i, tt in enumerate(t)}
    gun = D.c.resample("D").last() if False else pd.Series(c, index=pd.to_datetime(t, unit="s")).resample("D").last()
    sig_d = np.log(gun).diff().rolling(30).std(); sig_d.index = sig_d.index + pd.Timedelta(days=1)  # v1.1: gün bitince bilinir
    H4 = topla(D, 240); ema50 = H4.c.ewm(span=50, adjust=False).mean(); egim = np.sign(ema50.diff()); egim.index = egim.index + 14400
    m = pd.read_parquet(f"/tmp/tr/trend/metrik_{s}.parquet", columns=["t", "sum_open_interest"]).drop_duplicates("t").set_index("t").sort_index()["sum_open_interest"].astype(float)

    def A(T): return float(atr1.asof(T)) if T >= atr1.index[0] else np.nan
    def lvl(T, ust=False):
        i = pos.get(T); return np.nan if i is None else (hv[i] if ust else lv[i])
    def rej_ters(T):  # kaçak trend yok
        i = pos.get(T)
        if i is None or i < 1440: return False
        r24 = c[i - 1] / c[i - 1440] - 1; sd = sig_d.asof(pd.to_datetime(T, unit="s"))
        return bool(np.isfinite(sd) and abs(r24) < 2 * sd)
    def rej_egim(T, yon): return bool(egim.asof(T) == yon) if T >= egim.index[0] else False
    def oi(T): return float(m.asof(T)) if T >= m.index[0] else np.nan

    F5 = topla(D, 5); F15 = topla(D, 15)
    T5, o5, h5, l5, c5, d5 = F5.index.to_numpy(), F5.o.to_numpy(), F5.h.to_numpy(), F5.l.to_numpy(), F5.c.to_numpy(), F5.d.to_numpy()
    T15, o15, h15, l15, c15, v15, dr15 = (F15.index.to_numpy(), F15.o.to_numpy(), F15.h.to_numpy(), F15.l.to_numpy(), F15.c.to_numpy(), F15.v.to_numpy(), F15.dr.to_numpy())
    v15ort = pd.Series(v15).rolling(96).mean().shift(1).to_numpy()
    S = []  # (sistem, t_giris_dk, yon, stop, tp_k, trail, maxdk, hedef_tam, rejim_ok)
    # S1
    for j in range(len(T5) - 4):
        T = T5[j]; a = A(T)
        if not np.isfinite(a): continue
        for yon in (1, -1):
            L = lvl(T, ust=(yon == -1))
            if not np.isfinite(L): continue
            if (yon == 1 and l5[j] < L - 0.1 * a) or (yon == -1 and h5[j] > L + 0.1 * a):
                uc = l5[j] if yon == 1 else h5[j]
                for k in range(j + 1, j + 4):
                    uc = min(uc, l5[k]) if yon == 1 else max(uc, h5[k])
                    if (yon == 1 and uc < l5[j] - 0.5 * a) or (yon == -1 and uc > h5[j] + 0.5 * a): break
                    if ((yon == 1 and c5[k] > L) or (yon == -1 and c5[k] < L)) and d5[k] * yon > 0:
                        tg = T5[k] + 300
                        S.append(("S1_supurme", tg, yon, uc - yon * 0.1 * a, 1.0, 2 * a, 1440, 0.0, rej_ters(tg))); break
    # S2, S4 (15 dk kırılımlar)
    for i in range(len(T15) - 1):
        T = T15[i]; a = A(T)
        if not np.isfinite(a): continue
        for yon in (1, -1):
            L = lvl(T, ust=(yon == 1))  # long kırılım tepe seviyesinde
            if not np.isfinite(L) or not ((yon == 1 and c15[i] > L) or (yon == -1 and c15[i] < L)): continue
            tk = T + 900
            # S2
            if dr15[i] * yon > 0.15 and oi(tk) > oi(tk - 3600):
                j0 = np.searchsorted(T5, tk); iptal = False
                for j in range(j0, len(T5)):
                    if T5[j] >= tk + 4 * 3600: break
                    if (T5[j] + 300 - tk) % 900 == 0:  # 15 dk kapanışı denetimi
                        q = np.searchsorted(T15, T5[j] - 600)
                        if q < len(T15) and ((yon == 1 and c15[q] < L - 0.3 * a) or (yon == -1 and c15[q] > L + 0.3 * a)): iptal = True; break
                    if ((yon == 1 and l5[j] <= L + 0.2 * a and c5[j] > L) or (yon == -1 and h5[j] >= L - 0.2 * a and c5[j] < L)):
                        tg = T5[j] + 300
                        S.append(("S2_kirilim_test", tg, yon, L - yon * 0.5 * a, 2.0, 2.5 * a, 2880, 0.0, rej_egim(tg, yon))); break
            # S4 sahte kırılım → ters yön
            uc = h15[i] if yon == 1 else l15[i]
            for q in range(i + 1, min(i + 5, len(T15))):
                uc = max(uc, h15[q]) if yon == 1 else min(uc, l15[q])
                if ((yon == 1 and c15[q] < L) or (yon == -1 and c15[q] > L)) and dr15[q] * yon < 0:
                    tg = T15[q] + 900
                    S.append(("S4_sahte_kirilim", tg, -yon, uc + yon * 0.1 * a, 1.0, 2 * a, 1440, 0.0, rej_ters(tg))); break
    # S3 emilim
    for i in range(96, len(T15)):
        T = T15[i]; a = A(T)
        if not np.isfinite(a) or not np.isfinite(v15ort[i]) or v15[i] <= 3 * v15ort[i]: continue
        L, Hh = lvl(T), lvl(T, ust=True)
        orta = (h15[i] + l15[i]) / 2
        if np.isfinite(L) and L <= c15[i] <= L + 0.3 * a and dr15[i] < -0.25 and c15[i] > orta and l15[i] >= L - 0.3 * a:
            S.append(("S3_emilim", T + 900, 1, l15[i] - 0.2 * a, 1.5, 2 * a, 1440, 0.0, rej_ters(T + 900)))
        if np.isfinite(Hh) and Hh - 0.3 * a <= c15[i] <= Hh and dr15[i] > 0.25 and c15[i] < orta and h15[i] <= Hh + 0.3 * a:
            S.append(("S3_emilim", T + 900, -1, h15[i] + 0.2 * a, 1.5, 2 * a, 1440, 0.0, rej_ters(T + 900)))
    # S5 tasfiye boşalması
    for i in range(len(T15)):
        T = T15[i]; a = A(T); o0, o1 = oi(T), oi(T + 900)
        if not (np.isfinite(a) and np.isfinite(o0) and np.isfinite(o1)) or o0 <= 0 or o1 / o0 - 1 > -0.015: continue
        hare = c15[i] - o15[i]
        if abs(hare) <= a: continue
        yon = 1 if hare < 0 else -1  # düşüşte long dönüş
        uc = l15[i] if yon == 1 else h15[i]; bas_f = o15[i]
        j0 = np.searchsorted(T5, T + 900)
        for j in range(j0, min(j0 + 6, len(T5))):
            uc = min(uc, l5[j]) if yon == 1 else max(uc, h5[j])
            if (c5[j] - o5[j]) * yon > 0 and d5[j] * yon > 0:
                tg = T5[j] + 300
                S.append(("S5_tasfiye", tg, yon, uc - yon * 0.1 * a, 0.0, 0.0, 720, uc + 0.5 * (bas_f - uc), rej_ters(tg))); break
    return S, (t, o, h, l, c), pos


FS = {s: (g.t.to_numpy(), np.r_[0, np.cumsum(g.last_funding_rate.to_numpy())]) for s, g in f.groupby("sembol")}
ISL = []
for s in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
    D = yukle(s); Sg, (t, o, h, l, c), pos = sistemler(s, D)
    ft, fc = FS[s]
    for rej in ("R0", "R1"):
        serbest = {}
        for (ad, tg, yon, stop, tpk, trail, maxdk, hedef, rok) in sorted(Sg, key=lambda x: x[1]):
            if rej == "R1" and not rok: continue
            if tg < serbest.get(ad, 0) or tg >= SON: continue
            i0 = pos.get(tg + GECIKME * 60)
            if i0 is None: continue
            E = o[i0]; Rd = abs(E - stop)
            if Rd <= 0 or (yon == 1 and stop >= E) or (yon == -1 and stop <= E): continue
            if hedef > 0 and ((yon == 1 and E >= hedef) or (yon == -1 and E <= hedef)): continue  # v1.1: hedef girişte geçilmiş → işlem yok
            k, brut, stop_pay, tpok, ktp = yol(t, o, h, l, c, i0, yon, E, stop, Rd, tpk, trail, maxdk, hedef)
            F = lambda a, b: fc[np.searchsorted(ft, t[b])] - fc[np.searchsorted(ft, t[a])]
            fon = -yon * (F(i0, ktp) + 0.5 * F(ktp, k) if (tpok and ktp >= 0) else F(i0, k))  # v1.1: yarı kâr sonrası yarım pozisyon
            net = brut - 2 * YM - SE * stop_pay + fon
            ISL.append((ad, rej, s, t[i0], t[k], yon, net, net / (Rd / E), Rd / E, tpok))
            serbest[ad] = t[k] + 60
    print(s, len(ISL), flush=True)

T = pd.DataFrame(ISL, columns=["sistem", "rejim", "sembol", "t_giris", "t_cikis", "yon", "net", "R", "stop_pct", "tp1"])
T["donem"] = np.where(T.t_giris < IS_SON, "IS", "OOS"); T["gun"] = T.t_giris // 86400
T.to_parquet(f"{OUT}/islemler_g{GECIKME}.parquet", index=False)
satir = []
for (ad, rej), x in T.groupby(["sistem", "rejim"]):
    r = {"sistem": ad, "rejim": rej}
    for d in ("IS", "OOS"):
        y = x[x.donem == d]; gn = y.groupby("gun").R.mean()
        tt = gn.mean() / (gn.std() / np.sqrt(len(gn))) if len(gn) > 2 else np.nan
        r.update({f"n_{d}": len(y), f"R_{d}": y.R.mean(), f"isabet_{d}": (y.net > 0).mean(), f"t_{d}": tt,
                  f"p_{d}": (1 - stats.t.cdf(tt, len(gn) - 1)) if len(gn) > 2 else np.nan, f"tp1_{d}": y.tp1.mean()})
    satir.append(r)
R = pd.DataFrame(satir); pv = R.p_OOS.fillna(1).to_numpy(); m_ = len(pv); sira = np.argsort(pv); bh = np.zeros(m_, bool)
kk = np.where(pv[sira] <= 0.05 * np.arange(1, m_ + 1) / m_)[0]
if len(kk): bh[sira[:kk.max() + 1]] = True
R["BH_OOS"] = bh; R["ADAY"] = bh & (R.R_IS > 0)


def portfoy(x):
    x = x.sort_values("t_giris"); eq = 1000.0; acik = []; ar = 0.0; sem = set(); yil = {}
    import heapq
    for tg, tc, sp, net, s in zip(x.t_giris, x.t_cikis, x.stop_pct, x.net, x.sembol):
        while acik and acik[0][0] <= tg:
            cc, nom, rk, nt, ss = heapq.heappop(acik); eq += nom * nt; ar -= rk; sem.discard(ss)
            y = pd.to_datetime(cc, unit="s").year; yil[y] = eq
        if s in sem or ar + 0.01 * eq > 0.03 * eq: continue
        rk = 0.01 * eq; nom = min(rk / sp, 3 * eq); heapq.heappush(acik, (tc, nom, nom * sp, net, s)); ar += nom * sp; sem.add(s)
    while acik:
        cc, nom, rk, nt, ss = heapq.heappop(acik); eq += nom * nt; yil[pd.to_datetime(cc, unit="s").year] = eq
    return eq, yil


out = [f"K-AKIS-2 (gecikme +{GECIKME} dk): işlem {len(T):,}; BH geçen {int(bh.sum())}/10; aday {int(R.ADAY.sum())}",
       "Not: R ortalaması tüm işlemlerden; t/p eşit ağırlıklı günlük ortalamalardan (iki ayrı ölçüt).", R.round(3).to_string(index=False), "\nPortföy (1.000 $, %1 risk, toplam ≤ %3, sembol başına tek; bileşik; yıl sonu özkaynak):"]
for (ad, rej), x in T.groupby(["sistem", "rejim"]):
    eq, yil = portfoy(x)
    out.append(f"  {ad} {rej}: 1.000 $ → {eq:,.0f} $; " + " ".join(f"{k}:{v:,.0f}" for k, v in sorted(yil.items())))
print("\n".join(out)); open(f"{OUT}/rapor_g{GECIKME}.txt", "w").write("\n".join(out)); R.to_csv(f"{OUT}/ozet_g{GECIKME}.csv", index=False)

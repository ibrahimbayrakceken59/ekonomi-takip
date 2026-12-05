"""K-BOYUT-1 (keşif, doğrulama iddiası yok): 4 trend seçici portföyünde pozisyon büyüklüğü / kaldıraç kurallarını
gerçek kronolojik işlem motorunda (1b kuralları) yeniden hesaplar. Haftalık getiriyi çarpmak yerine her işlemin nominali
giriş anındaki özkaynak ve o anki ölçek katsayısı k ile belirlenir; maliyet ve fonlama nominal ile ölçeklenir.
Ölçek k: işlem riski %1·k, toplam açık risk ≤ %5·k, yön riski ≤ %3·k, nominal ≤ 3k×. k yalnız GEÇMİŞ veriyle hesaplanır.
Saatlik MTM: kapanış ve muhafazakâr uç (her açık pozisyon o saatin kendi aleyhine fitilinde). Çapraz teminat likidasyonu:
uç özkaynak ≤ bakım teminatı (açık nominalin %1'i). Çıktı: /tmp/boyut/rapor.txt"""
import os, heapq, numpy as np, pandas as pd
OUT = "/tmp/boyut"; os.makedirs(OUT, exist_ok=True)
src = open("/home/claude/repo/scripts/kazanc/k_rejim_1b.py").read()
g = {"__name__": "boyut"}; exec(compile(src[:src.index("SEC = W[W.al]")], "k_rejim_1b", "exec"), g)
W, SER, SAAT, CL, YON_MAL, temel = g["W"], g["SER"], g["SAAT"], g["CL"], g["YON_MAL"], g["portfoy"]
TR = ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"]
X = W[W.al & W.strat.isin(TR)].sort_values(["t_giris", "strat"]).reset_index(drop=True)
SON = pd.Timestamp("2026-12-01"); B25 = pd.Timestamp("2025-01-01")
HL = {s: (SER[s].index.to_numpy(), SER[s].yuksek.astype(float).to_numpy(), SER[s].dusuk.astype(float).to_numpy()) for s in SER}
MM = 0.01; out = []

# temel (k=1) portföyün günlük MTM getirisi: ölçek kurallarının tek girdisi (yalnız geçmiş günler kullanılır)
R0 = temel(X); e0 = R0["mtm"][R0["mtm"].index < SON]
gun = e0.resample("D").last().pct_change().dropna()
gk = np.r_[0, np.cumsum(gun.values)]; gk2 = np.r_[0, np.cumsum(gun.values ** 2)]; gt = gun.index.values


def gecmis(t, n=None):
    """t gününden ÖNCEKİ günlük getirilerin (ort, std, adet); n verilirse son n gün"""
    j = np.searchsorted(gt, np.datetime64(pd.Timestamp(t, unit="s").floor("D")))
    i = 0 if n is None else max(0, j - n); m = j - i
    if m < 20: return np.nan, np.nan, m
    mu = (gk[j] - gk[i]) / m; v = (gk2[j] - gk2[i]) / m - mu ** 2
    return mu, np.sqrt(max(v, 1e-12)), m


def k_sabit(L): return lambda t, dd: L
def k_oyn(hedef, ust, n=60):
    def f(t, dd):
        mu, s, m = gecmis(t, n)
        return 1.0 if not np.isfinite(s) else float(np.clip(hedef / (s * np.sqrt(365)), 0, ust))
    return f
def k_kelly(oran=0.5, ust=3.0):
    def f(t, dd):
        mu, s, m = gecmis(t)
        return 1.0 if m < 180 else float(np.clip(oran * mu / s ** 2, 0, ust))
    return f
def k_dusus(L=1.0, tavan=0.30, alt=0.25):
    return lambda t, dd: L * max(alt, 1 - dd / tavan)


def portfoy_k(x, kf, mal_kat=1.0):
    net = (x.brut + x.fon - x.mal * mal_kat).to_numpy(); global XP; XP = x.X.to_numpy()
    eq = 1000.0; tepe = 1000.0; acik = []; an = ar = 0.0; yr = {1: 0.0, -1: 0.0}; sem = set(); al = []
    for j, (tg, tc, sp, s, d) in enumerate(zip(x.t_giris.to_numpy(), x.t_cikis.to_numpy(), x.stop_pct.to_numpy(), x.sembol.to_numpy(), x.yon.to_numpy())):
        while acik and acik[0][0] <= tg:
            c_, nom, rk, nt, ss, dd_ = heapq.heappop(acik); eq += nom * nt; an -= nom; ar -= rk; yr[dd_] -= rk; sem.discard(ss); tepe = max(tepe, eq)
        if s in sem: continue
        k = kf(tg, 1 - eq / tepe)
        if not k > 0: continue
        rk = 0.01 * k * eq
        if ar + rk > 0.05 * k * eq + 1e-9 or yr[d] + rk > 0.03 * k * eq + 1e-9: continue
        nom = rk / sp
        if nom > 3 * k * eq - an:
            nom = 3 * k * eq - an; rk = nom * sp
            if nom <= 0.1 * rk / sp: continue
        heapq.heappush(acik, (tc, nom, rk, net[j], s, d)); an += nom; ar += rk; yr[d] += rk; sem.add(s)
        al.append((j, tg, tc, s, d, nom, eq, k))
    while acik:
        c_, nom, rk, nt, ss, dd_ = heapq.heappop(acik); eq += nom * nt
    A = pd.DataFrame(al, columns=["j", "tg", "tc", "sembol", "yon", "nom", "eq0", "k"])
    xx = x.iloc[A.j.to_numpy()]
    A["net"] = net[A.j]; A["maliyet"] = A.nom * xx.mal.to_numpy() * mal_kat; A["fonlama"] = A.nom * xx.fon.to_numpy(); A["E"] = xx.E.to_numpy()
    A["stop_pct"] = xx.stop_pct.to_numpy()
    # saatlik MTM (kapanış + uç) ve açık nominal
    N = len(SAAT); gercek = np.zeros(N); kap = np.zeros(N); uc = np.zeros(N); nomt = np.zeros(N); mae = np.zeros(len(A))
    for q, r in enumerate(A.itertuples()):
        ti, cc = CL[r.sembol]; _, hh, ll = HL[r.sembol]
        gercek[np.searchsorted(SAAT, r.tc):] += r.nom * r.net
        a, b = np.searchsorted(ti, r.tg), np.searchsorted(ti, r.tc)
        if b > a:
            ext = ll[a:b] if r.yon > 0 else hh[a:b]
            u = r.nom * (r.yon * (cc[a:b] / r.E - 1) - YON_MAL * mal_kat); w_ = r.nom * (r.yon * (ext / r.E - 1) - YON_MAL * mal_kat)
            # çıkış mumunda (son 4 s) çıkış fiyatına ilk değilen saatten sonrası: pozisyon kapalı → değer = gerçekleşen
            Xp = XP[r.j]; son4 = ti[a:b] >= r.tc - 4 * 3600
            deg = son4 & ((ext <= Xp) if r.yon > 0 else (ext >= Xp))
            if deg.any():
                kz = int(np.argmax(deg)); ext = ext.copy(); ext[kz] = Xp if r.yon * (Xp - ext[kz]) > 0 else ext[kz]
                u = u.copy(); w_ = w_.copy(); w_[kz] = r.nom * (r.yon * (ext[kz] / r.E - 1) - YON_MAL * mal_kat)
                u[kz + 1:] = r.nom * r.net; w_[kz + 1:] = r.nom * r.net; ext = ext[:kz + 1]
            mae[q] = max(0.0, -(r.yon * (ext / r.E - 1)).min())
            kk = np.searchsorted(SAAT, ti[a:b] + 3600); m = kk < N
            np.add.at(kap, kk[m], u[m]); np.add.at(uc, kk[m], w_[m]); np.add.at(nomt, kk[m], r.nom)
    A["mae"] = mae
    idx = pd.to_datetime(SAAT, unit="s")
    E = pd.DataFrame({"kap": 1000 + gercek + kap, "uc": 1000 + gercek + uc, "nom": nomt}, index=idx)
    return eq, A, E[E.index < SON]


def dd(e): return float((e / e.cummax() - 1).min())
def bootstrap(gr, H=365, B=3000, blok=20, rng=np.random.default_rng(7)):
    x = gr.to_numpy(); n = len(x); son = np.empty(B); kotu = 0
    for b in range(B):
        st = rng.integers(0, n, H // blok + 1); idx = (st[:, None] + np.arange(blok)).ravel()[:H] % n
        e = np.cumprod(1 + x[idx]); son[b] = e[-1] - 1; kotu += (e / np.maximum.accumulate(e)).min() <= 0.5
    return np.median(son), np.percentile(son, 10), (son < 0).mean(), kotu / B


KURAL = [("sabit 0.5×", k_sabit(0.5)), ("sabit 1×", k_sabit(1.0)), ("sabit 1.4×", k_sabit(1.4)), ("sabit 2×", k_sabit(2.0)), ("sabit 3×", k_sabit(3.0)),
         ("oynaklık %20, üst 1×", k_oyn(0.20, 1.0)), ("oynaklık %20, üst 1.4×", k_oyn(0.20, 1.4)), ("oynaklık %20, üst 5×", k_oyn(0.20, 5.0)),
         ("oynaklık %30, üst 1.4×", k_oyn(0.30, 1.4)), ("oynaklık %30, üst 2×", k_oyn(0.30, 2.0)),
         ("yarım Kelly (genişleyen, üst 3×)", k_kelly(0.5, 3.0)), ("çeyrek Kelly (üst 2×)", k_kelly(0.25, 2.0)),
         ("düşüşe göre azaltma (1×, %30'da taban 0.25)", k_dusus(1.0)), ("düşüşe göre azaltma (1.4×)", k_dusus(1.4))]
out.append(f"K-BOYUT-1 — 4 trend seçici, sinyal {len(X):,}, dönem {e0.index[0]:%Y-%m} – 2026-11, başlangıç 1.000 $. Maliyet işlem başı %0,16 + stopta %0,05; gerçek fonlama.")
out.append("kural | 1.000 $ → son | yıllık | 2025–26 yıllık | ort k | işlem | MTM düşüş (saatlik kapanış / saatlik uç / haftalık) | maliyet $ | fonlama $ | en yüksek nominal/özkaynak | çapraz likidasyon saati | 1 yıl bootstrap medyan / %10 kötü / zarar olas. / %50 düşüş olas.")
SATIR = {}
for ad, kf in KURAL:
    son, A, E = portfoy_k(X, kf)
    e = E.kap; yil = (e.index[-1] - e.index[0]).days / 365.25
    e25 = e[e.index >= B25]; y25 = (e25.iloc[-1] / e25.iloc[0]) ** (365.25 / (e25.index[-1] - e25.index[0]).days) - 1
    oran = (E.nom / E.uc).replace([np.inf, -np.inf], np.nan)
    liq = int((E.uc <= MM * E.nom).sum())
    gr = e.resample("D").last().pct_change().dropna(); bs = bootstrap(gr)
    SATIR[ad] = dict(son=e.iloc[-1], cagr=(e.iloc[-1] / 1000) ** (1 / yil) - 1, dd=dd(e), dd_uc=dd(E.uc), sharpe=gr.mean() / gr.std() * np.sqrt(365))
    out.append(f"  {ad}: {e.iloc[-1]:,.0f} $ | %{((e.iloc[-1]/1000)**(1/yil)-1)*100:+.1f} | %{y25*100:+.1f} | {A.k.mean():.2f} | {len(A):,} | "
               f"%{dd(e)*100:.0f} / %{dd(E.uc)*100:.0f} / %{dd(e.resample('W-MON').last())*100:.0f} | {A.maliyet.sum():,.0f} | {A.fonlama.sum():+,.0f} | {oran.max():.1f}× | {liq} | "
               f"%{bs[0]*100:+.0f} / %{bs[1]*100:+.0f} / %{bs[2]*100:.0f} / %{bs[3]*100:.0f} | Sharpe {SATIR[ad]['sharpe']:.2f}")
    if ad == "sabit 1×": A1 = A
# maliyet duyarlılığı (sabit 1× ve oynaklık %20 üst 1.4×)
out.append("\nMaliyet duyarlılığı (maliyet çarpanı 1 / 1.5 / 2):")
for ad, kf in (("sabit 1×", k_sabit(1.0)), ("sabit 1.4×", k_sabit(1.4)), ("oynaklık %20, üst 1.4×", k_oyn(0.20, 1.4))):
    out.append(f"  {ad}: " + " / ".join(f"{portfoy_k(X, kf, m)[2].kap.iloc[-1]:,.0f} $" for m in (1.0, 1.5, 2.0)))
# izole teminat: işlem başı en büyük ters hareket (fitil) / stop mesafesi
out.append("\nİzole teminat için işlem içi en büyük ters hareket (MAE, saatlik fitil), sabit 1× portföyünde alınan işlemler:")
out.append(f"  stop mesafesi medyan %{A1.stop_pct.median()*100:.1f}, %90 %{A1.stop_pct.quantile(.9)*100:.1f}; MAE medyan %{A1.mae.median()*100:.1f}, %99 %{A1.mae.quantile(.99)*100:.1f}, en kötü %{A1.mae.max()*100:.1f}; "
           f"MAE > stop (boşluk) oranı %{(A1.mae > A1.stop_pct * 1.001).mean()*100:.1f}, MAE/stop en kötü {(A1.mae/A1.stop_pct).max():.2f}")
for Lp in (3, 5, 10, 20):
    out.append(f"  pozisyon başı izole {Lp}×: likidasyon eşiği %{(1/Lp-MM)*100:.1f} → eşiği aşan işlem %{(A1.mae > 1/Lp - MM).mean()*100:.2f}")
out.append(f"  pozisyon nominali / özkaynak: medyan {(A1.nom/A1.eq0).median():.2f}×, %95 {(A1.nom/A1.eq0).quantile(.95):.2f}×; risk/işlem = %1 → 1.000 $'da işlem başı risk 10 $, nominal medyan {(A1.nom).median():,.0f} $")
print("\n".join(out)); open(f"{OUT}/rapor.txt", "w").write("\n".join(out))
pd.DataFrame(SATIR).T.to_csv(f"{OUT}/ozet.csv")

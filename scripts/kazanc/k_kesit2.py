"""K-KESİT-2 keşif (ön kayıt notu: docs/on_kayit_kesit_2026_12.md §K-KESİT-2). Fonlama kesiti ayrıştırması, trend seçicisiyle ilişki, kaldıraç.
Doğrulama iddiası yok. Çıktı: /tmp/kesit2/rapor.txt"""
import os, sys, numpy as np, pandas as pd
OUT = "/tmp/kesit2"; os.makedirs(OUT, exist_ok=True)
src = open("/home/claude/repo/scripts/kazanc/k_kesit.py").read()
g = {"__name__": "k2"}; exec(compile(src[:src.index("pazartesi = pd.date_range")], "k_kesit", "exec"), g)
O, C, FU, SC, V, r1, secim, sinyaller = g["O"], g["C"], g["FU"], g["SC"], g["V"], g["r1"], g["secim"], g["sinyaller"]
MAL = 0.0008; IS_SON = pd.Timestamp("2025-01-01"); SON = pd.Timestamp("2026-12-01")
rng = np.random.default_rng(41)
out = []
pz = pd.date_range("2022-03-07", SON - pd.Timedelta(days=7), freq="W-MON")
Wk = O.resample("W-MON", label="left", closed="left").first()  # haftalık açılış (pazartesi 00 sonrası ilk saat ≈ 01:00 kullanımı aşağıda)


def hafta(T0, T1, w):
    if w.empty: return dict(fiyat=np.nan, fon=np.nan, eksik=0)
    p0, p1 = O.loc[T0, w.index], O.loc[T1, w.index]
    eksik = int((p0.isna() | p1.isna()).sum())
    g_ = (p1 / p0 - 1)
    f_ = FU.loc[T0:T1 - pd.Timedelta(hours=1), w.index].sum()
    return dict(fiyat=float((w * g_.fillna(0)).sum()), fon=float(-(w * f_).sum()), eksik=eksik, g=g_, f=f_)


satir = []; onceki = pd.Series(dtype=float); onceki_b = pd.Series(dtype=float); onceki_k = pd.Series(dtype=float); en_kotu = []
for i in range(len(pz) - 1):
    T = pz[i]; T0 = T + pd.Timedelta(hours=1); T1 = pz[i + 1] + pd.Timedelta(hours=1)
    if T0 not in O.index or T1 not in O.index: continue
    S = sinyaller(T); skor = S["M4_fonlama"][0]
    w = secim(skor, 5, False)
    if w.empty: continue
    h = hafta(T0, T1, w)
    dv = (w.reindex(w.index.union(onceki.index), fill_value=0) - onceki.reindex(w.index.union(onceki.index), fill_value=0)).abs().sum(); onceki = w
    # evren eşit ağırlık (piyasa) ve BTC
    gecerli = C.loc[:T - pd.Timedelta(hours=1)].notna().sum() >= 60 * 24
    ev = gecerli[gecerli].index
    piy = float((O.loc[T1, ev] / O.loc[T0, ev] - 1).mean()); btc = float(O.loc[T1, "BTCUSDT"] / O.loc[T0, "BTCUSDT"] - 1)
    L, Sh = w[w > 0].index, w[w < 0].index
    gL = float(h["g"][L].mean()); gS = float(h["g"][Sh].mean())
    # beta-nötr sürüm: önceki 30 günün haftalık betası (EW piyasaya göre)
    rr = C.loc[T - pd.Timedelta(days=210):T - pd.Timedelta(hours=1)].resample("W-MON").last().pct_change().iloc[1:]
    pm = rr[ev].mean(axis=1)
    beta = rr.apply(lambda y: np.cov(y.fillna(0), pm.fillna(0))[0, 1] / pm.var() if pm.var() > 0 else 1.0).clip(0.2, 5)
    wb = pd.concat([(1 / beta[L]) / (1 / beta[L]).sum(), -(1 / beta[Sh]) / (1 / beta[Sh]).sum()])
    hb = hafta(T0, T1, wb)
    dvb = (wb.reindex(wb.index.union(onceki_b.index), fill_value=0) - onceki_b.reindex(wb.index.union(onceki_b.index), fill_value=0)).abs().sum(); onceki_b = wb
    # bileşik kalabalık (fonlama z + baz z)
    fz = (skor - skor.mean()) / skor.std(); bz = (S["M5_baz"][0] - S["M5_baz"][0].mean()) / S["M5_baz"][0].std()
    wk = secim((fz + bz), 5, False); hk = hafta(T0, T1, wk)
    dvk = (wk.reindex(wk.index.union(onceki_k.index), fill_value=0) - onceki_k.reindex(wk.index.union(onceki_k.index), fill_value=0)).abs().sum(); onceki_k = wk
    # likidasyon: bacaktaki tek coinin hafta içi en kötü (ters) hareketi
    yol = O.loc[T0:T1, w.index]; ters = []
    for s_, ww in w.items():
        p = yol[s_].dropna()
        if len(p) < 2: continue
        ters.append((p.max() / p.iloc[0] - 1) if ww < 0 else (1 - p.min() / p.iloc[0]))
    en_kotu.append(max(ters) if ters else np.nan)
    satir.append(dict(T=T, fiyat=h["fiyat"], fon=h["fon"], net=h["fiyat"] + h["fon"] - dv * MAL, devir=dv, eksik=h["eksik"],
                      long_bacak=gL, short_bacak=gS, piyasa=piy, btc=btc, beta_L=float(beta[L].mean()), beta_S=float(beta[Sh].mean()),
                      net_betanotr=hb["fiyat"] + hb["fon"] - dvb * MAL, net_kalabalik=hk["fiyat"] + hk["fon"] - dvk * MAL, en_kotu_tek=en_kotu[-1],
                      fon_yayilim=float(skor[Sh].mean() - skor[L].mean())))
D = pd.DataFrame(satir).set_index("T"); D["yil"] = D.index.year
out.append(f"Hafta {len(D)}; eksik fiyatlı pozisyon-hafta {int(D.eksik.sum())} (toplam {len(D)*10}); ortalama devir {D.devir.mean():.2f} → yıllık maliyet ≈ %{D.devir.mean()*MAL*52*100:.1f}")
out.append("\n1) Ayrıştırma — yıla göre haftalık ortalama (%): fiyat kısmı, fonlama kısmı, maliyet, net; long bacak − piyasa, short bacak − piyasa; bacak betaları; fonlama farkı (8 s)")
for y, x in D.groupby("yil"):
    out.append(f"  {y}: fiyat {x.fiyat.mean()*100:+.2f}, fonlama {x.fon.mean()*100:+.3f}, maliyet {-(x.devir*MAL).mean()*100:.2f}, net {x.net.mean()*100:+.2f} | "
               f"long−piy {(x.long_bacak-x.piyasa).mean()*100:+.2f}, short−piy {(x.short_bacak-x.piyasa).mean()*100:+.2f} | β long {x.beta_L.mean():.2f}, β short {x.beta_S.mean():.2f} | "
               f"fon farkı {x.fon_yayilim.mean()*1e4:.1f} bp | piyasa haftalık {x.piyasa.mean()*100:+.2f}")
for ad, x in (("IS 2022–24", D[D.index < IS_SON]), ("OOS 2025–26", D[D.index >= IS_SON])):
    out.append(f"  {ad}: net {x.net.mean()*100:+.2f}%/hafta = fiyat {x.fiyat.mean()*100:+.2f} + fonlama {x.fon.mean()*100:+.3f} − maliyet {(x.devir*MAL).mean()*100:.2f}; "
               f"yüksek fonlamalı (short) bacak piyasadan {(x.short_bacak-x.piyasa).mean()*100:+.2f}, düşük fonlamalı (long) {(x.long_bacak-x.piyasa).mean()*100:+.2f}")
out.append("\n2) Piyasa nötrlüğü: haftalık net getirinin piyasa (EW) ve BTC'ye betası, korelasyon")
for ad, x in (("tümü", D), ("IS", D[D.index < IS_SON]), ("OOS", D[D.index >= IS_SON])):
    b = np.polyfit(x.piyasa, x.net, 1)[0]
    out.append(f"  {ad}: β(piyasa) {b:+.2f}, ρ(piyasa) {x.net.corr(x.piyasa):+.2f}, ρ(BTC) {x.net.corr(x.btc):+.2f}")
out.append(f"  Beta-nötr sürüm: IS {D[D.index<IS_SON].net_betanotr.mean()*100:+.2f}%/hafta, OOS {D[D.index>=IS_SON].net_betanotr.mean()*100:+.2f}%; "
           f"β(piyasa) {np.polyfit(D.piyasa, D.net_betanotr, 1)[0]:+.2f}; yıllar " + " ".join(f"{y}:{x.net_betanotr.mean()*100:+.2f}" for y, x in D.groupby('yil')))
out.append(f"  Bileşik kalabalık (fonlama z + baz z): IS {D[D.index<IS_SON].net_kalabalik.mean()*100:+.2f}%/hafta, OOS {D[D.index>=IS_SON].net_kalabalik.mean()*100:+.2f}%; yıllar "
           + " ".join(f"{y}:{x.net_kalabalik.mean()*100:+.2f}" for y, x in D.groupby('yil')))
out.append(f"\n3) Likidasyon riski: bir hafta içinde portföydeki tek bir coinin en büyük ters hareketi — medyan %{D.en_kotu_tek.median()*100:.0f}, %95 %{D.en_kotu_tek.quantile(.95)*100:.0f}, en kötü %{D.en_kotu_tek.max()*100:.0f}")
for L_ in (1, 2, 3, 5):
    # izole teminatla pozisyon başına kaldıraç L_·(1/5 bacak ağırlığı yerine) — her pozisyonun nominali = L_ × özkaynak/10; likidasyon ≈ 1/(L_·... ) basit: pozisyon kaldıracı = L_ (tüm özkaynak 10 pozisyona eşit teminat)
    esik = 1 / L_ - 0.005
    out.append(f"  pozisyon başı {L_}× (izole): likidasyon eşiği ≈ %{esik*100:.0f} ters hareket; bu eşiği aşan hafta oranı %{(D.en_kotu_tek > esik).mean()*100:.1f}")

# 4) trend seçicisi ile ilişki
tsrc = open("/home/claude/repo/scripts/kazanc/k_rejim_1b_ab.py").read(); tsrc = tsrc[:tsrc.index('SEC = W[W.al]\nTREND')]
gt = {"__name__": "t4"}; exec(compile(tsrc, "ab", "exec"), gt)
W = gt["W"]; TR = ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"]
r4 = gt["portfoy"](W[W.al & W.strat.isin(TR)])
e4 = r4["mtm"][r4["mtm"].index < SON]
w4 = e4.resample("W-MON", label="left", closed="left").last().pct_change().dropna()
w4.index = w4.index  # pazartesi etiketli
J = pd.DataFrame({"trend": w4, "fonlama": D.net}).dropna()
J["piyasa"] = D.piyasa.reindex(J.index); J["btc"] = D.btc.reindex(J.index)
out.append(f"\n4) Trend seçicisi (4 trend, 1b portföy MTM) ile fonlama kesiti, ortak haftalar {len(J)} (2023-07 – 2026-11)")
out.append(f"  korelasyon {J.trend.corr(J.fonlama):+.2f}; trend ρ(piyasa) {J.trend.corr(J.piyasa):+.2f}, fonlama ρ(piyasa) {J.fonlama.corr(J.piyasa):+.2f}")
kotu = J[J.btc < J.btc.quantile(0.1)]; iyi = J[J.btc > J.btc.quantile(0.9)]
out.append(f"  BTC'nin en kötü %10 haftaları: trend {kotu.trend.mean()*100:+.2f}%, fonlama {kotu.fonlama.mean()*100:+.2f}% | en iyi %10: trend {iyi.trend.mean()*100:+.2f}%, fonlama {iyi.fonlama.mean()*100:+.2f}%")


def istat(r, ad, yil=52):
    r = r.dropna(); e = (1 + r).cumprod(); dd = (e / e.cummax() - 1).min()
    cagr = e.iloc[-1] ** (yil / len(r)) - 1; vol = r.std() * np.sqrt(yil)
    return f"{ad}: yıllık %{cagr*100:+.1f}, oynaklık %{vol*100:.0f}, Sharpe {r.mean()/r.std()*np.sqrt(yil):.2f}, max düşüş %{dd*100:.0f}, son {e.iloc[-1]:.2f}×"


out.append("  " + istat(J.trend, "trend"))
out.append("  " + istat(J.fonlama, "fonlama kesiti"))
out.append("  " + istat(0.5 * J.trend + 0.5 * J.fonlama, "50/50 (haftalık yeniden dengeleme)"))
out.append("  " + istat(J.fonlama[J.index >= IS_SON], "fonlama 2025–26") + " | " + istat(J.trend[J.index >= IS_SON], "trend 2025–26"))


# 5) kaldıraç (haftalık getiri serisi üzerinde; doğrusal ölçek yaklaşımı)
def kaldirac(r, L):
    return (L * r).clip(lower=-0.99)


def iflas_olasiligi(r, L, H=104, B=4000, esik=0.5):
    r = r.dropna().to_numpy(); n = len(r); kotu = 0
    for _ in range(B):
        idx = []
        while len(idx) < H:
            s = rng.integers(0, n); idx.extend(((s + np.arange(rng.geometric(1 / 8))) % n).tolist())
        e = np.cumprod(1 + np.clip(L * r[idx[:H]], -0.99, None))
        kotu += e.min() <= esik
    return kotu / B


out.append("\n5) Kaldıraç (haftalık getiriyi L ile çarpma yaklaşımı; trend için risk/işlem = L × %1, nominal tavanı L × 3×). 2 yıllık yolda %50 kayıp olasılığı blok bootstrap (8 hafta)")
for ad, r in (("trend", J.trend), ("fonlama (tüm dönem)", D.net), ("fonlama (yalnız 2025–26)", D.net[D.index >= IS_SON]), ("50/50", 0.5 * J.trend + 0.5 * J.fonlama)):
    mu, s2 = r.mean(), r.var(); kelly = mu / s2 if s2 > 0 else np.nan
    sat = [f"  {ad}: tam Kelly ≈ {kelly:.1f}×, yarım ≈ {kelly/2:.1f}×"]
    for L in (1, 2, 3, 5):
        rr = kaldirac(r, L); e = (1 + rr).cumprod()
        sat.append(f"{L}×: yıllık %{(e.iloc[-1]**(52/len(rr))-1)*100:+.0f}, düşüş %{(e/e.cummax()-1).min()*100:.0f}, P(%50 kayıp, 2 yıl) %{iflas_olasiligi(r, L)*100:.0f}")
    out.append(" | ".join(sat))
# oynaklık hedefleme
def oyn_hedef(r, hedef=0.20):
    v = r.rolling(8).std().shift(1) * np.sqrt(52); L = (hedef / v).clip(upper=5).fillna(1)
    return L * r, L
for ad, r in (("trend", J.trend), ("fonlama", D.net), ("50/50", 0.5 * J.trend + 0.5 * J.fonlama)):
    rr, L = oyn_hedef(r)
    out.append("  oynaklık hedefi %20 — " + istat(rr, ad) + f"; ortalama kaldıraç {L.mean():.1f}×")

# 6) ekonomik değer: 1.000 ve 10.000 $
out.append("\n6) Ekonomik değer (tarihsel; yarı/tam örneklem içi, doğrulanmış DEĞİL). Medyan 1 yıllık sonuç, %10 kötü senaryo (blok bootstrap 52 hafta)")
for ad, r in (("trend 1×", J.trend), ("fonlama 1× (tüm dönem)", D.net), ("fonlama 1× (2025–26)", D.net[D.index >= IS_SON]), ("50/50 1×", 0.5 * J.trend + 0.5 * J.fonlama), ("50/50 2×", 2 * (0.5 * J.trend + 0.5 * J.fonlama))):
    x = r.dropna().to_numpy(); n = len(x); son = []
    for _ in range(3000):
        idx = []
        while len(idx) < 52:
            s = rng.integers(0, n); idx.extend(((s + np.arange(rng.geometric(1 / 8))) % n).tolist())
        son.append(np.prod(1 + np.clip(x[idx[:52]], -0.99, None)) - 1)
    son = np.array(son)
    out.append(f"  {ad}: 1 yıl medyan %{np.median(son)*100:+.0f} (1.000 $ → {1000*(1+np.median(son)):,.0f} $; 10.000 $ → {10000*(1+np.median(son)):,.0f} $), "
               f"%10 kötü %{np.percentile(son,10)*100:+.0f}, zarar olasılığı %{(son<0).mean()*100:.0f}")
print("\n".join(out)); open(f"{OUT}/rapor.txt", "w").write("\n".join(out)); D.to_csv(f"{OUT}/fonlama_haftalik.csv")

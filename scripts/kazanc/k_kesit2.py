"""K-KESİT-2 keşif (ön kayıt notu: docs/on_kayit_kesit_2026_12.md §K-KESİT-2). Fonlama kesiti ayrıştırması, trend seçicisiyle ilişki, kaldıraç.
Doğrulama iddiası yok. Çıktı: /tmp/kesit2/rapor.txt
v1.1 (5 Ara 2026, GPT incelemesi): likidasyonda sıfır ağırlıklı coinler dışlandı ve mum uçları (yüksek/düşük) kullanıldı;
beta-nötr bacak ölçeklemesi (Σwβ=0) + strateji betası hedge'li sürüm; fonlama farkı birimi düzeltildi (saatlik ortalama ×8 = 8 saatlik);
devir maliyeti fiyatla kayan ağırlıklara göre; haftalık ve saatlik düşüş ayrı."""
import os, sys, numpy as np, pandas as pd
OUT = os.environ.get("KESIT2_OUT", "/tmp/kesit2b"); os.makedirs(OUT, exist_ok=True)
src = open("/home/claude/repo/scripts/kazanc/k_kesit.py").read()
g = {"__name__": "k2"}; exec(compile(src[:src.index("pazartesi = pd.date_range")], "k_kesit", "exec"), g)
O, C, FU, SC, V, r1, secim, sinyaller = g["O"], g["C"], g["FU"], g["SC"], g["V"], g["r1"], g["secim"], g["sinyaller"]
Hh = g["saatlik"]("perp_1h", "yuksek"); Ll = g["saatlik"]("perp_1h", "dusuk")
MAL = 0.0008; IS_SON = pd.Timestamp("2025-01-01"); SON = pd.Timestamp("2026-12-01")
rng = np.random.default_rng(41)
out = []
pz = pd.date_range("2022-03-07", SON - pd.Timedelta(days=7), freq="W-MON")
Wk = O.resample("W-MON", label="left", closed="left").first()  # haftalık açılış (pazartesi 00 sonrası ilk saat ≈ 01:00 kullanımı aşağıda)


def devir(w, onceki_kaymis):
    u = w.index.union(onceki_kaymis.index)
    return float((w.reindex(u, fill_value=0) - onceki_kaymis.reindex(u, fill_value=0)).abs().sum())


def kaydir(w, h):
    """hafta sonunda fiyat hareketiyle kaymış ağırlıklar (özkaynak = 1 + getiri)"""
    if w.empty: return w
    return w * (1 + h["g"].fillna(0)) / (1 + h["fiyat"] + h["fon"])


def saatlik_yol(T0, T1, w):
    """hafta içi saatlik özkaynak yolu (kapanış) ve muhafazakâr uç yolu (her pozisyon o saatin kendi aleyhine ucunda)"""
    w = w[w != 0]
    c = C.loc[T0:T1, w.index]; p0 = O.loc[T0, w.index]
    fk = FU.loc[T0:T1, w.index].cumsum()
    kap = ((c / p0 - 1) * w).sum(axis=1) - (fk * w).sum(axis=1)
    hi = Hh.loc[T0:T1, w.index] / p0 - 1; lo = Ll.loc[T0:T1, w.index] / p0 - 1
    uc = (np.where(w.values > 0, lo, hi) * w.values).sum(axis=1) - (fk * w).sum(axis=1)
    return kap, pd.Series(uc, index=c.index)


def hafta(T0, T1, w):
    if w.empty: return dict(fiyat=np.nan, fon=np.nan, eksik=0)
    p0, p1 = O.loc[T0, w.index], O.loc[T1, w.index]
    eksik = int((p0.isna() | p1.isna()).sum())
    g_ = (p1 / p0 - 1)
    f_ = FU.loc[T0:T1 - pd.Timedelta(hours=1), w.index].sum()
    return dict(fiyat=float((w * g_.fillna(0)).sum()), fon=float(-(w * f_).sum()), eksik=eksik, g=g_, f=f_)


satir = []; onc = {"a": pd.Series(dtype=float), "b": pd.Series(dtype=float), "k": pd.Series(dtype=float)}; en_kotu = []; saat_e = []
for i in range(len(pz) - 1):
    T = pz[i]; T0 = T + pd.Timedelta(hours=1); T1 = pz[i + 1] + pd.Timedelta(hours=1)
    if T0 not in O.index or T1 not in O.index: continue
    S = sinyaller(T); skor = S["M4_fonlama"][0]
    w = secim(skor, 5, False); w = w[w != 0]
    if w.empty: continue
    h = hafta(T0, T1, w)
    dv = devir(w, onc["a"]); onc["a"] = kaydir(w, h)
    gecerli = C.loc[:T - pd.Timedelta(hours=1)].notna().sum() >= 60 * 24
    ev = gecerli[gecerli].index
    piy = float((O.loc[T1, ev] / O.loc[T0, ev] - 1).mean()); btc = float(O.loc[T1, "BTCUSDT"] / O.loc[T0, "BTCUSDT"] - 1)
    L, Sh = w[w > 0].index, w[w < 0].index
    gL = float(h["g"][L].mean()); gS = float(h["g"][Sh].mean())
    # beta: önceki 30 haftanın haftalık getirileri, EW piyasaya göre; Vasicek büzme (0.6β + 0.4)
    rr = C.loc[T - pd.Timedelta(days=210):T - pd.Timedelta(hours=1)].resample("W-MON").last().pct_change().iloc[1:]
    pm = rr[ev].mean(axis=1)
    beta = rr.apply(lambda y: np.cov(y.fillna(0), pm.fillna(0))[0, 1] / pm.var() if pm.var() > 0 else 1.0)
    beta = (0.6 * beta + 0.4).clip(0.2, 5)
    iL = (1 / beta[L]) / (1 / beta[L]).sum(); iS = (1 / beta[Sh]) / (1 / beta[Sh]).sum()
    bL, bS = float((iL * beta[L]).sum()), float((iS * beta[Sh]).sum())
    a = 2 * bS / (bL + bS); b = 2 - a                       # a·bL = b·bS, brüt 2
    wb = pd.concat([a * iL, -b * iS])
    hb = hafta(T0, T1, wb); dvb = devir(wb, onc["b"]); onc["b"] = kaydir(wb, hb)
    fz = (skor - skor.mean()) / skor.std(); bz = (S["M5_baz"][0] - S["M5_baz"][0].mean()) / S["M5_baz"][0].std()
    wk = secim((fz + bz), 5, False); wk = wk[wk != 0]; hk = hafta(T0, T1, wk); dvk = devir(wk, onc["k"]); onc["k"] = kaydir(wk, hk)
    # likidasyon (yalnız ağırlığı sıfır olmayan coinler; mum uçları)
    ters = []
    for s_, ww in w.items():
        p0 = O.loc[T0, s_]
        if not np.isfinite(p0): continue
        ters.append((Hh.loc[T0:T1, s_].max() / p0 - 1) if ww < 0 else (1 - Ll.loc[T0:T1, s_].min() / p0))
    en_kotu.append(max(ters) if ters else np.nan)
    kap, uc = saatlik_yol(T0, T1, w)
    saat_e.append(pd.DataFrame({"kap": kap, "uc": uc}).iloc[:-1].assign(hafta=T, maliyet=dv * MAL))
    fon8 = FU.loc[T0:T1 - pd.Timedelta(hours=1), w.index]
    gercek8 = (fon8[Sh].sum().mean() - fon8[L].sum().mean()) / max(1, (fon8[Sh].abs().sum(axis=1) > 0).sum())
    satir.append(dict(T=T, fiyat=h["fiyat"], fon=h["fon"], net=h["fiyat"] + h["fon"] - dv * MAL, devir=dv, eksik=h["eksik"],
                      long_bacak=gL, short_bacak=gS, piyasa=piy, btc=btc, beta_L=bL, beta_S=bS,
                      net_betanotr=hb["fiyat"] + hb["fon"] - dvb * MAL, devir_b=dvb, net_kalabalik=hk["fiyat"] + hk["fon"] - dvk * MAL, en_kotu_tek=en_kotu[-1],
                      fon_yayilim=float(skor[Sh].mean() - skor[L].mean()) * 8, fon_yayilim_odeme=gercek8,
                      uc_kotu=float(uc.min()), kap_kotu=float(kap.min())))
D = pd.DataFrame(satir).set_index("T"); D["yil"] = D.index.year
# strateji betası hedge'li sürüm: önceki 26 haftanın net getirisi ~ piyasa regresyonu; −β kadar EW piyasa pozisyonu (devri maliyetli)
hb_ = []; onc_h = 0.0
for k_, T in enumerate(D.index):
    gec = D.iloc[max(0, k_ - 26):k_]
    bh = np.polyfit(gec.piyasa, gec.net, 1)[0] if len(gec) >= 12 else 0.0
    hb_.append(D.net.iloc[k_] - bh * D.piyasa.iloc[k_] - abs(bh - onc_h) * MAL); onc_h = bh
D["net_hedge"] = hb_
# saatlik özkaynak (fonlama kesiti, 1×): kapanış yolu ve muhafazakâr uç yolu
SE = pd.concat(saat_e); eh = []; e0 = 1.0
for T, x in SE.groupby("hafta", sort=True):
    b0 = e0 * (1 - x.maliyet.iloc[0]); eh.append(pd.DataFrame({"kap": b0 * (1 + x.kap), "uc": b0 * (1 + x.uc)}, index=x.index)); e0 = b0 * (1 + D.loc[T, "fiyat"] + D.loc[T, "fon"])
EH = pd.concat(eh)
out.append(f"SÜRÜM v1.1. Hafta {len(D)}; eksik fiyatlı pozisyon-hafta {int(D.eksik.sum())}; ortalama devir (kayan ağırlıklara göre) {D.devir.mean():.2f} → yıllık maliyet ≈ %{D.devir.mean()*MAL*52*100:.1f}")
out.append("\n1) Ayrıştırma — yıla göre haftalık ortalama (%). Fonlama farkı: short bacak − long bacak, 8 saatlik ödeme cinsinden (skor saatlik ortalama ×8) ve gerçek ödemelerden")
for y, x in D.groupby("yil"):
    out.append(f"  {y}: fiyat {x.fiyat.mean()*100:+.2f}, fonlama {x.fon.mean()*100:+.3f}, maliyet {-(x.devir*MAL).mean()*100:.2f}, net {x.net.mean()*100:+.2f} | "
               f"long−piy {(x.long_bacak-x.piyasa).mean()*100:+.2f}, short−piy {(x.short_bacak-x.piyasa).mean()*100:+.2f} | "
               f"fon farkı (sinyal, 8 s) {x.fon_yayilim.mean()*1e4:.1f} bp, (o haftanın ödemeleri, ödeme başına) {x.fon_yayilim_odeme.mean()*1e4:.1f} bp")
for ad, x in (("IS 2022–24", D[D.index < IS_SON]), ("OOS 2025–26", D[D.index >= IS_SON])):
    out.append(f"  {ad}: net {x.net.mean()*100:+.2f}%/hafta = fiyat {x.fiyat.mean()*100:+.2f} + fonlama {x.fon.mean()*100:+.3f} − maliyet {(x.devir*MAL).mean()*100:.2f}; "
               f"short bacak piyasadan {(x.short_bacak-x.piyasa).mean()*100:+.2f}, long bacak {(x.long_bacak-x.piyasa).mean()*100:+.2f}")
out.append("\n2) Piyasa nötrlüğü (gerçekleşen, haftalık net ~ EW piyasa)")
for ad, col in (("eşit nominal", "net"), ("beta-nötr bacak ölçekli (ex-ante Σwβ=0)", "net_betanotr"), ("strateji betası hedge'li", "net_hedge")):
    x = D[col]
    out.append(f"  {ad}: β tümü {np.polyfit(D.piyasa, x, 1)[0]:+.2f}, β IS {np.polyfit(D.piyasa[D.index<IS_SON], x[D.index<IS_SON], 1)[0]:+.2f}, β OOS {np.polyfit(D.piyasa[D.index>=IS_SON], x[D.index>=IS_SON], 1)[0]:+.2f}; "
               f"IS {x[D.index<IS_SON].mean()*100:+.2f}%/hf, OOS {x[D.index>=IS_SON].mean()*100:+.2f}%/hf; yıllar " + " ".join(f"{y}:{v*100:+.2f}" for y, v in x.groupby(D.yil).mean().items()))
out.append(f"  Bileşik kalabalık: IS {D[D.index<IS_SON].net_kalabalik.mean()*100:+.2f}%/hf, OOS {D[D.index>=IS_SON].net_kalabalik.mean()*100:+.2f}%/hf")
out.append(f"\n3) Likidasyon (mum uçları; yalnız ağırlığı sıfır olmayan coinler). Mark price verisi kullanılmadı: son işlem fiyatı fitilleri mark fiyattan daha uçtur → muhafazakâr.")
out.append(f"  tek coinin hafta içi en büyük ters hareketi: medyan %{D.en_kotu_tek.median()*100:.0f}, %95 %{D.en_kotu_tek.quantile(.95)*100:.0f}, en kötü %{D.en_kotu_tek.max()*100:.0f}")
for L_ in (1, 2, 3, 5):
    esik = 1 / L_ - 0.005
    out.append(f"  izole {L_}×: eşik %{esik*100:.0f} → aşan hafta %{(D.en_kotu_tek > esik).mean()*100:.1f}")
out.append("  çapraz teminat, portföy ölçeği k (brüt nominal 2k×; her saatte her pozisyon kendi aleyhine uçta, haftalık yeniden teminat):")
for k in (1, 1.5, 2, 3):
    liq = (k * (-D.uc_kotu) >= 1 - 0.005 * 2 * k)
    out.append(f"    k={k}: likidasyon haftası {int(liq.sum())}/{len(D)}; en kötü hafta içi uç kayıp %{k*(-D.uc_kotu).max()*100:.0f}")
def dd(e): return float((e / e.cummax() - 1).min())
ew = EH.kap.resample("W-MON", label="left", closed="left").last()
out.append(f"  düşüş (1×): haftalık kapanış %{dd(ew)*100:.0f}, saatlik kapanış %{dd(EH.kap)*100:.0f}, saatlik uç (muhafazakâr) %{dd(EH.uc)*100:.0f}")
# 4) trend seçicisi ile ilişki
tsrc = open("/home/claude/repo/scripts/kazanc/k_rejim_1b_ab.py").read(); tsrc = tsrc[:tsrc.index('SEC = W[W.al]\nTREND')]
gt = {"__name__": "t4"}; exec(compile(tsrc, "ab", "exec"), gt)
W = gt["W"]; TR = ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"]
r4 = gt["portfoy"](W[W.al & W.strat.isin(TR)])
e4 = r4["mtm"][r4["mtm"].index < SON]
w4 = e4.resample("W-MON", label="left", closed="left").last().pct_change().dropna()
dd_tr = (dd(e4.resample("W-MON").last()), dd(e4))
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


out.append("  " + istat(J.trend, "trend") + f" | trend düşüşü: haftalık %{dd_tr[0]*100:.0f}, saatlik MTM %{dd_tr[1]*100:.0f}")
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
def oyn_hedef2(r, hedef=0.20, ust=5.0, pencere=8):
    v = r.rolling(pencere).std().shift(1) * np.sqrt(52); L = (hedef / v).clip(upper=ust).fillna(1)
    return L * r, L
for ad, r in (("trend", J.trend), ("fonlama", D.net), ("50/50", 0.5 * J.trend + 0.5 * J.fonlama)):
    for ust in (5.0, 1.4, 1.0):
        rr, L = oyn_hedef2(r, ust=ust)
        out.append(f"  oynaklık hedefi %20, üst {ust}× — " + istat(rr, ad) + f"; ort. kaldıraç {L.mean():.2f}×, kaldıraç>1.4 olan hafta %{(L>1.4).mean()*100:.0f}")
rr, L = oyn_hedef2(J.trend)
v_ = J.trend.rolling(8).std().shift(1) * np.sqrt(52)
out.append(f"  TANI (trend, üst 5×): kaldıraç–sonraki |getiri| korelasyonu {L.corr(J.trend.abs()):+.2f}; kaldıraç>1.4 haftalarda getiri ort %{J.trend[L>1.4].mean()*100:+.2f}, std %{J.trend[L>1.4].std()*100:.2f} "
           f"(diğer haftalar ort %{J.trend[L<=1.4].mean()*100:+.2f}, std %{J.trend[L<=1.4].std()*100:.2f}); tahmini (8 hf) oynaklık ort %{v_.mean()*100:.0f}, gerçekleşen %{J.trend.std()*np.sqrt(52)*100:.0f}; "
           f"tahmin/gerçekleşen (sonraki 8 hf) oran medyanı {(v_/ (J.trend.rolling(8).std().shift(-8)*np.sqrt(52))).median():.2f}")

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

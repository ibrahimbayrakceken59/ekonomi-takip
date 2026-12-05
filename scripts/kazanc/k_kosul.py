"""K-KOŞUL-1 analizi (ön kayıt: docs/on_kayit_kosul_2026_12.md). Yerel veri: /tmp/tk/kripto, /tmp/kb/kripto_bekletme (1 s spot/perp, fonlama), /tmp/tr/trend (OI 5 dk).
Çıktı: stdout + /tmp/kosul/rapor.txt"""
import os, glob, numpy as np, pandas as pd
OUT = "/tmp/kosul"; os.makedirs(OUT, exist_ok=True); out = []
def oku(ad):
    x = pd.concat([pd.read_parquet(f"{d}/{ad}.parquet") for d in ("/tmp/tk/kripto", "/tmp/kb/kripto_bekletme")])
    return x
def saat(x):
    t = x.acilis_zamani.astype("int64").to_numpy(); x = x.assign(t=np.where(t > 1e14, t // 10**6, t // 1000) // 3600 * 3600)
    return x.drop_duplicates(["sembol", "t"])
P = saat(oku("perp_1h")); S = saat(oku("spot_1h"))
F = oku("funding"); F["t"] = F.calc_time.astype("int64") // 1000; F = F.drop_duplicates(["sembol", "t"])
MAL_EB = 2 * (0.0010 + 0.0005 + 2 * 0.0005)          # E/B gidiş-dönüş: spot taker + perp taker + her bacak kayma, iki yön = %0,50
YARI = pd.Timestamp("2025-01-01").timestamp()
def ozet(ad, x, ek=""):
    if not len(x): out.append(f"  {ad}: olay yok"); return False
    a, b = x[x.t < YARI].net, x[x.t >= YARI].net
    aday = len(x) >= 15 and x.net.mean() >= 0.005 and (x.net > 0).mean() >= 0.60 and len(a) and len(b) and a.mean() > 0 and b.mean() > 0
    out.append(f"  {ad}: n {len(x)}, net ort %{x.net.mean()*100:+.2f}, medyan %{x.net.median()*100:+.2f}, pozitif %{(x.net>0).mean()*100:.0f}, en kötü %{x.net.min()*100:+.1f} | "
               f"2022–24 %{a.mean()*100:+.2f} (n {len(a)}) · 2025–26 %{b.mean()*100:+.2f} (n {len(b)}){ek} → {'ADAY' if aday else 'aday değil'}")
    return aday
adaylar = []
# ---------- E ve B ----------
seriler = {}
for s in sorted(set(P.sembol) & set(S.sembol)):
    p = P[P.sembol == s].set_index("t"); sp = S[S.sembol == s].set_index("t")
    d = pd.DataFrame({"pc": p.kapanis.astype(float), "sc": sp.kapanis.astype(float)}).dropna().sort_index()
    f = F[F.sembol == s].set_index("t").last_funding_rate.astype(float).sort_index()
    seriler[s] = (d, f)
def taşıma(d, f, giris_i, cikis_kosul, azami_saat):
    """giris_i: d içindeki giriş satırı (kapanış). cikis_kosul(j) True olan ilk j satırının ERTESİ satırında çık."""
    t = d.index.values; te = t[giris_i] + 3600
    j = giris_i + 1
    while j < len(d) - 1 and t[j] - t[giris_i] < azami_saat * 3600:
        if cikis_kosul(j): j += 1; break
        j += 1
    tx = t[j] + 3600
    fon = f[(f.index > te) & (f.index <= tx)].sum()
    r = (d.sc.iloc[j] / d.sc.iloc[giris_i] - 1) - (d.pc.iloc[j] / d.pc.iloc[giris_i] - 1) + fon - MAL_EB
    return j, dict(t=te, net=r, fon=fon, baz=(d.sc.iloc[j] / d.sc.iloc[giris_i] - 1) - (d.pc.iloc[j] / d.pc.iloc[giris_i] - 1), saat=(tx - te) / 3600)
out.append("E) Uç fonlama taşıması (spot al + perp sat; tek ödeme ≥ θ; çıkış son ödeme < %0,03 ya da 30 gün; maliyet %0,50)")
for th in (0.0010, 0.0020):
    X = []
    for s, (d, f) in seriler.items():
        t = d.index.values; serbest = 0
        tetik = f[f >= th]
        for tp in tetik.index:
            i = np.searchsorted(t, (tp // 3600) * 3600)  # ödemenin olduğu saat (kapanışı tp'den sonra)
            if i >= len(d) - 2 or t[i] < serbest: continue
            fo = f
            def kosul(j, fo=fo, t=t):
                son = fo[fo.index <= t[j] + 3600]
                return len(son) and son.iloc[-1] < 0.0003
            j, r = taşıma(d, f, i, kosul, 30 * 24); r["coin"] = s; X.append(r); serbest = t[j] + 3600
    X = pd.DataFrame(X)
    if len(X): out.append(f"     (fonlama ort %{X.fon.mean()*100:+.2f}, baz değişimi ort %{X.baz.mean()*100:+.2f}, süre medyan {X.saat.median():.0f} s, coin {X.coin.nunique()})")
    if ozet(f"θ_f %{th*100:.2f}", X if len(X) else pd.DataFrame(columns=["t", "net"])): adaylar.append(f"E θ {th}")
out.append("B) Uç baz yakınsaması (spot al + perp sat; baz ≥ θ_b; çıkış baz ≤ %0,1 ya da 7 gün; fonlama dahil; maliyet %0,50)")
neg = []
for th in (0.005, 0.010):
    X = []
    for s, (d, f) in seriler.items():
        baz = (d.pc / d.sc - 1).values; t = d.index.values; i = 0
        while i < len(d) - 3:
            if baz[i] >= th:
                j, r = taşıma(d, f, i + 1, lambda j, baz=baz: baz[j] <= 0.001, 7 * 24); r["coin"] = s; r["baz_giris"] = baz[i + 1]; X.append(r); i = j + 1; continue
            if th == 0.005 and baz[i] <= -th: neg.append((s, t[i], baz[i]))
            i += 1
    X = pd.DataFrame(X)
    if len(X): out.append(f"     (giriş anı baz ort %{X.baz_giris.mean()*100:+.2f}, baz yakınsama kazancı ort %{X.baz.mean()*100:+.2f}, fonlama %{X.fon.mean()*100:+.2f}, süre medyan {X.saat.median():.0f} s)")
    if ozet(f"θ_b %{th*100:.1f}", X if len(X) else pd.DataFrame(columns=["t", "net"])): adaylar.append(f"B θ {th}")
out.append(f"  betimsel: negatif uç baz (≤ −%0,5) saat sayısı {len(neg)}, coin {len(set(n[0] for n in neg))}; en uç: " + ", ".join(f"{a} {pd.to_datetime(b, unit='s'):%Y-%m-%d %H} %{c*100:.1f}" for a, b, c in sorted(neg, key=lambda z: z[2])[:4]))
# ---------- L ----------
out.append("L) Tasfiye imzalı sert saatlik hareket sonrası tepki (saatlik perp getirisi ±%4 VE aynı saatte OI ≥ %2 düşüş; kontrol: OI düşüşü < %0,5; maliyet %0,36)")
LX = []
for f_ in sorted(glob.glob("/tmp/tr/trend/metrik_*.parquet")):
    s = f_.split("metrik_")[1][:-8]
    m = pd.read_parquet(f_)[["t", "sum_open_interest"]].dropna().drop_duplicates("t").set_index("t").sum_open_interest.sort_index()
    p = P[P.sembol == s].set_index("t").sort_index(); po = p.acilis.astype(float); pc = p.kapanis.astype(float)
    oi0 = m.reindex(p.index, method="ffill"); oi1 = m.reindex(p.index + 3600 - 300, method="ffill")
    r = (pc / po - 1).values; oc = (oi1.values / oi0.values - 1); t = p.index.values; po_v = po.values
    for i in range(len(p) - 25):
        if not np.isfinite(oc[i]) or abs(r[i]) < 0.04: continue
        yon = -int(np.sign(r[i])); grup = "olay" if oc[i] <= -0.02 else ("kontrol" if oc[i] > -0.005 else None)
        if grup is None: continue
        for H in (4, 24):
            if i + 1 + H >= len(p): continue
            gir = po_v[i + 1] * (1 + 0.001 * yon); cik = po_v[i + 1 + H] * (1 - 0.001 * yon)
            LX.append(dict(coin=s, t=t[i], yon_hareket=-yon, grup=grup, H=H, net=yon * (cik / gir - 1) - 0.0016, r=r[i], oi=oc[i]))
LX = pd.DataFrame(LX)
def tekil(x, H):  # aynı coinde pozisyon süresince yeni olay alınmaz
    x = x.sort_values("t"); tut = []; son = {}
    for row in x.itertuples():
        if row.t >= son.get(row.coin, -1): tut.append(row.Index); son[row.coin] = row.t + 3600 * (H + 1)
    return x.loc[tut]
for yh, ad in ((-1, "L− (sert düşüş → long)"), (1, "L+ (sert yükseliş → short)")):
    for H in (4, 24):
        x = LX[(LX.yon_hareket == yh) & (LX.H == H)]
        o, k = tekil(x[x.grup == "olay"], H), tekil(x[x.grup == "kontrol"], H)
        fark = o.net.mean() - k.net.mean() if len(o) and len(k) else np.nan
        a = ozet(f"{ad}, h {H}", o, ek=f" | kontrol n {len(k)} ort %{k.net.mean()*100:+.2f} → fark %{fark*100:+.2f}")
        if a and fark > 0: adaylar.append(f"L {yh} h{H}")
# ---------- betimsel: trend bulgusunun rejime göre ----------
try:
    T = pd.read_parquet("/tmp/trend3/islemler.parquet"); T = T[T.strat.str.contains("-4s-A-")]
    T["brut"] = T.net + 0.0016 + np.where(T.neden.isin([0, 1]), 0.0005, 0)
    out.append("Betimsel — 4 s ATR trend brüt getiri (bp) rejime göre (oynaklık × trend):")
    g = T.groupby(["rejim_oyn", "rejim_trend"]).brut.agg(["mean", "size"])
    for (a, b), v in g.iterrows(): out.append(f"  oynaklık {a}, trend {b}: {v['mean']*1e4:+.1f} bp (n {int(v['size']):,})")
except Exception as e:
    out.append(f"betimsel trend: {e}")
out.append(f"\nADAYLAR: {adaylar if adaylar else 'YOK'}")
print("\n".join(out)); open(f"{OUT}/rapor.txt", "w").write("\n".join(out))

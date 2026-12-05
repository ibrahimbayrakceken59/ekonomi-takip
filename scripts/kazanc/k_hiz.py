"""K-HIZ-1 analizi (ön kayıt: docs/on_kayit_hiz_2026_12.md). Girdi: HIZ_DIZIN (perp1m_*, prim1m_*), /tmp/tr/trend/metrik_*USDT.parquet (OI 5 dk)."""
import glob, os, numpy as np, pandas as pd
DZ = os.environ.get("HIZ_DIZIN", "/tmp/hiz/hiz"); out = []; YARI = pd.Timestamp("2025-01-01").timestamp(); adaylar = []
def satir(ad, x, ek="", esik=0.005, poz=0.55, nmin=30):
    if not len(x): out.append(f"  {ad}: olay yok"); return False
    a, b = x[x.t < YARI].net, x[x.t >= YARI].net
    ok = len(x) >= nmin and x.net.mean() >= esik and (x.net > 0).mean() >= poz and len(b) > 0 and b.mean() > 0
    out.append(f"  {ad}: n {len(x)}, net ort %{x.net.mean()*100:+.2f}, medyan %{x.net.median()*100:+.2f}, pozitif %{(x.net>0).mean()*100:.0f} | "
               f"2022–24 %{a.mean()*100:+.2f} (n {len(a)}) · 2025–26 %{b.mean()*100:+.2f} (n {len(b)}){ek}")
    return ok
# ---------- L-dk ----------
out.append("L-dk) 5 dk'da ±%2,5 hareket + aynı kovada OI ≥ %1 düşüş; 2 dk gecikmeli ters giriş; maliyet ~%0,36")
L = []
for c in ("BTC", "ETH", "BNB", "SOL", "XRP", "DOGE"):
    f = f"{DZ}/perp1m_{c}.parquet"
    if not os.path.exists(f): continue
    p = pd.read_parquet(f).drop_duplicates("t").set_index("t").sort_index()
    m = pd.read_parquet(f"/tmp/tr/trend/metrik_{c}USDT.parquet")[["t", "sum_open_interest"]].dropna().drop_duplicates("t").set_index("t").sum_open_interest.sort_index()
    m = m[m.index % 300 == 0]
    t5 = m.index.values; oi = m.values
    o = p.o.reindex(t5); c4 = p.c.reindex(t5 + 240)
    oi_son = m.reindex(t5 + 300).values
    r = (c4.values / o.values - 1); oc = oi_son / oi - 1
    po = p.o
    for i in np.where(np.isfinite(r) & np.isfinite(oc) & (np.abs(r) >= 0.025))[0]:
        grup = "olay" if oc[i] <= -0.01 else ("kontrol" if oc[i] > -0.002 else None)
        if grup is None: continue
        yon = -int(np.sign(r[i])); tg = int(t5[i] + 300 + 120)
        for h in (15, 60):
            a, b = po.get(tg), po.get(tg + 60 * h)
            if a is None or b is None or not np.isfinite(a) or not np.isfinite(b): continue
            gir = a * (1 + 0.001 * yon); cik = b * (1 - 0.001 * yon)
            L.append(dict(coin=c, t=t5[i], hareket=-yon, grup=grup, h=h, net=yon * (cik / gir - 1) - 0.0016))
L = pd.DataFrame(L)
def tekil(x, h):
    x = x.sort_values("t"); tut, son = [], {}
    for r_ in x.itertuples():
        if r_.t >= son.get(r_.coin, -1): tut.append(r_.Index); son[r_.coin] = r_.t + 300 + 120 + 60 * h
    return x.loc[tut]
if len(L):
    for hy, ad in ((-1, "L− düşüş → long"), (1, "L+ yükseliş → short")):
        for h in (15, 60):
            x = L[(L.hareket == hy) & (L.h == h)]; ol, ko = tekil(x[x.grup == "olay"], h), tekil(x[x.grup == "kontrol"], h)
            fark = ol.net.mean() - ko.net.mean() if len(ol) and len(ko) else np.nan
            if satir(f"{ad}, h {h} dk", ol, ek=f" | kontrol n {len(ko)} ort %{ko.net.mean()*100:+.2f} → fark %{fark*100:+.2f}") and fark > 0: adaylar.append(f"L {hy} h{h}")
# ---------- B-dk ----------
out.append("B-dk) prim endeksi 1 dk ≥ θ; giriş 2 dk sonra (o dakikanın kapanış primi), çıkış prim ≤ %0,1 ya da 24 s; maliyet %0,50")
for th in (0.005, 0.010):
    X = []; sure = []
    for f in sorted(glob.glob(f"{DZ}/prim1m_*.parquet")):
        c = f.split("prim1m_")[1][:-8]
        p = pd.read_parquet(f).drop_duplicates("t").sort_values("t"); t = p.t.values; pc = p.c.values; ph = p.h.values
        i = 0
        while i < len(p) - 3:
            if pc[i] >= th:
                k = i + 2
                if k >= len(p) or t[k] - t[i] != 120: i += 1; continue
                gir = pc[k]; j = k + 1; lim = t[k] + 86400
                while j < len(p) and pc[j] > 0.001 and t[j] < lim: j += 1
                j = min(j, len(p) - 1)
                X.append(dict(coin=c, t=t[i], prim_tetik=pc[i], prim_giris=gir, prim_cikis=pc[j], dk=(t[j] - t[k]) / 60, net=gir - pc[j] - 0.005))
                # tetikten sonra prim kaç dakika eşik üstünde kaldı (betimsel)
                q = i
                while q < len(p) and pc[q] >= th: q += 1
                sure.append((t[q - 1] - t[i]) / 60 + 1 if q > i else 1)
                i = j + 1; continue
            i += 1
    X = pd.DataFrame(X)
    if len(X): out.append(f"     tetik primi ort %{X.prim_tetik.mean()*100:.2f}, 2 dk sonra giriş primi ort %{X.prim_giris.mean()*100:.2f}, eşik üstü süre medyan {np.median(sure):.0f} dk, "
                          f"çıkışa kadar medyan {X.dk.median():.0f} dk, coin {X.coin.nunique()}")
    if satir(f"θ %{th*100:.1f}", X, esik=0.003, poz=0.60): adaylar.append(f"B θ{th}")
out.append(f"\nADAYLAR: {adaylar if adaylar else 'YOK'}")
print("\n".join(out)); open(f"{DZ}/rapor.txt", "w").write("\n".join(out))

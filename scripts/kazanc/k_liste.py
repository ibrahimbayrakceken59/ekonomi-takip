"""K-LİSTE-1 analizi (ön kayıt: docs/on_kayit_liste_2026_12.md). Girdi: LISTE_DIZIN/olay_*.parquet, olaylar.csv. Çıktı: rapor (stdout + LISTE_DIZIN/rapor.txt)"""
import glob, os, numpy as np, pandas as pd
DZ = os.environ.get("LISTE_DIZIN", "/tmp/liste/liste")
MAL = 0.0010 + 0.0012 + 0.0010 + 0.0010   # Binance taker + BtcTurk taker + ağ ücreti + USDT/TRY dönüşüm
KAY = 0.0005
TH = (0.03, 0.05, 0.10); DT = (30, 60)
out = []; ol = pd.read_csv(f"{DZ}/olaylar.csv"); sat = []
for f in sorted(glob.glob(f"{DZ}/olay_*.parquet")):
    c = f.split("olay_")[1][:-8]; d = pd.read_parquet(f).sort_index()
    d = d[d.bn_c.notna() & d.ut_c.notna() & (d.c > 0)]
    if len(d) < 60: continue
    t0 = d.index.min(); p = d.c / (d.bn_c * d.ut_c) - 1
    def p_at(m):
        x = p[(p.index >= t0 + 60 * m)]; return float(x.iloc[0]) if len(x) else np.nan
    ilk_saat = d[d.index < t0 + 3600]
    r = dict(coin=c, t0=pd.to_datetime(t0, unit="s"), yil=pd.to_datetime(t0, unit="s").year, p1=p_at(1), p15=p_at(15), p60=p_at(60), p240=p_at(240), p1440=p_at(1440),
             p4320=p_at(4300), pmax_1s=float(p[p.index < t0 + 3600].max()), hacim_1s_tl=float((ilk_saat.v * ilk_saat.c).sum()))
    for th in TH:
        for dtm in DT:
            ad = f"net_{int(th*100)}_{dtm}"; pen = p[(p.index < t0 + 86400)]
            gir = pen[pen >= th]
            if not len(gir): r[ad] = np.nan; continue
            m = gir.index[0]
            if m not in d.index: r[ad] = np.nan; continue
            alis_usdt = d.loc[m, "bn_h"] * (1 + KAY)
            cik = d[d.index >= m + 60 * dtm]
            if not len(cik): r[ad] = np.nan; continue
            k = cik.index[0]; satis_tl = cik.loc[k, "l"] * (1 - KAY); ut = cik.loc[k, "ut_h"] if np.isfinite(cik.loc[k, "ut_h"]) else cik.loc[k, "ut_c"]
            r[ad] = satis_tl / ut / alis_usdt - 1 - MAL   # TL → USDT'ye USDT/TRY yükseğiyle geri dönüş (kötümser)
    sat.append(r)
X = pd.DataFrame(sat)
out.append(f"K-LİSTE-1 — olay (Binance'te önceden işlem gören, verisi olan): {len(X)}; Binance'te önceden olmayan listeleme: {int((ol.get('binance_once', pd.Series()) == 0).sum())}")
if len(X):
    q = lambda s: f"ort %{s.mean()*100:+.2f}, medyan %{s.median()*100:+.2f}, n {s.notna().sum()}"
    out.append("Prim p(t) = BtcTurk / (Binance × USDTTRY) − 1:")
    for col, ad in (("p1", "+1 dk"), ("p15", "+15 dk"), ("p60", "+1 s"), ("p240", "+4 s"), ("p1440", "+24 s"), ("p4320", "+72 s"), ("pmax_1s", "ilk saat en yüksek")):
        out.append(f"  {ad}: {q(X[col])}")
    out.append(f"  ilk saat hacmi (TL) medyan {X.hacim_1s_tl.median():,.0f}, %25 {X.hacim_1s_tl.quantile(.25):,.0f}")
    out.append("Strateji (ilk 24 s'te p ≥ θ ilk dakika; Binance yüksekten al, Δ dk sonra BtcTurk düşükten sat; maliyet %0,42 + kayma):")
    for th in TH:
        for dtm in DT:
            s = X[f"net_{int(th*100)}_{dtm}"].dropna()
            if not len(s): out.append(f"  θ %{int(th*100)}, Δ {dtm} dk: olay yok"); continue
            yar = " | ".join(f"{a}: %{s[X.loc[s.index, 'yil'].isin(y)].mean()*100:+.2f} (n {int(X.loc[s.index, 'yil'].isin(y).sum())})" for a, y in (("2023–24", [2023, 2024]), ("2025–26", [2025, 2026])))
            out.append(f"  θ %{int(th*100)}, Δ {dtm} dk: n {len(s)}, net ort %{s.mean()*100:+.2f}, medyan %{s.median()*100:+.2f}, pozitif %{(s>0).mean()*100:.0f}, en kötü %{s.min()*100:+.1f} | {yar}")
    s = X["net_5_60"].dropna(); h = X.loc[s.index, "hacim_1s_tl"].median() if len(s) else np.nan
    yar_ok = len(s) and all(s[X.loc[s.index, "yil"].isin(y)].mean() > 0 for y in ([2023, 2024], [2025, 2026]))
    aday = len(s) >= 15 and s.mean() >= 0.02 and (s > 0).mean() >= 0.60 and yar_ok and h >= 1e6
    out.append(f"ADAY ÖLÇÜTÜ (θ %5, Δ 60): n {len(s)} ≥ 15, ort ≥ %2, pozitif ≥ %60, iki yarı > 0, ilk saat hacmi medyan ≥ 1 mn TL → {'ADAY' if aday else 'ADAY DEĞİL'}")
    out.append("En büyük ilk saat primleri: " + ", ".join(f"{r.coin} %{r.pmax_1s*100:.0f}" for r in X.nlargest(8, "pmax_1s").itertuples()))
    X.to_csv(f"{DZ}/olay_ozet.csv", index=False)
print("\n".join(out)); open(f"{DZ}/rapor.txt", "w").write("\n".join(out))

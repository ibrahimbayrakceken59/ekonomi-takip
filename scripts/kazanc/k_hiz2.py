"""K-HIZ-2 (ön kayıt: docs/on_kayit_hiz_2026_12.md §K-HIZ-2). Duran perp satış limit emri endeks×(1+θ); dolumdan 1 dk sonra spot koruma; prim ≤ %0,1'de çıkış."""
import os, numpy as np, pandas as pd
DZ = os.environ.get("HIZ_DIZIN", "/tmp/hiz/hiz"); YARI = pd.Timestamp("2025-01-01").timestamp(); out = []; MAL = 0.0002 + 0.0005 + 0.0010 * 2
for th in (0.0075, 0.015):
    X = []
    for c in ("BTC", "ETH", "BNB", "SOL", "XRP", "DOGE"):
        p = pd.read_parquet(f"{DZ}/perp1m_{c}.parquet").drop_duplicates("t").set_index("t")
        q = pd.read_parquet(f"{DZ}/prim1m_{c}.parquet").drop_duplicates("t").set_index("t")
        d = p[["c"]].join(q[["h", "c"]].rename(columns={"h": "ph", "c": "pc"}), how="inner").sort_index()
        t = d.index.values; pc = d.c.values; prc = d.pc.values; prh = d.ph.values; I = pc / (1 + prc)
        i = 1
        while i < len(d) - 3:
            if prh[i] >= th and t[i] - t[i - 1] == 60 and t[i + 1] - t[i] == 60:
                F = I[i - 1] * (1 + th)                       # dolum: önceki dakika kapanış endeksi × (1+θ)
                H = I[i + 1] * 1.0005                         # koruma: m+1 kapanışında spot al
                j = i + 2; lim = t[i] + 86400
                while j < len(d) - 1 and prc[j] > 0.001 and t[j] < lim: j += 1
                Pc = pc[j] * 1.0005; Is = I[j] * 0.9995
                net = (F - Pc) / F + (Is - H) / H - MAL
                X.append(dict(coin=c, t=t[i], net=net, prim_dolum=th, koruma_kaymasi=(H / I[i - 1] - 1), dk=(t[j] - t[i]) / 60))
                i = j + 1; continue
            i += 1
    X = pd.DataFrame(X)
    if not len(X): out.append(f"θ %{th*100:.2f}: olay yok"); continue
    a, b = X[X.t < YARI].net, X[X.t >= YARI].net
    ok = len(X) >= 30 and X.net.mean() >= 0.003 and (X.net > 0).mean() >= 0.60 and len(b) and b.mean() > 0
    out.append(f"θ %{th*100:.2f}: n {len(X)}, net ort %{X.net.mean()*100:+.2f}, medyan %{X.net.median()*100:+.2f}, pozitif %{(X.net>0).mean()*100:.0f}, en kötü %{X.net.min()*100:+.1f}; "
               f"dolum→koruma endeks kayması ort %{X.koruma_kaymasi.mean()*100:+.2f}; süre medyan {X.dk.median():.0f} dk | 2022–24 %{a.mean()*100:+.2f} (n {len(a)}) · "
               f"2025–26 %{b.mean()*100:+.2f} (n {len(b)}, medyan %{b.median()*100:+.2f}) → {'ADAY' if ok else 'aday değil'}")
    out.append("   yıllara göre: " + ", ".join(f"{y}: %{v*100:+.2f} (n {n})" for (y, v), n in zip(X.groupby(pd.to_datetime(X.t, unit='s').dt.year).net.mean().items(), X.groupby(pd.to_datetime(X.t, unit='s').dt.year).size())))
    out.append("   coinlere göre: " + ", ".join(f"{k}: %{v*100:+.2f} (n {n})" for (k, v), n in zip(X.groupby('coin').net.mean().items(), X.groupby('coin').size())))
print("\n".join(out)); open(f"{DZ}/rapor_hiz2.txt", "w").write("\n".join(out))

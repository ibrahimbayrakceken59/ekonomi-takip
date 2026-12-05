"""K-TREND-1 (5 Aralık 2026, İbrahim'in sorusu: "BTC sert düşünce sistem neden short trenine bindirmedi?").
Izgara veriye bakmadan sabitlendi; tüm hücreler raporlanır. Veri: K-KRIPTO-1 keşif (Binance USDT-M perp 1 s, 20 sembol, 2022-01–2026-06).
A) Sert harekete katıl: saat kapanışında son 24 s getirisi ≤ −X (short) / ≥ +X (long, ayna), X ∈ {%5, %8}; giriş sonraki saat açılışı,
   tutma H ∈ {24, 72} s; pozisyondayken yeni giriş yok. 2 yön × 2 X × 2 H = 8 hücre.
B) Zaman serisi momentumu: günlük (00 UTC) son L gün getirisi işaretinde 1 gün pozisyon, L ∈ {7, 30}; yalnız işaret değişince maliyet. 2 hücre.
Maliyet: taker %0,05 + kayma %0,02 her yön; fonlama gerçek oranlarla (short alır, long öder).
Çıktı: docs/kisa_sonuc_2026_12.md'ye elle aktarılır."""
import numpy as np, pandas as pd

KL = "/tmp/tk/kripto"
p = pd.read_parquet(f"{KL}/perp_1h.parquet", columns=["acilis_zamani", "acilis", "kapanis", "sembol"])
p["t"] = (p["acilis_zamani"] // 1000 // 3600 * 3600).astype("int64")
f = pd.read_parquet(f"{KL}/funding.parquet")
f["t"] = (f["calc_time"] // 1000 // 3600 * 3600).astype("int64")
M = 0.0007
out = []


def fon_toplam(fs, t0, t1):  # [t0, t1) arasında ödenen fonlama oranları toplamı
    i, j = np.searchsorted(fs[0], [t0, t1])
    return fs[1][i:j].sum()


A = []
for s, g in p.groupby("sembol"):
    g = g.drop_duplicates("t").set_index("t").sort_index()
    g = g.reindex(np.arange(g.index[0], g.index[-1] + 3600, 3600)).ffill()
    ac, kp = g["acilis"].to_numpy(), g["kapanis"].to_numpy(); T = g.index.to_numpy()
    r24 = np.full(len(kp), np.nan); r24[24:] = kp[24:] / kp[:-24] - 1
    ff = f[f.sembol == s].sort_values("t"); fs = (ff["t"].to_numpy(), ff["last_funding_rate"].to_numpy())
    for yon in (-1, 1):
        for X in (0.05, 0.08):
            for H in (24, 72):
                i = 24
                while i < len(kp) - H - 1:
                    if (yon == -1 and r24[i] <= -X) or (yon == 1 and r24[i] >= X):
                        g0, g1 = ac[i + 1], ac[i + 1 + H]
                        brut = yon * (g1 / g0 - 1)
                        fon = -yon * fon_toplam(fs, T[i + 1], T[i + 1 + H])  # long öder (+oran), short alır
                        A.append((s, yon, X, H, T[i + 1], brut, brut + fon - 2 * M))
                        i += 1 + H
                    else:
                        i += 1
A = pd.DataFrame(A, columns=["sembol", "yon", "X", "H", "t", "brut", "net"])
A["gun"] = A["t"] // 86400
out.append("A) Sert harekete katıl (işlem başı, maliyet+fonlama sonrası; t = giriş gününe kümeli)")
for (yon, X, H), g in A.groupby(["yon", "X", "H"]):
    gd = g.groupby("gun")["net"].mean()
    b = g[g.sembol == "BTCUSDT"]
    out.append(f"  {'SHORT' if yon < 0 else 'LONG '} X {X:.0%} H {H}s: işlem {len(g)}, brüt {g.brut.mean():+.4f}, net {g.net.mean():+.4f}, "
               f"isabet {(g.net > 0).mean():.2f}, t {gd.mean() / (gd.std() / np.sqrt(len(gd))):.2f} | BTC: {len(b)} işlem, net {b.net.mean():+.4f}"
               + " | yıllara göre net " + " ".join(f"{y}:{v:+.3f}" for y, v in g.groupby(pd.to_datetime(g.t, unit='s').dt.year)["net"].mean().items()))

out.append("B) Zaman serisi momentumu (günlük, yıllık getiri; maliyet+fonlama sonrası)")
for L in (7, 30):
    R = []
    for s, g in p.groupby("sembol"):
        g = g.drop_duplicates("t").set_index("t").sort_index()
        d = g[g.index % 86400 == 0]["acilis"]
        r = d.pct_change().shift(-1)  # gün içi getiri (bugün açılış → yarın açılış)
        sig = np.sign(d / d.shift(L) - 1)
        ff = f[f.sembol == s].copy(); ff["g"] = ff["t"] // 86400 * 86400
        fg = ff.groupby("g")["last_funding_rate"].sum().reindex(d.index).fillna(0).shift(-1)
        net = sig * r - sig * fg - sig.diff().abs().fillna(0) * M
        R.append(pd.DataFrame({"sembol": s, "net": net, "brut": sig * r}).dropna())
    R = pd.concat(R)
    for ad, x in (("20 sembol eşit ağırlık", R.groupby(level=0)["net"].mean()), ("yalnız BTC", R[R.sembol == "BTCUSDT"]["net"])):
        yil = x.mean() * 365; t = x.mean() / (x.std() / np.sqrt(len(x)))
        yillik = x.groupby(pd.to_datetime(x.index, unit="s").year).sum()
        out.append(f"  L {L} gün, {ad}: yıllık {yil:+.1%}, t {t:.2f}, Sharpe {x.mean() / x.std() * np.sqrt(365):.2f} | yıllar " +
                   " ".join(f"{k}:{v:+.0%}" for k, v in yillik.items()))
print("\n".join(out))

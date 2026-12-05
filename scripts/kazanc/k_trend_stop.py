"""K-TREND-2 (5 Aralık 2026, İbrahim: "long ve short, düzgün stop loss ile, belli sermayeyle 10/100 işlem sonra ne olur?").
Izgara sonuçtan önce sabit (K-TREND-1 stop'suz sonucu biliniyordu; bu ayrı bir aile olarak sicile yazıldı):
- Sinyal: son 24 s getirisi ≤ −%5 → SHORT, ≥ +%5 → LONG (iki yön birlikte). Giriş sonraki saat açılışı.
- Stop S ∈ {%2, %4}; kâr al ∈ {yok, 2×S}; en çok 72 s tutma. Saatlik yüksek/düşük stop'u geçerse stop fiyatından (açılış stop'un
  ötesindeyse açılıştan = boşluk riski) + ek %0,10 kayma ile çıkış. Aynı saatte hem stop hem kâr al değerse stop sayılır (kötümser).
- Maliyet: taker %0,05 + kayma %0,02 her yön; gerçek fonlama.
- Sermaye: 10.000 $; işlem başı risk sermayenin %1'i ve %2'si (pozisyon = risk / S), kaldıraç tavanı 3×.
  Tek seferde tek pozisyon (20 sembolün tamamında ilk gelen sinyal), kronolojik.
- 10 ve 100 işlemlik sonuç: gerçek sıradan alınan tüm ardışık 10'lu / 100'lü pencerelerin dağılımı (rastgele karıştırma değil).
Veri: K-KRIPTO-1 keşif (Binance perp 1 s, 2022-01–2026-06) + ayrıca yalnız BTC."""
import numpy as np, pandas as pd

KL = "/tmp/tk/kripto"
p = pd.read_parquet(f"{KL}/perp_1h.parquet", columns=["acilis_zamani", "acilis", "yuksek", "dusuk", "kapanis", "sembol"])
p["t"] = (p["acilis_zamani"] // 1000 // 3600 * 3600).astype("int64")
f = pd.read_parquet(f"{KL}/funding.parquet"); f["t"] = (f["calc_time"] // 1000 // 3600 * 3600).astype("int64")
M, EK, X, HMAX = 0.0007, 0.0010, 0.05, 72
seriler = {}
for s, g in p.groupby("sembol"):
    g = g.drop_duplicates("t").set_index("t").sort_index()
    g = g.reindex(np.arange(g.index[0], g.index[-1] + 3600, 3600)).ffill()
    ff = f[f.sembol == s].sort_values("t")
    seriler[s] = (g.index.to_numpy(), g["acilis"].to_numpy(), g["yuksek"].to_numpy(), g["dusuk"].to_numpy(), g["kapanis"].to_numpy(),
                  ff["t"].to_numpy(), ff["last_funding_rate"].to_numpy())


def islem_getir(s, i, yon, S, TP):
    T, ac, yk, ds, kp, ft, fr = seriler[s]
    g0 = ac[i + 1]; stop = g0 * (1 - yon * S); hedef = g0 * (1 + yon * TP) if TP else None
    for k in range(i + 1, min(i + 1 + HMAX, len(ac))):
        if k > i + 1 and ((yon > 0 and ac[k] <= stop) or (yon < 0 and ac[k] >= stop)):
            cik, neden = ac[k], "stop-boşluk"; break
        if (yon > 0 and ds[k] <= stop) or (yon < 0 and yk[k] >= stop):
            cik, neden = stop, "stop"; break
        if hedef and ((yon > 0 and yk[k] >= hedef) or (yon < 0 and ds[k] <= hedef)):
            cik, neden = hedef, "kâr al"; break
    else:
        k = min(i + 1 + HMAX, len(ac) - 1); cik, neden = ac[k], "süre"
    brut = yon * (cik / g0 - 1)
    a, b = np.searchsorted(ft, [T[i + 1], T[k]]); fon = -yon * fr[a:b].sum()
    net = brut + fon - 2 * M - (EK if neden.startswith("stop") else 0)
    return T[i + 1], T[k], k, net, neden


def sinyaller(semboller):
    L = []
    for s in semboller:
        T, ac, yk, ds, kp, *_ = seriler[s]
        r24 = np.full(len(kp), np.nan); r24[24:] = kp[24:] / kp[:-24] - 1
        for i in np.where(np.abs(r24) >= X)[0]:
            if i + 2 < len(ac): L.append((T[i], s, i, int(np.sign(r24[i]))))
    return sorted(L)


def simule(semboller, S, TP):
    serbest, I = 0, []
    for t, s, i, yon in sinyaller(semboller):
        if t < serbest: continue
        giris, cikis, k, net, neden = islem_getir(s, i, yon, S, TP)
        I.append((giris, s, yon, net, neden)); serbest = cikis
    return pd.DataFrame(I, columns=["t", "sembol", "yon", "net", "neden"])


def sermaye(net, S, risk):
    kald = min(risk / S, 3.0)
    return np.cumprod(1 + kald * net)


out = []
for evren, sem in (("20 sembol", list(seriler)), ("yalnız BTC", ["BTCUSDT"])):
    for S in (0.02, 0.04):
        for TP in (None, 2 * S):
            I = simule(sem, S, TP)
            n = I["net"].to_numpy()
            satir = (f"{evren} | stop %{S*100:.0f}, kâr al {'yok' if TP is None else f'%{TP*100:.0f}'}: {len(I)} işlem "
                     f"({pd.to_datetime(I.t.min(), unit='s'):%Y-%m}→{pd.to_datetime(I.t.max(), unit='s'):%Y-%m}), "
                     f"long {int((I.yon > 0).sum())}/short {int((I.yon < 0).sum())}, isabet %{(n > 0).mean()*100:.0f}, "
                     f"işlem başı ort %{n.mean()*100:+.2f} (long %{I[I.yon>0].net.mean()*100:+.2f}, short %{I[I.yon<0].net.mean()*100:+.2f}), "
                     f"çıkış: " + ", ".join(f"{k} {v}" for k, v in I.neden.value_counts().items()))
            out.append(satir)
            for risk in (0.01, 0.02):
                e = sermaye(n, S, risk) * 10000
                tepe = np.maximum.accumulate(e); dd = (e / tepe - 1).min()
                yil = (I.t.max() - I.t.min()) / 86400 / 365
                parca = [f"   risk %{risk*100:.0f} (pozisyon sermayenin {min(risk/S,3):.2f}×'i): 10.000 $ → tüm dönem sonu {e[-1]:,.0f} $ "
                         f"(yıllık %{((e[-1]/10000)**(1/yil)-1)*100:+.1f}), en derin düşüş %{dd*100:.0f}"]
                for N in (10, 100):
                    if len(n) < N: continue
                    lg = np.log1p(min(risk / S, 3) * n); c = np.concatenate([[0], np.cumsum(lg)])
                    w = 10000 * np.exp(c[N:] - c[:-N])
                    parca.append(f"{N} işlem sonra: medyan {np.median(w):,.0f} $, kötü %5 {np.percentile(w,5):,.0f} $, iyi %5 {np.percentile(w,95):,.0f} $, "
                                 f"zarar olasılığı %{(w < 10000).mean()*100:.0f}")
                out.append(" | ".join(parca))
print("\n".join(out))
open("/tmp/trend_stop.txt", "w").write("\n".join(out))

"""K-TREND-3 açıklamaları (GPT'nin 5 Aralık soruları 2, 3, 5). Yeni strateji/parametre YOK; mevcut işlem listesi ve motor.
(2) Olay: sembol başına tek pozisyon, kronolojik — BTC için tüm geçmişten çalışan motorun olay penceresindeki pozisyonları.
(3) İstatistik evreni (tüm işlemler) ile portföy evreni (alınan işlemler) farkı: atlama nedenleri ve alınan/atlanan beklentisi.
(5) D55-4 s ailesinin farkı: brüt R, maliyetin R cinsinden yükü, kuyruk katkısı, tutma süresi, sembol/yıl tutarlılığı."""
import sys, heapq, numpy as np, pandas as pd
out = []
T = pd.read_parquet("/tmp/trend3/islemler.parquet")
ARALIK = pd.Timestamp("2026-12-01").value // 10**9

# ---------- (3) ----------
def portfoy_neden(x, risk=0.01, maxrisk=0.05, maxnom=3.0, BAS=1000.0):
    x = x.sort_values("t_giris"); eq = BAS; acik = []; an = ar = 0.0
    neden = np.full(len(x), "alındı", dtype=object); iflas = False
    for j, (tg, tc, sp, net) in enumerate(zip(x.t_giris.to_numpy(), x.t_cikis.to_numpy(), x.stop_pct.to_numpy(), x.net.to_numpy())):
        while acik and acik[0][0] <= tg:
            c, nom, rk, nt = heapq.heappop(acik); eq += nom * nt; an -= nom; ar -= rk
        if iflas or eq <= 0:
            iflas = True; neden[j] = "sermaye bitti"; continue
        rk = risk * eq
        if ar + rk > maxrisk * eq + 1e-9: neden[j] = "toplam risk %5 dolu"; continue
        nom = rk / sp; kalan = maxnom * eq - an
        if nom > kalan:
            if kalan < 0.1 * nom: neden[j] = "nominal 3× dolu"; continue
            nom = kalan; rk = nom * sp; neden[j] = "alındı (küçültülmüş)"
        heapq.heappush(acik, (tc, nom, rk, net)); an += nom; ar += rk
    return neden


T2 = T[T.t_giris < ARALIK].copy()
out.append(f"(3) Tüm işlem kaydı {len(T):,}; Aralık 2026 (olay, testte kullanılmadı) {int((T.t_giris >= ARALIK).sum()):,}; "
           f"test evreni {len(T2):,}")
N = []
for ad, x in T2.groupby("strat"):
    x = x.sort_values("t_giris").copy(); x["neden"] = portfoy_neden(x); N.append(x)
N = pd.concat(N)
ozet = N.groupby("neden").agg(islem=("R", "size"), R=("R", "mean"))
out.append("  atlama nedenleri (152 strateji toplamı):\n" + ozet.to_string())
al = N.neden.str.startswith("alındı")
out.append(f"  alınan {al.sum():,} işlem ort R {N[al].R.mean():+.4f} | atlanan {(~al).sum():,} ort R {N[~al].R.mean():+.4f}")
s = N.groupby("strat").apply(lambda g: pd.Series({"tum_R": g.R.mean(), "alinan_R": g[g.neden.str.startswith('alındı')].R.mean(),
                                                    "alinan_pay": g.neden.str.startswith('alındı').mean(),
                                                    "iflas_pay": (g.neden == 'sermaye bitti').mean()}), include_groups=False)
out.append(f"  strateji başına: alınan payı medyan %{s.alinan_pay.median()*100:.0f}; 'sermaye bitti' ile kesilen strateji {int((s.iflas_pay > 0).sum())}; "
           f"tüm-işlem R ile alınan-işlem R korelasyonu {s[['tum_R','alinan_R']].corr().iloc[0,1]:.3f}; "
           f"işaret farklı olan strateji {int((np.sign(s.tum_R) != np.sign(s.alinan_R)).sum())}")
s.round(4).to_csv("/tmp/trend3/evren_karsilastirma.csv")

# ---------- (5) ----------
out.append("\n(5) Aile karşılaştırması (temel 112 strateji; brüt R ≈ (net + maliyet)/stop; maliyet R = maliyet/stop)")
B = T2[~T2.strat.str.contains(r"\+")].copy()
B["aile"] = B.strat.str.extract(r"^([A-Z0-9]+-\d)s")[0] + "s-" + B.strat.str.split("-").str[2]
mal = 0.0016 + np.where(B.neden.isin([0, 1]), 0.0005, 0)
B["maliyet_R"] = mal / B.stop_pct; B["brut_R"] = B.R + B.maliyet_R
B["tutma_s"] = (B.t_cikis - B.t_giris) / 3600
rows = []
for a, g in B.groupby("aile"):
    q = g.R.quantile(0.95); kuy = g[g.R >= q].R.sum() / g.R.abs().sum()
    yil = g.groupby(pd.to_datetime(g.t_giris, unit="s").dt.year).R.mean()
    sem = g.groupby("sembol").R.mean()
    rows.append({"aile": a, "işlem": len(g), "stop_%": g.stop_pct.median() * 100, "tutma_saat": g.tutma_s.median(),
                 "brüt_R": g.brut_R.mean(), "maliyet_R": g.maliyet_R.mean(), "net_R": g.R.mean(),
                 "IS": g[g.donem == "IS"].R.mean(), "OOS1": g[g.donem == "OOS1"].R.mean(), "OOS2": g[g.donem == "OOS2"].R.mean(),
                 "en_iyi_%5_payı": kuy, "pozitif_yıl": f"{int((yil > 0).sum())}/{len(yil)}", "pozitif_sembol": f"{int((sem > 0).sum())}/{len(sem)}",
                 "short_R": g[g.yon < 0].R.mean(), "long_R": g[g.yon > 0].R.mean()})
A = pd.DataFrame(rows).sort_values("net_R", ascending=False)
pd.set_option("display.width", 250)
out.append(A.round(3).to_string(index=False))
# D55-4s içinde: aynı işlemi D20-4s de alıyor mu? (D55 sinyalleri D20'nin alt kümesi mi) ve kazancın kaynağı
d55 = B[B.aile == "D55-4s-A"]; d20 = B[B.aile == "D20-4s-A"]
out.append(f"\n  D55-4s-A: işlemlerin %{(d55.R > 3).mean()*100:.1f}'i > 3R; bunlar net R toplamının %{d55[d55.R > 3].R.sum()/d55.R.sum()*100:.0f}'i "
           f"(toplam net R {d55.R.sum():.0f}). D20-4s-A: %{(d20.R > 3).mean()*100:.1f}, toplam {d20.R.sum():.0f}.")
for a in ("D55-4s-A", "D20-4s-A", "D55-1s-A"):
    g = B[B.aile == a]
    tr = g.groupby(g.strat.str.split("-").str[-1]).agg(brut=("brut_R", "mean"), mal=("maliyet_R", "mean"), net=("R", "mean"))
    out.append(f"  {a} çıkışlara göre brüt/maliyet/net R: " + "; ".join(f"{k} {r.brut:+.3f}/{r.mal:.3f}/{r.net:+.3f}" for k, r in tr.iterrows()))

# ---------- (2) ----------
src = open("/home/claude/repo/scripts/kazanc/k_trend3.py").read()
src = src[:src.index("TUM = []")].replace("@njit(cache=True)", "@njit")
sys.argv = ["x", "/tmp/tk/kripto", "/tmp/ek", "/tmp/tr/trend"]
g = {"__name__": "acik"}; exec(compile(src, "k_trend3", "exec"), g)
btc = g["VERI"]["BTCUSDT"].copy()
sp = pd.read_parquet("/tmp/tr/trend/btc_1m_spot.parquet"); t = sp.acilis_zamani.astype("int64").to_numpy()
sp["t"] = np.where(t > 1e14, t // 10**6, t // 1000); sp = sp[sp.t >= btc.index.max() + 3600]
hs = sp.groupby(sp.t // 3600 * 3600).agg(o=("acilis", "first"), h=("yuksek", "max"), l=("dusuk", "min"), c=("kapanis", "last"),
                                          v=("hacim", "sum"), bv=("alici_hacim", "sum"))
btc = pd.concat([btc, hs[sp.groupby(sp.t // 3600 * 3600).size() == 60]])
SON = btc.c.iloc[-1]; IST = 3 * 3600
P0 = pd.Timestamp("2026-12-02 12:00").value // 10**9  # pencere başı (UTC) = 15:00 TSİ
out.append(f"\n(2) Olay, sembol başına tek pozisyon, kronolojik (BTC; motor 2022'den beri kesintisiz çalıştırıldı; pencere 2 Ara 15:00 – 5 Ara 02:59 TSİ;"
           f" açık kalan pozisyon {SON:,.0f} ile değerlendi). 1.000 $, işlem başı %1 risk, yalnız BTC.")
R_TUM = []
for (gr, tf) in g["GIRIS"]:
    G = g["zaman_dilimi"](btc, tf).copy(); G["atr"] = g["atr"](G.h.to_numpy(), G.l.to_numpy(), G.c.to_numpy())
    sL, sS, tbL, tbS = g["isaretler"](G, gr, 20 if gr == "D20" else 55)
    idx = G.index.to_numpy()
    for st in ("F", "A"):
        for cad, ck, R in g["CIKIS"]:
            fix = 0.02 if tf == 1 else 0.04
            r = g["sim"](G.o.to_numpy(), G.h.to_numpy(), G.l.to_numpy(), G.c.to_numpy(), G.atr.to_numpy(), np.asarray(sL, np.bool_),
                         np.asarray(sS, np.bool_), np.asarray(tbL, np.bool_), np.asarray(tbS, np.bool_), 0 if st == "F" else 1, fix, ck, R, 200, False)
            son_cikis = idx[int(r[-1][1])] if r else idx[0]
            # motor açık pozisyonu döndürmez: son kapanıştan sonra ilk sinyal hâlâ açıksa ekle
            ek = []
            j0 = np.searchsorted(idx, son_cikis)
            for i in range(j0, len(idx) - 1):
                if sL[i] or sS[i]:
                    ek.append((i, len(idx) - 1, 1 if sL[i] else -1, G.o.iloc[i + 1], SON,
                               fix * G.o.iloc[i + 1] if st == "F" else 2 * G.atr.iloc[i], -1)); break
            parca = []
            for (i0, k1, d0, E, X, dist, nd) in list(r) + ek:
                tg = idx[int(i0) + 1]
                tc = idx[min(int(k1), len(idx) - 1)] + (0 if nd in (4, 5) else tf * 3600)
                if tc <= P0: continue
                if tg < P0:  # pencereye açık girildi: pencere başı fiyatından itibaren
                    E2 = btc.c.asof(P0 - 3600) if hasattr(btc.c, "asof") else E
                    etiket = "önceden açık"
                else:
                    E2 = E; etiket = "yeni"
                net = d0 * (X / E2 - 1) - (0.0016 if etiket == "yeni" else 0.0008) - (0.0005 if nd in (0, 1) else 0)
                parca.append((etiket, d0, tg, X, net, dist / E, nd))
            eq = 1000.0
            for (et, d0, tg, X, net, sp_, nd) in parca:
                eq *= 1 + min(0.01 / sp_, 3.0) * net
            R_TUM.append({"strat": f"{gr}-{tf}s-{st}-{cad}", "pozisyon": len(parca),
                          "önceden_açık": sum(1 for p in parca if p[0] == "önceden açık"),
                          "yön": "/".join("S" if p[1] < 0 else "L" for p in parca),
                          "net_toplam_%": sum(p[4] for p in parca) * 100, "1000$→": eq})
E = pd.DataFrame(R_TUM)
E.to_csv("/tmp/trend3/olay_kronolojik.csv", index=False)
out.append(f"  112 strateji: pencerede pozisyonu olan {int((E.pozisyon > 0).sum())}; 1.000 $ → medyan {E['1000$→'].median():,.1f} $, "
           f"min {E['1000$→'].min():,.1f}, max {E['1000$→'].max():,.1f}; kazanan {int((E['1000$→'] > 1000).sum())}, kaybeden {int((E['1000$→'] < 1000).sum())}")
out.append("  Aile özeti (14 çıkış varyantı üzerinden, 1.000 $ → son):")
E["giris"] = E.strat.str.rsplit("-", n=2).str[0]
for gi, x in E.groupby("giris", sort=False):
    out.append(f"    {gi}: medyan {x['1000$→'].median():,.1f} $ (min {x['1000$→'].min():,.1f}, max {x['1000$→'].max():,.1f}); pozisyon sayısı {x.pozisyon.min()}–{x.pozisyon.max()}; "
               f"yönler örnek: {x.yön.iloc[0]}")
print("\n".join(out))
open("/tmp/trend3/acik.txt", "w").write("\n".join(out))

"""K-NÖTR-1 analizi (ön kayıt: docs/on_kayit_notr_2026_12.md). Girdi: NOTR_DIZIN (vade.csv, kitap_goruntu.csv, fon.csv, mum.csv). Çıktı: rapor.txt"""
import os, itertools, numpy as np, pandas as pd
DZ = os.environ.get("NOTR_DIZIN", "/tmp/notr/notr"); out = []

# ---------- A ----------
A = pd.read_csv(f"{DZ}/vade.csv")
A["brut_yuzde"] = A.fut_bid / A.spot_ask - 1; A["net_yuzde"] = A.brut_yuzde - 0.0030
A["net_yillik"] = A.net_yuzde * 365 / A.gun; A["orta_baz_yillik"] = ((A.fut_bid + A.fut_ask) / (A.spot_ask + A.spot_bid) - 1) * 365 / A.gun
out.append("A) Vade bazı — spot al (satış tarafı, 1.000 $ yürüyüş) + vadeli sat (alış tarafı); maliyet %0,30; vadeye kadar kilitli")
for r in A.sort_values(["coin", "gun"]).itertuples():
    out.append(f"  {r.mekan} {r.sozlesme}: {r.gun:.0f} gün | orta baz yıllık %{r.orta_baz_yillik*100:.1f} | gerçekleştirilebilir net %{r.net_yuzde*100:+.2f} → yıllık %{r.net_yillik*100:+.1f} | doluluk {r.doluluk:.2f}")
aday_A = A[(A.gun <= 120) & (A.net_yillik >= 0.10) & (A.doluluk >= 0.999)]
out.append(f"  ADAY (≤120 gün, net yıllık ≥ %10, tam doluluk): {len(aday_A)} → {'ADAY: ' + ', '.join(aday_A.sozlesme) if len(aday_A) else 'YOK'}")

# ---------- B ----------
B = pd.read_csv(f"{DZ}/kitap_goruntu.csv"); M = 0.0024; sat = []
for (g, c), x in B.groupby(["goruntu", "coin"]):
    x = x.set_index("mekan")
    for m1, m2 in itertools.permutations(x.index, 2):
        orta = (x.loc[m1, "en_iyi_al"] + x.loc[m1, "en_iyi_sat"]) / 2
        sat.append(dict(goruntu=g, coin=c, cift=f"{m1}>{m2}", fark=(x.loc[m1, "sat"] - x.loc[m2, "al"]) / orta, orta_fark=((x.loc[m1, "en_iyi_al"] + x.loc[m1, "en_iyi_sat"]) - (x.loc[m2, "en_iyi_al"] + x.loc[m2, "en_iyi_sat"])) / 2 / orta))
X = pd.DataFrame(sat)
out.append(f"\nB) Çapraz borsa perp — {X.goruntu.nunique()} görüntü × {X.coin.nunique()} coin × {X.cift.nunique()} yönlü borsa çifti; maliyet eşiği %0,24")
out.append(f"  uygulanabilir fark (A'da sat − B'de al, 1.000 $): medyan %{X.fark.median()*100:.3f}, %99 %{X.fark.quantile(.99)*100:.3f}, en büyük %{X.fark.max()*100:.3f}; > eşik oranı %{(X.fark > M).mean()*100:.2f}")
out.append(f"  orta fiyat farkı |medyan| %{X.orta_fark.abs().median()*100:.3f} (kâğıt üstü; uygulanabilir değil)")
kalici = []
for (c, cf), x in X.sort_values("goruntu").groupby(["coin", "cift"]):
    v = (x.fark > M).astype(int).values; run = max((len(list(g)) for k, g in itertools.groupby(v) if k == 1), default=0)
    if (x.fark > M).mean() >= 0.01 and run >= 3: kalici.append(f"{c} {cf} (görüntü %{(x.fark > M).mean()*100:.0f}, ardışık {run}, ort fark %{x.fark[x.fark > M].mean()*100:.2f})")
out.append(f"  ADAY (≥ %1 görüntü ve ≥ 3 ardışık): {', '.join(kalici) if kalici else 'YOK'}")
eniyi = X.groupby(["coin", "cift"]).fark.mean().sort_values(ascending=False).head(5)
out.append("  ortalama uygulanabilir farkı en yüksek 5 çift: " + ", ".join(f"{c} {cf} %{v*100:.3f}" for (c, cf), v in eniyi.items()))

# ---------- C ----------
F = pd.read_csv(f"{DZ}/fon.csv"); K = pd.read_csv(f"{DZ}/mum.csv")
T0 = int(pd.Timestamp("2026-09-01", tz="UTC").timestamp()); T1 = int(pd.Timestamp("2026-12-01", tz="UTC").timestamp())
W = np.arange(T0, T1, 8 * 3600)
def pencere(f):  # (w, w+8h] ödemelerin toplamı
    idx = np.searchsorted(W, f.t.values, side="left") - 1
    return pd.Series(f.oran.values, index=idx).groupby(level=0).sum().reindex(range(len(W)))
fon = {(m, c): pencere(x) for (m, c), x in F[(F.t > T0) & (F.t <= T1 + 8 * 3600)].groupby(["mekan", "coin"])}
fiy = {(m, c): x.drop_duplicates("t").set_index("t").c.sort_index() for (m, c), x in K.groupby(["mekan", "coin"])}
out.append(f"\nC) Borsalar arası fonlama farkı, 2026-09-01 – 11-30, {len(W)} pencere (8 s); fonlama serisi {len(fon)}, fiyat serisi {len(fiy)}")
ozet = {}
for th in (0.20, 0.40):
    islemler = []
    for c in sorted(F.coin.unique()):
        for v1, v2 in (("Binance", "OKX"), ("Binance", "Gate"), ("OKX", "Gate")):
            if (v1, c) not in fon or (v2, c) not in fon or (v1, c) not in fiy or (v2, c) not in fiy: continue
            s = (fon[(v1, c)] - fon[(v2, c)]); kapsam = s.notna().mean()
            if kapsam < 0.9: continue
            s = s.fillna(0.0).values; poz = 0; acik = None
            for i in range(3, len(W)):
                s3 = s[i - 3:i].mean() * 3 * 365
                if poz == 0 and abs(s3) >= th:
                    poz = int(np.sign(s3)); acik = dict(i=i, birikim=0.0)
                elif poz != 0 and (np.sign(s3) != poz or abs(s3) < th / 2):
                    islemler.append((c, v1, v2, poz, acik["i"], i, acik["birikim"])); poz = 0
                if poz != 0: acik["birikim"] += poz * s[i]
            if poz != 0: islemler.append((c, v1, v2, poz, acik["i"], len(W) - 1, acik["birikim"]))
    sat = []
    for c, v1, v2, poz, i0, i1, fonl in islemler:
        p1, p2 = fiy[(v1, c)], fiy[(v2, c)]
        def oran(t):
            a = p1.asof(t); b = p2.asof(t); return a / b - 1 if a and b and np.isfinite(a) and np.isfinite(b) else np.nan
        b0, b1 = oran(W[i0]), oran(W[i1])
        fiyat = -poz * (b1 - b0) if np.isfinite(b0) and np.isfinite(b1) else np.nan
        net = fonl + (fiyat if np.isfinite(fiyat) else 0.0) - 0.0020
        sat.append(dict(coin=c, cift=f"{v1}-{v2}", gun=(i1 - i0) * 8 / 24, fonlama=fonl, fiyat=fiyat, net=net))
    Y = pd.DataFrame(sat); ozet[th] = Y
    if not len(Y): out.append(f"  θ %{int(th*100)}: işlem yok"); continue
    yil = Y.net.sum() / (2 * Y.gun.sum() / 365)
    out.append(f"  θ %{int(th*100)}: işlem {len(Y)}, ort süre {Y.gun.mean():.1f} gün; işlem başı (nominal %) fonlama {Y.fonlama.mean()*100:+.3f}, fiyat farkı değişimi {Y.fiyat.mean()*100:+.3f}, "
               f"maliyet −0,200 → net {Y.net.mean()*100:+.3f}; pozitif %{(Y.net>0).mean()*100:.0f}; sermaye (2× nominal) üzerinden yıllık net %{yil*100:+.1f}")
    out.append("     çiftlere göre net ort %: " + ", ".join(f"{k} {v*100:+.3f} (n {n})" for (k, v), n in zip(Y.groupby('cift').net.mean().items(), Y.groupby('cift').size())))
Y = ozet.get(0.20, pd.DataFrame())
aday_C = len(Y) >= 20 and Y.net.mean() > 0 and (Y.net > 0).mean() >= 0.60 and Y.net.sum() / (2 * Y.gun.sum() / 365) >= 0.10 if len(Y) else False
out.append(f"  ADAY (θ %20: n ≥ 20, net > 0, pozitif ≥ %60, yıllık ≥ %10): {'ADAY' if aday_C else 'YOK'}")
# fonlama farkının kendisi (kâğıt üstü) — betimsel
ust = []
for c in sorted(F.coin.unique()):
    for v1, v2 in (("Binance", "OKX"), ("Binance", "Gate"), ("OKX", "Gate")):
        if (v1, c) in fon and (v2, c) in fon:
            d = (fon[(v1, c)] - fon[(v2, c)]).dropna(); ust.append(dict(c=c, cift=f"{v1}-{v2}", ort_yillik=d.mean() * 1095, mutlak_yillik=d.abs().mean() * 1095))
U = pd.DataFrame(ust)
out.append(f"  betimsel: pencere başı fonlama farkı |ort| yıllık medyan %{U.mutlak_yillik.median()*100:.1f}, en büyük {U.nlargest(3, 'mutlak_yillik').apply(lambda r: f'{r.c} {r.cift} %{r.mutlak_yillik*100:.0f}', axis=1).tolist()}")
print("\n".join(out)); open(f"{DZ}/rapor.txt", "w").write("\n".join(out))

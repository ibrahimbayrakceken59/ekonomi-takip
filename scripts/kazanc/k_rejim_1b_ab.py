"""K-REJİM-1b keşif karşılaştırmaları (GPT 5 Ara, A ve B; ayrıca 1.746/1.754 mutabakatı). Yeni model/parametre YOK; aynı katsayılar,
maliyetler ve portföy kuralları. Sonradan seçilen alt kümeler DOĞRULAMA KANITI DEĞİLDİR (keşif).
A) Portföy alt kümeleri: 4 trend / PB+EMAX / yalnız tepki / 5 strateji.  B) Skor büyüklüğü–gerçekleşen R ilişkisi; eş zamanlı sinyallerde
öncelik: mevcut (strateji adı sırası) / skor sırası / rastgele sıra."""
import numpy as np, pandas as pd
from scipy import stats
src = open("/home/claude/repo/scripts/kazanc/k_rejim_1b.py").read()
g = {"__name__": "ab"}; exec(compile(src[:src.index("SEC = W[W.al]")], "k_rejim_1b", "exec"), g)
W, portfoy = g["W"], g["portfoy"]
rng = np.random.default_rng(23)
KES = pd.Timestamp("2026-12-01")
out = []


def ozet(x, sira=None, mal_kat=1.0):
    if sira is not None:  # öncelik: aynı t_giris içinde verilen sıra; portfoy() t_giris+strat'e göre sıralar → strat alanını sıra anahtarıyla değiştir
        x = x.assign(strat_gercek=x.strat, strat=sira)
    r = g["portfoy"](x, mal_kat=mal_kat)
    e = r["mtm"][r["mtm"].index < KES]
    yil = (e.index[-1] - e.index[0]).days / 365.25
    yg = e.resample("YE").last(); yg = yg / pd.concat([pd.Series([1000.0]), yg.iloc[:-1]]).values - 1
    return {"son_mtm": e.iloc[-1], "yillik": (e.iloc[-1] / 1000) ** (1 / yil) - 1, "dd": (e / e.cummax() - 1).min(),
            "islem": len(r["islem"]), "son_kapali": r["son"], "yillar": " ".join(f"{i.year}:{v*100:+.0f}%" for i, v in yg.items()),
            "neden": r["neden"], "r": r}


SEC = W[W.al]
TREND = ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"]
out.append("A) Portföy alt kümeleri (seçilen sinyaller, 1b kuralları, MTM; KEŞİF — sonradan seçilmiş alt kümeler kanıt değil)")
for ad, x in (("5 strateji (mevcut)", SEC), ("4 trend", SEC[SEC.strat.isin(TREND)]), ("PB + EMAX", SEC[SEC.strat.isin(["PB-4s-A-TR", "EMAX-4s-A-TR"])]),
              ("yalnız tepki", SEC[SEC.strat == "TEPKI-24s"])):
    o = ozet(x); m15 = ozet(x, mal_kat=1.5); m2 = ozet(x, mal_kat=2.0)
    out.append(f"  {ad}: sinyal {len(x):,}, alınan {o['islem']:,} → {o['son_mtm']:,.0f} $ (yıllık %{o['yillik']*100:+.1f}, MTM düşüş %{o['dd']*100:.0f}); "
               f"maliyet ×1,5 {m15['son_mtm']:,.0f} $, ×2 {m2['son_mtm']:,.0f} $ | yıllar {o['yillar']}")
    out.append(f"      atlama: " + ", ".join(f"{k} {v:,}" for k, v in o["neden"].items()))
# boşalan risk kapasitesi: 4 trend portföyünde, 5'li portföyde tepki yüzünden atlanmış trend sinyallerinden kaç tanesi alındı
o5 = ozet(SEC); o4 = ozet(SEC[SEC.strat.isin(TREND)])
A5 = o5["r"]["islem"]; A4 = o4["r"]["islem"]
k5 = set(zip(A5.tg, A5.sembol, A5.strat)); k4 = set(zip(A4.tg, A4.sembol, A4.strat))
ek = A4[[(a, b, c) not in k5 for a, b, c in zip(A4.tg, A4.sembol, A4.strat)]]
cik = A5[(A5.strat != "TEPKI-24s").to_numpy() & np.array([(a, b, c) not in k4 for a, b, c in zip(A5.tg, A5.sembol, A5.strat)])]
out.append(f"  Boşalan kapasite: 4 trend portföyü 5'liden {len(ek):,} ek trend işlemi aldı (bunların toplam katkısı {(ek.nom*ek.net).sum():+,.0f} $, "
           f"ort net %{ek.net.mean()*100:+.2f}); 5'lide alınıp 4'lüde alınmayan trend işlemi {len(cik):,} (katkı {(cik.nom*cik.net).sum():+,.0f} $)")
yil_ek = ek.groupby(pd.to_datetime(ek.tg, unit="s").dt.year).apply(lambda d: (d.nom * d.net).sum(), include_groups=False)
out.append("  Ek trend işlemlerinin yıllara göre katkısı: " + " ".join(f"{k}:{v:+.0f}$" for k, v in yil_ek.items()))

# B) skor büyüklüğü
out.append("\nB) Skor büyüklüğü – gerçekleşen R (walk-forward tahminleri, örneklem dışı)")
for ad, x in W.groupby("strat"):
    rho = stats.spearmanr(x.tahmin, x.R).statistic
    q = pd.qcut(x.tahmin, 5, labels=False, duplicates="drop")
    kov = x.groupby(q).agg(t=("tahmin", "mean"), R=("R", "mean"))
    egim = np.polyfit(x.tahmin, x.R, 1)[0]
    out.append(f"  {ad}: Spearman {rho:+.3f}; gerçekleşen/tahmin eğimi {egim:+.2f}; beşte birler (tahmin→gerçekleşen R): " +
               " ".join(f"{r.t:+.2f}→{r.R:+.2f}" for _, r in kov.iterrows()))
x = W[W.al]
out.append(f"  Seçilenler içinde (skor>0): Spearman {stats.spearmanr(x.tahmin, x.R).statistic:+.3f}; stratejiler arası: " +
           " | ".join(f"{a} ort skor {y.tahmin.mean():+.3f}, ort R {y.R.mean():+.3f}" for a, y in x.groupby("strat")))
# öncelik karşılaştırması
ayni = SEC.groupby("t_giris").size(); out.append(f"  Aynı saatte birden fazla seçilmiş sinyal olan saat oranı: %{(ayni > 1).mean()*100:.1f} (sinyallerin %{(SEC.t_giris.map(ayni) > 1).mean()*100:.1f}'i)")
import sys; sys.path.insert(0, "/home/claude/repo/scripts/kazanc")
from sira import sira_anahtari, gecmis_olcek  # v2 (5 Ara): metin sıralama hatası düzeltildi; tests/test_sira.py
SEC = SEC.copy()
SEC["skor_olcekli"] = gecmis_olcek(SEC.assign(ay=SEC.ay.astype(str)))  # ölçek yalnız önceki ayların tahminlerinden
sira_mevcut = SEC.strat.astype(str) + "|" + SEC.sembol.astype(str)
for ad, s in (("mevcut (strateji adı sırası, eşitlikte sembol)", sira_mevcut), ("ham skor (yüksek önce, sayısal)", sira_anahtari(SEC, "tahmin")),
              ("strateji içi geçmiş ölçekli skor (yüksek önce)", sira_anahtari(SEC.assign(s_=SEC.skor_olcekli.fillna(SEC.tahmin)), "s_"))):
    o = ozet(SEC, sira=s)
    out.append(f"  öncelik {ad}: 30 Kas MTM {o['son_mtm']:,.0f} $ (yıllık %{o['yillik']*100:+.1f}, düşüş %{o['dd']*100:.0f}), alınan {o['islem']:,}")
son = []
for b in range(100):
    s = pd.Series(rng.random(len(SEC)), index=SEC.index)
    son.append(ozet(SEC, sira=sira_anahtari(SEC.assign(rs=s), "rs"))["son_mtm"])
son = np.array(son)
out.append(f"  öncelik rastgele (100 tekrar, aynı değerleme: 30 Kas MTM): medyan {np.median(son):,.0f} $ [%5 {np.percentile(son,5):,.0f} – %95 {np.percentile(son,95):,.0f}]; "
           f"mevcut sıranın yüzdelik konumu %{(son < ozet(SEC)['son_mtm']).mean()*100:.0f}")

# mutabakat 1.746 / 1.754
r = o5["r"]; A = r["islem"]; kes = KES.value // 10**9
kap = A[A.tc <= kes]; acik = A[(A.tg < kes) & (A.tc > kes)]
e_mtm = r["mtm"][r["mtm"].index < KES]
out.append(f"\nMutabakat: kapanış özkaynağı (tüm işlemler kapandıktan sonra, son çıkış {pd.to_datetime(A.tc.max(), unit='s'):%Y-%m-%d}) {r['son']:,.2f} $ = "
           f"1.000 + Σ nominal×net ({(A.nom*A.net).sum():+,.2f}). MTM serisinin 30 Kasım 23:00 değeri {e_mtm.iloc[-1]:,.2f} $ = 1.000 + o ana kadar kapanan "
           f"{len(kap)} işlem ({(kap.nom*kap.net).sum():+,.2f}) + açık {len(acik)} pozisyonun değerlemesi ({e_mtm.iloc[-1]-1000-(kap.nom*kap.net).sum():+,.2f}). "
           f"Açık pozisyonların sonradan gerçekleşen katkısı {(acik.nom*acik.net).sum():+,.2f} $. Fark = açık pozisyonların 30 Kasım değerlemesi − sonradan gerçekleşen değerleri.")
print("\n".join(out)); open("/tmp/rejim1b/ab.txt", "w").write("\n".join(out))

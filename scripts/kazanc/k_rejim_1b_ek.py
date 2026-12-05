"""K-REJİM-1b ek ölçümler (GPT 5 Ara maddeleri 6 ve 10). Yeni model/parametre yok.
(6) Canlı v2'nin 4 s'te bir çalışması nedeniyle kaçırılan tepki sinyali oranı ve gecikmeli girişin etkisi.
(10) Seçici portföyde stratejilerin toplam net kazanca katkısı (trend / tepki ayrı). Strateji seçimi için kanıt DEĞİL."""
import os, numpy as np, pandas as pd
src = open("/home/claude/repo/scripts/kazanc/k_rejim_1b.py").read()
g = {"__name__": "ek"}; exec(compile(src[:src.index("# ---------- portföy ----------")], "k_rejim_1b", "exec"), g)
W, hazir, sim_tek = g["W"], g["hazir"], g["sim_tek"]
out = []
# (10)
A = pd.read_csv("/tmp/rejim1b/portfoy_secilen_islemler.csv"); A["kz"] = A.nom * A.net
k = A.groupby("strat").agg(islem=("kz", "size"), kazanc=("kz", "sum"), isabet=("net", lambda x: (x > 0).mean()), ort_net=("net", "mean"))
k["pay"] = k.kazanc / k.kazanc.sum()
out.append("(10) Seçici portföy (1b), stratejilere göre toplam net katkı ($; bileşik değil, işlem anındaki nominal × net):")
out.append(k.round(4).to_string())
tr = A[A.strat != "TEPKI-24s"]; tp = A[A.strat == "TEPKI-24s"]
out.append(f"  trend toplam {tr.kz.sum():+.0f} $ ({len(tr)} işlem) | tepki toplam {tp.kz.sum():+.0f} $ ({len(tp)} işlem) | toplam {A.kz.sum():+.0f} $")
# (6)
T = W[W.strat == "TEPKI-24s"].copy()
T["saat_kapanis"] = ((T.t_giris) // 3600) % 24  # giriş = sinyal mumu kapanışı
yakalanan = T.saat_kapanis.isin([0, 4, 8, 12, 16, 20])
out.append(f"\n(6) Tepki sinyalleri (tarihsel, bağımsız): {len(T):,}; v2'nin yakalayabildiği (sinyal kapanışı 4 s çalıştırma saatinde) %{yakalanan.mean()*100:.1f}; "
           f"seçilenlerde %{yakalanan[T.al].mean()*100:.1f}. Yakalanan seçilen ort R {T.R[T.al & yakalanan].mean():+.3f} | kaçan seçilen {T.R[T.al & ~yakalanan].mean():+.3f}")
for d in (0, 1, 2, 3):
    R_ = []
    for s, x in T[T.al].groupby("sembol"):
        G1 = hazir[(s, 1)]; idx = G1.index.to_numpy(); c = G1.c.to_numpy()
        ii = np.searchsorted(idx, x.t_giris.to_numpy()) - 1 + d  # sinyal mumu i (giriş i+1); d saat gecikme
        ok = (ii >= 0) & (ii + 30 < len(idx))
        ci, E, X, Dd, ND = sim_tek(G1.o.to_numpy(), G1.h.to_numpy(), G1.l.to_numpy(), c, G1.atr.to_numpy(), ii[ok].astype(np.int64),
                                   x.yon.to_numpy()[ok].astype(np.int64), 1, 0.0, 3, 24, np.zeros(len(c), np.bool_), np.zeros(len(c), np.bool_),
                                   (x.stop_pct.to_numpy()[ok] * x.E.to_numpy()[ok] / 2))
        net = x.yon.to_numpy()[ok] * (X / E - 1) - 0.0016 - np.where(np.isin(ND, [0, 1]), 0.0005, 0)
        R_.append(net / (Dd / E))
    R_ = np.concatenate(R_); R_ = R_[np.isfinite(R_)]
    out.append(f"  seçilen tepki, giriş {d} saat gecikmeli: ort R {R_.mean():+.3f} (fonlama hariç, n {len(R_):,})")
print("\n".join(out)); open("/tmp/rejim1b/ek.txt", "w").write("\n".join(out))

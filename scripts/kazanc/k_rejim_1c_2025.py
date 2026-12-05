"""K-REJİM-1c keşif: 4 trend adayının seçilmiş sinyalleri neden 2025'te kaybettirdi? (GPT 5 Ara madde 3). Yeni filtre ÜRETİLMEZ; mekanizma betimlemesi."""
import numpy as np, pandas as pd
src = open("/home/claude/repo/scripts/kazanc/k_rejim_1b.py").read()
g = {"__name__": "c"}; exec(compile(src[:src.index("SEC = W[W.al]")], "k_rejim_1b", "exec"), g)
W, btc30, OZ = g["W"], g["btc30"], g["OZ"]
TR = ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"]
X = W[W.strat.isin(TR)].copy(); X["yil"] = pd.to_datetime(X.t_giris, unit="s").dt.year
X["btc30_h"] = btc30.reindex(X.t_giris.to_numpy()).to_numpy()
X["rejim"] = pd.cut(X.btc30_h, [-9, -0.1, 0.1, 9], labels=["ayı", "yatay", "boğa"])
X["tutma_g"] = (X.t_cikis - X.t_giris) / 86400
out = []
S = X[X.al]
out.append("Seçilmiş trend sinyalleri (sinyal düzeyi, portföy yolu yok): yıl × yön ortalama R (n)")
t = S.groupby(["yil", "yon"]).R.agg(["mean", "size"]).unstack()
out.append(t.round(3).to_string())
out.append("\nSeçilmiş: yıl × BTC 30 g rejimi ortalama R (n)")
out.append(S.groupby(["yil", "rejim"], observed=True).R.agg(["mean", "size"]).unstack().round(3).to_string())
out.append("\nYıla göre: isabet, ort. kazanan R, ort. kaybeden R, stop oranı (neden 0/1), tutma günü medyanı, seçim oranı, tümü R, atlanan R")
for y, x in X.groupby("yil"):
    s = x[x.al]
    out.append(f"  {y}: isabet %{(s.R>0).mean()*100:.0f}, kazanan {s.R[s.R>0].mean():+.2f}, kaybeden {s.R[s.R<=0].mean():+.2f}, stop %{s.neden.isin([0,1]).mean()*100:.0f}, "
               f"tutma {s.tutma_g.median():.1f} g, seçim %{x.al.mean()*100:.0f} | seçilen {s.R.mean():+.3f}, tümü {x.R.mean():+.3f}, atlanan {x.R[~x.al].mean():+.3f}")
out.append("\nKazanç kuyruğu: yıl başına >3R işlem oranı ve katkısı (seçilen)")
for y, s in S.groupby("yil"):
    out.append(f"  {y}: >3R %{(s.R>3).mean()*100:.1f}, bunların toplamı {s.R[s.R>3].sum():.0f} R, geri kalanın toplamı {s.R[s.R<=3].sum():.0f} R")
# piyasa: BTC yıllık getiri, trend verimliliği ve oynaklık
b = g["SER"]["BTCUSDT"].kapanis.astype(float); b.index = pd.to_datetime(b.index, unit="s")
gun = b.resample("D").last(); lr = np.log(gun).diff()
out.append("\nBTC piyasası (günlük): yıl getirisi, yıllık oynaklık, 30 g trend verimliliği ortalaması (|30 g net| / Σ|günlük|)")
for y in (2023, 2024, 2025, 2026):
    gy = gun[gun.index.year == y]; ly = lr[lr.index.year == y]
    er = (np.log(gun).diff(30).abs() / lr.abs().rolling(30).sum())[gun.index.year == y].mean()
    out.append(f"  {y}: getiri %{(gy.iloc[-1]/gy.iloc[0]-1)*100:+.0f}, oynaklık %{ly.std()*np.sqrt(365)*100:.0f}, trend verimliliği {er:.2f}")
out.append("\nSeçilmiş sinyallerin ortalama özellikleri yıla göre (z yerine ham)")
out.append(S.groupby("yil")[["oyn_yuzdelik", "oyn_degisim", "trend_verim", "hacim24", "fon3g_y", "btc30_y", "alici24_y"]].mean().round(4).to_string())
out.append("\n2025 ayları (seçilen trend sinyali ort R, n; BTC aylık getiri)")
S25 = S[S.yil == 2025]; ay = S25.groupby(pd.to_datetime(S25.t_giris, unit="s").dt.month).R.agg(["mean", "size"])
bm = gun[gun.index.year == 2025].resample("ME").last().pct_change()
for m, r in ay.iterrows():
    out.append(f"  {m:02d}: {r['mean']:+.3f} (n {int(r['size'])}); BTC ay %{(bm.iloc[m-1] if m-1 < len(bm) else np.nan)*100:+.1f}")
print("\n".join(out)); open("/tmp/rejim1b/c2025.txt", "w").write("\n".join(out))

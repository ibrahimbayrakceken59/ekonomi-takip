"""3–4 Aralık 2026 BTC düşüşü olay incelemesi (ön kayıt: docs/on_kayit_trend_2026_12.md §olay). Strateji kanıtı DEĞİL.
Girdi: /tmp/tk/kripto (keşif 1 s), /tmp/ek (bekletme + Aralık 1–3 1 s), /tmp/tr/trend (metrik, BTC 1 dk), /tmp/trend3/islemler.parquet.
(1) Saatlik zaman çizelgesi: fiyat, hacim oranı, alıcı payı, açık pozisyon, long/short oranları (o saatin sonunda bilinen).
(2) K-TREND-3 girişlerinin olay sırasında ürettiği short sinyalleri; her biri için 14 stop×çıkış varyantının maliyet sonrası sonucu
    (açık kalanlar eldeki son fiyatla değerlenir; 4 Aralık için spot 1 dk'dan saatlik).
(3) Geçmiş benzerleri: aynı sinyal + aynı gözlenebilir koşullar (BTC 30 g < −%10, OI 24 s artışı, hacim > 1,5×) 2022-01 – 2026-11
    içindeki tüm örnekleri ve sonuçları."""
import sys, numpy as np, pandas as pd
sys.argv = ["x", "/tmp/tk/kripto"]
src = open("/home/claude/repo/scripts/kazanc/k_trend3.py").read()
src = src[:src.index("TUM = []")].replace("@njit(cache=True)", "@njit")  # yalnız fonksiyon ve hazırlık (veri okuma + göstergeler)
g = {"__name__": "olay"}
sys.argv = ["x", "/tmp/tk/kripto", "/tmp/ek", "/tmp/tr/trend"]
exec(compile(src, "k_trend3", "exec"), g)
sim, isaretler, zaman_dilimi, atr, ema, CIKIS = g["sim"], g["isaretler"], g["zaman_dilimi"], g["atr"], g["ema"], g["CIKIS"]
out = []
IST = 3 * 3600

btc = g["VERI"]["BTCUSDT"].copy()
# 4 Aralık: spot 1 dk → saatlik (yalnız çıkış/değerleme için)
sp = pd.read_parquet("/tmp/tr/trend/btc_1m_spot.parquet"); t = sp.acilis_zamani.astype("int64").to_numpy()
sp["t"] = np.where(t > 1e14, t // 10**6, t // 1000)
sp = sp[sp.t >= btc.index.max() + 3600]
if len(sp):
    hs = sp.groupby(sp.t // 3600 * 3600).agg(o=("acilis", "first"), h=("yuksek", "max"), l=("dusuk", "min"), c=("kapanis", "last"),
                                              v=("hacim", "sum"), bv=("alici_hacim", "sum"))
    hs = hs[sp.groupby(sp.t // 3600 * 3600).size() == 60]
    btc = pd.concat([btc, hs])
out.append(f"BTC saatlik veri sonu: {pd.to_datetime(btc.index.max(), unit='s')} UTC (4 Aralık kısmı spot)")

# (1) zaman çizelgesi
m = pd.read_parquet("/tmp/tr/trend/metrik_BTCUSDT.parquet").set_index("t").sort_index()
h = btc.copy(); kap = h.index + 3600
mm = m.reindex(kap - 300, method="ffill")
h["oi"] = mm["sum_open_interest"].to_numpy(); h["ls_hesap"] = mm["count_long_short_ratio"].to_numpy(); h["ls_top"] = mm["sum_toptrader_long_short_ratio"].to_numpy()
h["oi24"] = h.oi / h.oi.shift(24) - 1
sp_tum = pd.read_parquet("/tmp/tr/trend/btc_1m_spot.parquet"); tt = sp_tum.acilis_zamani.astype("int64").to_numpy()
sp_tum["t"] = np.where(tt > 1e14, tt // 10**6, tt // 1000)
sh = sp_tum.groupby(sp_tum.t // 3600 * 3600).agg(v=("hacim", "sum"), bv=("alici_hacim", "sum"))
h["vr_perp"] = (h.v / h.v.rolling(48).mean().shift(1)).to_numpy()  # geçmiş benzerleri için (perp hacmi; 2022'den beri tutarlı)
h["vr"] = (sh.v / sh.v.rolling(48).mean().shift(1)).reindex(h.index).to_numpy(); h["alici"] = (sh.bv / sh.v).reindex(h.index).to_numpy()
h["r24"] = h.c / h.c.shift(24) - 1
gun = h.c[h.index % 86400 == 0]; r30 = (gun / gun.shift(30) - 1)
h["btc30"] = r30.reindex(h.index // 86400 * 86400).to_numpy()
z = h.loc[pd.Timestamp("2026-12-02 12:00").value // 10**9: pd.Timestamp("2026-12-04 23:00").value // 10**9]
out.append("\n(1) Saatlik zaman çizelgesi (saat = İstanbul; değerler mum KAPANIŞINDA bilinen)")
out.append("(3 Aralık sonuna kadar perp, 4 Aralık spot fiyatı; hacim×/alıcı% spot 1 dk'dan, 48 saat ortalamasına oran)")
out.append("saat            açılış   kapanış  getiri  hacim×  alıcı%  OI_24s  hesap_L/S  BTC_30g")
for ti, r in z.iterrows():
    out.append(f"{pd.to_datetime(ti + IST, unit='s'):%d %b %H:%M}  {r.o:8.0f} {r.c:8.0f} {(r.c/r.o-1)*100:+6.2f}% {r.vr:5.1f} {r.alici*100:5.1f} {r.oi24*100:+6.1f}% {r.ls_hesap:6.2f} {r.btc30*100:+6.1f}%")

# (2) olay sırasındaki short sinyalleri
out.append("\n(2) Olay sırasında üretilen SHORT sinyalleri ve 14 varyantın sonucu (net %, maliyet+kayma; fonlama Aralık için arşivde yok → 0)")
son_fiyat = btc.c.iloc[-1]
for (gr, tf) in g["GIRIS"]:
    G = zaman_dilimi(btc, tf).copy(); G["atr"] = atr(G.h.to_numpy(), G.l.to_numpy(), G.c.to_numpy())
    N = 20 if gr == "D20" else 55
    sL, sS, tbL, tbS = isaretler(G, gr, N)
    idx = G.index.to_numpy()
    bas, bit = pd.Timestamp("2026-12-02 12:00").value // 10**9, pd.Timestamp("2026-12-05 00:00").value // 10**9
    adaylar = [i for i in np.where(sS)[0] if bas <= idx[i] < bit and i + 1 < len(idx)]
    if not adaylar:
        out.append(f"  {gr}-{tf}s: olay penceresinde short sinyali YOK"); continue
    for i in adaylar:
      E = G.o.iloc[i + 1]; tsig = idx[i] + tf * 3600
      sonuclar = []
      for st in ("F", "A"):
          for cad, ck, R in CIKIS:
              dist = (0.02 if tf == 1 else 0.04) * E if st == "F" else 2 * G.atr.iloc[i]
              yalniz = np.zeros(len(idx), bool); yalniz[i] = True
              r = sim(G.o.to_numpy(), G.h.to_numpy(), G.l.to_numpy(), G.c.to_numpy(), G.atr.to_numpy(), np.zeros(len(idx), bool), yalniz,
                      np.asarray(tbL, np.bool_), np.asarray(tbS, np.bool_), 0 if st == "F" else 1, 0.02 if tf == 1 else 0.04, ck, R, 200, False)
              if r:
                  _, k, d0, E_, X, dist_, nd = r[0]
                  net = -(X / E_ - 1) - 0.0016 - (0.0005 if nd in (0, 1) else 0); dur = {0: "stop", 1: "stop-boşluk", 2: "hedef", 4: "trend bozuldu", 5: "süre"}[int(nd)]
                  tc = pd.to_datetime(idx[min(int(k), len(idx) - 1)] + IST, unit="s")
                  sonuclar.append(f"{st}-{cad}: {net*100:+.1f}% ({dur} {tc:%d %H:%M}, çıkış {X:,.0f})")
              else:
                  net = -(son_fiyat / E - 1) - 0.0008
                  sonuclar.append(f"{st}-{cad}: {net*100:+.1f}% (AÇIK, son {son_fiyat:,.0f})")
      out.append(f"  {gr}-{tf}s: sinyal {pd.to_datetime(tsig + IST, unit='s'):%d %b %H:%M}, giriş {E:,.0f} (zirveden {(E/60200-1)*100:+.1f}%, 4 Ara dibinden (42.000) {(E/42000-1)*100:+.1f}%), "
                 f"ATR stop mesafesi %{2*G.atr.iloc[i]/E*100:.1f}")
      out.append("     " + " | ".join(sonuclar))

# (3) geçmiş benzerleri (K-TREND-3 işlem listesinden, BTC, olay öncesi)
T = pd.read_parquet("/tmp/trend3/islemler.parquet")
T = T[(T.sembol == "BTCUSDT") & (T.yon < 0) & (T.t_giris < pd.Timestamp("2026-12-01").value // 10**9)]
h_sig = h.copy(); h_sig.index = h_sig.index + 3600  # giriş zamanı = sinyal mumu kapanışı
out.append("\n(3) Geçmiş benzerleri: aynı short sinyali + koşullar, BTC 2022-01 – 2026-11 (giriş anında bilinen koşullar)")
for strat in ("D20-1s-A-TR", "D20-1s-F-R2", "D20-4s-A-TR", "D20-4s-A-R2", "EMAX-1s-A-TB", "D55-1s-A-TR"):
    x = T[T.strat == strat].copy()
    if not len(x): continue
    k = h_sig.reindex(x.t_giris.to_numpy())
    x["btc30"] = k.btc30.to_numpy(); x["oi24"] = k.oi24.to_numpy(); x["vr"] = k.vr_perp.to_numpy()
    gir = btc.o.reindex(x.t_giris.to_numpy()).to_numpy()
    for H in (6, 24, 72):
        x[f"r{H}"] = btc.c.reindex(x.t_giris.to_numpy() + (H - 1) * 3600).to_numpy() / gir - 1
    kosul = {"yalnız sinyal": np.ones(len(x), bool),
             "+ ayı rejimi (BTC 30g < −%10)": x.btc30 < -0.10,
             "+ ayı + OI 24 s artıyor": (x.btc30 < -0.10) & (x.oi24 > 0),
             "+ ayı + OI artıyor + hacim > 1,5×": (x.btc30 < -0.10) & (x.oi24 > 0) & (x.vr > 1.5)}
    out.append(f"  {strat}:")
    for ad, msk in kosul.items():
        y = x[np.asarray(msk)]
        if not len(y): out.append(f"    {ad}: örnek yok"); continue
        devam = (y.r24 < -0.02).mean(); geri = (y.r24 > 0).mean()
        if strat == "D20-1s-A-TR" and ad.startswith("+ ayı + OI artıyor + hacim"):
            L = y.assign(giris_tr=pd.to_datetime(y.t_giris + IST, unit="s").dt.strftime("%Y-%m-%d %H:%M"),
                         giris_fiyat=gir[np.asarray(msk)]).loc[:, ["giris_tr", "giris_fiyat", "btc30", "oi24", "vr", "net", "R", "r6", "r24", "r72"]]
            L.to_csv("/tmp/olay_benzer_D20_1s.csv", index=False)
        out.append(f"    {ad}: n {len(y)}, kural net ort {y.net.mean()*100:+.2f}% (isabet %{(y.net>0).mean()*100:.0f}, R {y.R.mean():+.2f}), "
                   f"24 s sonra düşüş sürdü (<−%2) %{devam*100:.0f}, geri döndü (>0) %{geri*100:.0f}; fiyat ort 6/24/72 s "
                   f"{-y.r6.mean()*100:+.2f}/{-y.r24.mean()*100:+.2f}/{-y.r72.mean()*100:+.2f}% (short lehine)")
print("\n".join(out))
open("/tmp/olay_aralik3.txt", "w").write("\n".join(out))

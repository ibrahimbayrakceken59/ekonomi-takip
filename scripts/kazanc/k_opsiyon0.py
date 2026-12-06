"""K-OPSİYON-0 kapı testi (ön kayıt: docs/on_kayit_kesit_2026_12.md §K-OPSİYON-0). Kısa 30 g ATM straddle, IV = DVOL (ve DVOL−2 puan:
DVOL varyans-swap benzeri olduğundan ATM IV'den genelde yüksektir), Black-Scholes delta ile günlük hedge, vadeye kadar tutulur.
Getiri: dayanak nominalinin %'si. Maliyet: giriş makası 1,5 vol puanı × vega, Deribit opsiyon ücreti %0,03×S (fiyatın %12,5'i tavanı) ×2 bacak,
uzlaşma %0,015×S×2, hedge %0,05 × |Δdelta| × S. Çıktı: /tmp/opsiyon0/rapor.txt"""
import os, numpy as np, pandas as pd
from scipy.stats import norm
OUT = os.environ.get("OPSIYON0_CIKTI", "/tmp/opsiyon0"); os.makedirs(OUT, exist_ok=True)  # 6 Ara: yollar ortam değişkeniyle (eleştiri 05-2 küçük 2)
d = pd.read_csv(os.environ.get("DVOL_CSV", "data/deribit/dvol.csv")); d["t"] = pd.to_datetime(d.t, unit="ms")
x = pd.concat([pd.read_parquet(f"{p}/perp_1h.parquet", columns=["acilis_zamani", "kapanis", "sembol"]) for p in os.environ.get("PERP_DIZINLERI", "/tmp/tk/kripto:/tmp/kb/kripto_bekletme").split(":")])
x = x[x.sembol.isin(["BTCUSDT", "ETHUSDT"])]; t = x.acilis_zamani.astype("int64").to_numpy()
x["t"] = pd.to_datetime(np.where(t > 1e14, t // 10**6, t // 1000) // 3600 * 3600, unit="s")
P = x.drop_duplicates(["t", "sembol"]).pivot(index="t", columns="sembol", values="kapanis").astype(float).sort_index()
out = []; T = 30


def bs(S, K, s, tau):
    if tau <= 0: return abs(S - K), np.sign(S - K) if S != K else 0.0, 0.0
    d1 = (np.log(S / K) + 0.5 * s * s * tau) / (s * np.sqrt(tau)); d2 = d1 - s * np.sqrt(tau)
    c = S * norm.cdf(d1) - K * norm.cdf(d2); p = c - S + K
    return c + p, 2 * norm.cdf(d1) - 1, 2 * S * norm.pdf(d1) * np.sqrt(tau)


for para, sem in (("BTC", "BTCUSDT"), ("ETH", "ETHUSDT")):
    dv = d[d.para == para].set_index("t").kapanis / 100
    g = P[sem].resample("D").last().dropna(); hr = np.log(P[sem]).diff()
    rv = hr.rolling(24 * T).std().shift(-24 * T) * np.sqrt(8760)  # sonraki 30 g gerçekleşen
    rvd = rv.resample("D").first()
    gunler = [t_ for t_ in g.index if t_ in dv.index and t_ + pd.Timedelta(days=T) <= g.index[-1] and t_ >= pd.Timestamp("2022-03-10")]
    for kay in (0.0, 0.02):
        sat = []
        for t0 in gunler:
            iv = dv[t0] - kay; S0 = g[t0]; K = S0
            prem, dlt, vega = bs(S0, K, iv, T / 365)
            yol = g[t0:t0 + pd.Timedelta(days=T)]
            hedge = 0.0; poz = -(-dlt)  # kısa straddle deltası = −dlt → hedge = +dlt adet dayanak
            poz = dlt; hk = abs(poz) * S0 * 0.0005; pnl_h = 0.0
            for i in range(1, len(yol)):
                pnl_h += poz * (yol.iloc[i] - yol.iloc[i - 1])
                tau = (T - i) / 365
                _, dn, _ = bs(yol.iloc[i], K, iv, tau) if tau > 0 else (0, 0, 0)
                hk += abs(dn - poz) * yol.iloc[i] * 0.0005; poz = dn
            ST = yol.iloc[-1]; odeme = abs(ST - K)
            ucret = 2 * min(0.0003 * S0, 0.125 * prem / 2) + 2 * 0.00015 * S0
            makas = 0.015 * vega
            pnl = prem - odeme + pnl_h - ucret - makas - hk
            sat.append(dict(t=t0, iv=iv, rv=rvd.get(t0, np.nan), brut=(prem - odeme + pnl_h) / S0, net=pnl / S0, prim=prem / S0, maliyet=(ucret + makas + hk) / S0,
                            dv_deg=dv[t0] - dv.get(t0 - pd.Timedelta(days=7), np.nan)))
        A = pd.DataFrame(sat).set_index("t"); A["vrp"] = A.iv - A.rv
        ay = A.iloc[::T]  # çakışmasız aylık
        out.append(f"\n{para}, IV = DVOL{' − 2 puan' if kay else ''}: gün {len(A)}, çakışmasız ay {len(ay)}")
        out.append(f"  VRP (IV − sonraki RV) ort {A.vrp.mean()*100:+.1f} puan, medyan {A.vrp.median()*100:+.1f}; RV > IV olan gün %{(A.vrp<0).mean()*100:.0f}")
        out.append(f"  kısa straddle delta-hedge: prim ort %{A.prim.mean()*100:.1f} S, brüt ort %{A.brut.mean()*100:+.2f} S/ay, maliyet %{A.maliyet.mean()*100:.2f}, net ort %{A.net.mean()*100:+.2f}, "
                   f"medyan %{A.net.median()*100:+.2f}; aylık (çakışmasız) Sharpe {ay.net.mean()/ay.net.std()*np.sqrt(12):.2f}, en kötü ay %{A.net.min()*100:.1f} S, en kötü %1 %{A.net.quantile(.01)*100:.1f}")
        for ad, msk in (("yarı 1 (2022-03–2024-06)", A.index < "2024-07-01"), ("yarı 2 (2024-07–)", A.index >= "2024-07-01")):
            y = A[msk]; out.append(f"    {ad}: net ort %{y.net.mean()*100:+.2f} S/ay, VRP {y.vrp.mean()*100:+.1f} puan, kayıplı gün %{(y.net<0).mean()*100:.0f}")
        out.append("  yıllar: " + " ".join(f"{yy}:{v*100:+.2f}" for yy, v in A.net.groupby(A.index.year).mean().items()))
        q = pd.qcut(A.dv_deg, 4, labels=False, duplicates="drop")
        out.append("  son 7 g DVOL değişimi çeyreklerine göre net (long opsiyon için RV>IV tahmini?): " + " ".join(f"Ç{int(k)+1}:{v*100:+.2f}" for k, v in A.net.groupby(q).mean().items()))
        gate = all(A[m].net.mean() > 0 for m in (A.index < "2024-07-01", A.index >= "2024-07-01")) and (-A.net.min() <= 10 * 3 * max(A.net.mean(), 1e-9))
        out.append(f"  KAPI: {'GEÇTİ' if gate else 'GEÇMEDİ'}")
        A.to_csv(f"{OUT}/{para}_{int(kay*100)}.csv")
print("\n".join(out)); open(f"{OUT}/rapor.txt", "w").write(__doc__ + "\n" + "\n".join(out))

"""F18 denetim (GPT, 2 Aralık 2026): orijinal ve düzeltilmiş sürümler yan yana. Sicili değiştirmez.
python f18_duzeltme.py kar.csv fiyat.csv"""
import sys, json
import numpy as np, pandas as pd
from scipy.stats import norm
MAL = 0.003
K0 = pd.read_csv(sys.argv[1]).drop_duplicates(["kod", "yil", "ay"])
F = pd.read_csv(sys.argv[2], parse_dates=["ay"]).drop_duplicates(["kod", "ay"])
P = F.pivot(index="ay", columns="kod", values="kapanis").sort_index()
Rn = P.pct_change(fill_method=None).shift(-1)
aylar = P.loc["2016-01-31":"2026-10-31"].index

def sue_tablo(dogru_ceyrek):
    K = K0.sort_values(["kod", "yil", "ay"]).copy()
    K["onceki"] = K.groupby(["kod", "yil"]).birikimli.shift(1)
    K["onceki_ay"] = K.groupby(["kod", "yil"]).ay.shift(1)
    if dogru_ceyrek:  # önceki kayıt tam 3 ay önce olmalı; değilse çeyrek hesaplanmaz
        ok = (K.ay == 3) | (K.onceki_ay == K.ay - 3)
        K = K[ok].copy()
    K["ceyrek"] = np.where(K.ay == 3, K.birikimli, K.birikimli - K.onceki)
    K = K.dropna(subset=["ceyrek"]); K["q"] = K.yil * 4 + K.ay // 3 - 1
    sat = []
    for kod, g in K.groupby("kod"):
        s = g.set_index("q").ceyrek
        s = s.reindex(range(int(s.index.min()), int(s.index.max()) + 1))
        fark = s - s.shift(4); sue = fark / fark.shift(1).rolling(8, min_periods=4).std()
        for q, v in sue.dropna().items():
            y, c = divmod(q + 1, 4)
            if c == 0: y, c = y - 1, 4
            e = {1: f"{y}-05-20", 2: f"{y}-08-20", 3: f"{y}-11-20", 4: f"{y + 1}-04-15"}[c]
            if np.isfinite(v): sat.append({"kod": kod, "erisim": pd.Timestamp(e), "sue": float(v)})
    return pd.DataFrame(sat).sort_values("erisim")

def nw(x, L=6):
    x = np.asarray(pd.Series(x).dropna(), float); n = len(x); e = x - x.mean(); v = (e @ e) / n
    for l in range(1, L + 1): v += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l]) / n
    return x.mean(), x.mean() / np.sqrt(v / n)

def kos(S, sizinti, eksik, surukle):
    """sizinti=True: orijinal (gelecek getirisi olanlar). eksik: gelecek getirisi yoksa varsayılan getiri."""
    wu, wa, wbar = pd.Series(dtype=float), pd.Series(dtype=float), None
    seri, n_eksik = [], 0
    for t in aylar:
        son = S[S.erisim <= t].groupby("kod").tail(1).set_index("kod")
        son = son[son.erisim > t - pd.Timedelta(days=200)]
        if sizinti:
            gec = [k for k in son.index if k in Rn.columns and pd.notna(Rn.at[t, k]) and pd.notna(P.at[t, k])]
        else:
            gec = [k for k in son.index if k in P.columns and pd.notna(P.at[t, k])]
        if len(gec) < 30: continue
        rk = son.loc[gec, "sue"].rank(pct=True); ust = rk[rk > 2 / 3].index; alt = rk[rk <= 1 / 3].index
        r = Rn.loc[t, gec].copy(); n_eksik += int(r.isna().sum()); r = r.fillna(eksik)
        hu = pd.Series(1 / len(ust), index=ust); ha = pd.Series(1 / len(alt), index=alt)
        if surukle:
            cu = hu.sub(wu, fill_value=0).abs().sum() * MAL; ca = ha.sub(wa, fill_value=0).abs().sum() * MAL
            gu = hu * (1 + r[ust]); wu = gu / gu.sum(); ga = ha * (1 + r[alt]); wa = ga / ga.sum()
            wu = wu[wu.index.isin(P.columns)]; wa = wa[wa.index.isin(P.columns)]
            # kaybolan (eksik) hisseler sonraki ay satılır: drift ağırlığı devirde kalır
        else:
            cu = hu.sub(wu, fill_value=0).abs().sum() * MAL; wu = hu; ca = cu
        seri.append({"ay": t, "n": len(gec), "ust": r[ust].mean() - cu, "alt": r[alt].mean() + ca, "evren": r.mean(), "cu": cu})
    D = pd.DataFrame(seri).set_index("ay")
    m, tt = nw(D.ust - D.evren); ml, tl = nw(D.ust - D.alt)
    return {"fazla_%": round(m * 100, 3), "t": round(tt, 2), "p": float(1 - norm.cdf(tt)), "uzun_kisa_%": round(ml * 100, 3), "uk_t": round(tl, 2),
            "maliyet_%": round(D.cu.mean() * 100, 3), "ay": len(D), "ort_hisse": round(D.n.mean()), "eksik_getiri_toplam": n_eksik,
            "pozitif_yil": int(sum(g.mean() > 0 for _, g in (D.ust - D.evren).groupby(D.index.year)))}

S_eski, S_yeni = sue_tablo(False), sue_tablo(True)
print("SUE gözlem: eski", len(S_eski), "düzeltilmiş", len(S_yeni))
sonuc = {}
sonuc["0_orijinal"] = kos(S_eski, True, 0.0, False)
for e in (0.0, -0.3, -1.0):
    sonuc[f"1_sizintisiz_eksik{int(e*100)}"] = kos(S_eski, False, e, False)
sonuc["2_+dogru_ceyrek(eksik0)"] = kos(S_yeni, False, 0.0, False)
sonuc["3_+suruklenen_devir(eksik0)"] = kos(S_yeni, False, 0.0, True)
sonuc["3b_tam_duzeltme_eksik-100"] = kos(S_yeni, False, -1.0, True)
for k, v in sonuc.items(): print(k, json.dumps(v, ensure_ascii=False))
json.dump(sonuc, open("data/kazanc/f18_denetim.json", "w"), ensure_ascii=False, indent=1)

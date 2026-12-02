"""F18 hayatta kalma ve eşleştirme tanısı (sicili değiştirmez). python f18_hayatta.py kar.csv fiyat.csv hayatta_dizini
- Wayback arşivinden bulunan, bugün listede olmayan şirketler (fiyat + kâr verisi bulunabilenler) evrene eklenir; çıkış ayının getirisi 0 / −%100 senaryoları.
- Büyüklük (PD) × likidite (aylık TL hacim) üçte birlik kovalarına göre eşleştirilmiş fazla getiri (kova ortalamasına göre).
- Piyasa değeri ağırlıklı, düzeltilmiş kapanışlı (temettü dahil) evren getirisi."""
import sys, json, os
import numpy as np, pandas as pd
argv = sys.argv; H = argv[3]
M = pd.read_csv(f"{H}/aylik.csv"); cikan = open(f"{H}/cikan.txt").read().split()
K = pd.concat([pd.read_csv(argv[1]), pd.read_csv(f"{H}/cikan_kar.csv")]).drop_duplicates(["kod", "yil", "ay"])
F0 = pd.read_csv(argv[2]); ek = M[M.kod.isin(cikan) & (M.alan == "HGDG_KAPANIS")].rename(columns={"t": "ay", "deger": "kapanis"})[["kod", "ay", "kapanis"]]
F = pd.concat([F0, ek]).drop_duplicates(["kod", "ay"])
K.to_csv("/tmp/_k.csv", index=False); F.to_csv("/tmp/_f.csv", index=False)
src = open(__file__.replace("f18_hayatta.py", "f18_duzeltme.py")).read().split("S_eski, S_yeni")[0]
sys.argv = [argv[0], "/tmp/_k.csv", "/tmp/_f.csv"]; exec(src); sys.argv = argv
S = sue_tablo(True)
rap = {"arsiv": json.load(open(f"{H}/ozet.json")), "cikan_aday": len(cikan), "cikan_fiyatli": int(ek.kod.nunique()),
       "cikan_karli": int(pd.read_csv(f"{H}/cikan_kar.csv").kod.nunique())}
rap["hayatta_eklenmis_eksik0"] = kos(S, False, 0.0, True); rap["hayatta_eklenmis_eksik-100"] = kos(S, False, -1.0, True)
# eşleştirme
def piv(a): x = M[M.alan == a].pivot_table(index="t", columns="kod", values="deger"); x.index = pd.to_datetime(x.index); return x.reindex(P.index)
PD, HAC = piv("PD"), piv("HGDG_HACIM_TOPLAM")
fazla_es, vw, ew = [], [], []
for t in aylar:
    son = S[S.erisim <= t].groupby("kod").tail(1).set_index("kod"); son = son[son.erisim > t - pd.Timedelta(days=200)]
    gec = [k for k in son.index if k in P.columns and pd.notna(P.at[t, k]) and k in PD.columns and pd.notna(PD.at[t, k]) and k in HAC.columns and pd.notna(HAC.at[t, k])]
    if len(gec) < 60: continue
    r = Rn.loc[t, gec].fillna(0.0); b = pd.qcut(PD.loc[t, gec].rank(method="first"), 3, labels=False) * 3 + pd.qcut(HAC.loc[t, gec].rank(method="first"), 3, labels=False)
    kova = r.groupby(b).transform("mean"); rk = son.loc[gec, "sue"].rank(pct=True); ust = rk[rk > 2 / 3].index
    fazla_es.append((t, (r[ust] - kova[ust]).mean()))
    tum = [k for k in P.columns if pd.notna(P.at[t, k]) and k in PD.columns and pd.notna(PD.at[t, k])]
    rr = Rn.loc[t, tum].fillna(0.0); w = PD.loc[t, tum] / PD.loc[t, tum].sum()
    vw.append((t, float((w * rr).sum()), float(r[ust].mean()), float(rr.mean())))
fe = pd.Series(dict(fazla_es)); m, tt = nw(fe)
V = pd.DataFrame(vw, columns=["t", "vw", "ust", "ew"]).set_index("t")
rap["buyukluk_likidite_eslesmis_fazla_brut_%"] = round(m * 100, 3); rap["eslesmis_t"] = round(tt, 2); rap["eslesmis_ay"] = len(fe)
ann = lambda s: round(((1 + s).prod() ** (12 / len(s)) - 1) * 100, 1)
rap["yillik_%"] = {"ust_brut": ann(V.ust), "ew_evren": ann(V.ew), "vw_toplam_getiri_evren": ann(V.vw)}
mv, tv = nw(V.ust - V.vw); rap["ust_eksi_vw_aylik_brut_%"] = round(mv * 100, 3); rap["ust_eksi_vw_t"] = round(tv, 2)
print(json.dumps(rap, ensure_ascii=False, indent=1, default=float)); json.dump(rap, open("data/kazanc/f18_hayatta.json", "w"), ensure_ascii=False, indent=1, default=float)

"""F22 net kâr sürprizinin faaliyet kârıyla teyidi. python f22_faaliyet.py kar.csv fiyat.csv kalem.csv [--dogrula]
Kalem eşlemesi: ön kayıttaki "Esas Faaliyet Karı (Zararı)" İş Yatırım XI_29'da "FAALİYET KARI (ZARARI)" (3DF) adıyla yer alıyor
(itemDescTr'de "Esas" sözcüğü yok; gelir tablosunda faaliyet kârı satırı tektir). Sapma olarak kaydedildi."""
import sys, json
import numpy as np, pandas as pd
from scipy.stats import norm
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus")
src = open(__file__.replace("f22_faaliyet.py", "f18_duzeltme.py")).read().split("S_eski, S_yeni")[0]
argv = sys.argv; sys.argv = [argv[0], argv[1], argv[2]]; exec(src); sys.argv = argv
KL = pd.read_csv(argv[3], usecols=["kod", "yil", "ay", "itemCode", "deger"])
def sue_kalem(kod_):
    global K0
    eski = K0
    K0 = KL[KL.itemCode == kod_].rename(columns={"deger": "birikimli"})[["kod", "yil", "ay", "birikimli"]].drop_duplicates(["kod", "yil", "ay"])
    S = sue_tablo(True); K0 = eski; return S
S_net = sue_tablo(True)
S_op, S_sat, S_brut, S_nak = sue_kalem("3DF"), sue_kalem("3C"), sue_kalem("3D"), sue_kalem("4C")
print("gözlem: net", len(S_net), "faaliyet", len(S_op), "satış", len(S_sat), "brüt", len(S_brut), "nakit", len(S_nak))
def son(S, t):
    x = S[S.erisim <= t].groupby("kod").tail(1).set_index("kod"); return x[x.erisim > t - pd.Timedelta(days=200)].sue
def birincil(S_teyit):
    w1 = pd.Series(dtype=float); w2 = pd.Series(dtype=float); out = []
    for t in aylar:
        n = son(S_net, t); n = n[[k for k in n.index if k in P.columns and pd.notna(P.at[t, k])]]
        if len(n) < 30: continue
        ust = n[n.rank(pct=True) > 2 / 3].index
        o = son(S_teyit, t).reindex(ust).dropna()
        if len(o) < 20: continue
        A = o[o > o.median()].index; Bb = o[o <= o.median()].index
        r = Rn.loc[t].reindex(o.index).fillna(0.0)
        ha = pd.Series(1 / len(A), index=A); hb = pd.Series(1 / len(Bb), index=Bb)
        ca = ha.sub(w1, fill_value=0).abs().sum() * MAL; cb = hb.sub(w2, fill_value=0).abs().sum() * MAL
        g = ha * (1 + r[A]); w1 = g / g.sum(); g = hb * (1 + r[Bb]); w2 = g / g.sum()
        out.append({"ay": t, "nA": len(A), "nB": len(Bb), "A": r[A].mean() - ca, "B": r[Bb].mean() - cb})
    D = pd.DataFrame(out).set_index("ay"); m, tt = nw(D.A - D.B)
    return D, m, tt
D, m, tt = birincil(S_op); p = float(1 - norm.cdf(tt))
rap = {"ay": len(D), "ort_teyitli": round(D.nA.mean()), "ort_teyitsiz": round(D.nB.mean()), "teyitli_eksi_teyitsiz_%": round(m * 100, 3), "t": round(tt, 2),
       "teyitli_%": round(D.A.mean() * 100, 3), "teyitsiz_%": round(D.B.mean() * 100, 3),
       "yillik": {str(y): round(g.mean() * 1200, 1) for y, g in (D.A - D.B).groupby(D.index.year)}}
# keşif (karar değiştirmez)
kes = {}
for ad, S in (("faaliyet", S_op), ("satis", S_sat), ("brut", S_brut), ("nakit", S_nak), ("net(F18)", S_net)):
    r_ = kos(S, False, 0.0, True); kes[ad + "_tek_basina_ust_eksi_evren"] = {"%": float(r_["fazla_%"]), "t": float(r_["t"])}
Dn, mn, tn = birincil(S_nak); kes["nakit_teyidi_teyitli_eksi_teyitsiz"] = {"%": round(mn * 100, 3), "t": round(tn, 2)}
rap["kesif"] = kes
print(json.dumps(rap, ensure_ascii=False, indent=0)); print("p", round(p, 4))
json.dump(rap, open("data/kazanc/f22_sonuc.json", "w"), ensure_ascii=False, indent=1)
if "--dogrula" in argv:
    import sicil
    k = sicil.sonuclandir("F22-FAALIYET", p, rap, "hakem: NW t, maliyetli, sürüklenen devir; kalem 3DF (sapma notu)")
    print(k["durum"], k["lord_sira"], k["alfa_i"])

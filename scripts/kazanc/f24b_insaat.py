"""F24b-INSAAT: F24'ün yerine geçen doğrulayıcı test (eleştiri 2026-12-03 K1, önemli 1, küçük 4). Ön kayıt: docs/on_kayit_kazanc_2026_12.md "F24b".
Bu betik ön kayıtla AYNI commit'te, F24 verisi (tarihsel-sonuc-insaat dalı) çekilmeden ve hiç açılmadan yazıldı. F24 betiği
(scripts/kazanc/f24_insaat.py) değiştirilmedi; F24-INSAAT sicil kaydı sonuçlandırılmayacak (gerekçe ön kayıtta).
F24'ten farklar: (1) karar istatistiği ort(z·(y−r)) yerine u ~ 1 + z + u_{m−1} + z_{m−1} regresyonunda z eğiminin t'si; (2) p değeri normal
yaklaşım yerine önceden sabit H0 ızgarasında simülasyonla sup-p (scripts/kazanc/f24b_kalibre.py); (3) kendi-momentum tanısı
own = log P_{m−1} − log P_{m−2} (karar anında bilinen); (4) mevduat getirisi r_m karar anında bilinen MT_{m−1} ay ortalamasından.
python scripts/kazanc/f24b_insaat.py sonuc/insaat/veri_aylik.csv [--dogrula]"""
import sys, json
import numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus"); sys.path.insert(0, __file__.rsplit("/", 1)[0])
import hakem
from f24b_kalibre import t_G, sup_p

d = pd.read_csv(sys.argv[1], parse_dates=["ay"]).set_index("ay").sort_index().asfreq("MS")
lp, lc = np.log(d.P), np.log(d.H * d.K)
S = lc.shift(2) - lc.shift(4)                                    # F24 ile aynı: karar ayı m'de bilinen C_{m-2} / C_{m-4}
def zskor(s):                                                    # F24 ile aynı: yalnız geçmiş
    return (s - s.shift(1).rolling(24, min_periods=24).mean()) / s.shift(1).rolling(60, min_periods=36).std()
z = zskor(S)
y = lp.shift(-1) - lp                                            # m → m+1 fiyat değişimi (log)
r = np.log(1 + d.MT.shift(1) / 100) / 12                         # F24'ten fark (4): karar anında bilinen geçen ay ortalaması
u = y - r
own = lp.shift(1) - lp.shift(2)                                  # F24'ten fark (3): karar anında bilinen son fiyat değişimi
T = pd.DataFrame({"z": z, "u": u, "z1": z.shift(1), "u1": u.shift(1), "own": own}).loc["2014-01-01":].dropna()
n = len(T)
t_goz = float(t_G(T.z.values[None], T.u.values[None], T.z1.values[None], T.u1.values[None])[0])
p_sup, p_sen = sup_p(t_goz, n)

def nw_ols(yv, X, Lg=6):
    X = np.column_stack([np.ones(len(yv)), X]); b = np.linalg.lstsq(X, yv, rcond=None)[0]; e = yv - X @ b
    Xi = np.linalg.inv(X.T @ X); Sg = (X * e[:, None]).T @ (X * e[:, None])
    for l in range(1, Lg + 1):
        G = (X[l:] * e[l:, None]).T @ (X[:-l] * e[:-l, None]); Sg += (1 - l / (Lg + 1)) * (G + G.T)
    V = Xi @ Sg @ Xi; return b[1:], b[1:] / np.sqrt(np.diag(V)[1:])

b_g, _ = nw_ols(T.u.values, T[["z", "u1", "z1"]].values)
ert = T.z < 0
G = np.where(ert, -T.u, 0.0)                                      # erteleme kuralı kazancı (aylık alımın oranı), F24 ile aynı kural
gk, ga = hakem.kesit(G), hakem.kesit((-T.u).values)
b_p, t_p = nw_ols(T.u.values, T[["z", "own", "u1", "z1"]].values)
x = T.z * T.u
alt = {}
for ad, (a, b) in {"2014-2019": ("2014", "2019"), "2020-son": ("2020", "2100")}.items():
    tt = T.loc[a:b]; bb, tb = nw_ols(tt.u.values, tt[["z", "u1", "z1"]].values)
    alt[ad] = {"n": int(len(tt)), "egim_z": round(float(bb[0]), 5), "t_nw": round(float(tb[0]), 2)}
rap = {"ay": n, "bas": str(T.index[0])[:7], "son": str(T.index[-1])[:7],
       "ana_egim_z": round(float(b_g[0]), 5), "ana_t": round(t_goz, 3), "p_sup": p_sup, "p_senaryo": p_sen,
       "korelasyon_z_u": round(float(np.corrcoef(T.z, T.u)[0, 1]), 3),
       "kural_erteleme_payi": round(float(ert.mean()), 3), "kural_ort_kazanc_%": round(gk["ort_%"], 3), "kural_t": round(gk["t"], 2),
       "hep_ertele_ort_%": round(ga["ort_%"], 3), "hep_ertele_t": round(ga["t"], 2),
       "kazanc_olcutu": bool(gk["ort_%"] > max(0.0, ga["ort_%"])),
       "tani_F24_istatistigi_ort_x_%": round(float(x.mean() * 100), 3), "tani_F24_t": round(float(hakem.kesit(x.values)["t"]), 2),
       "tani_kismi_egim_z_kendi_dahil": round(float(b_p[0]), 5), "tani_kismi_t_z": round(float(t_p[0]), 2),
       "tani_kismi_egim_kendi": round(float(b_p[1]), 5), "tani_kismi_t_kendi": round(float(t_p[1]), 2), "alt_donem": alt}
print(json.dumps(rap, ensure_ascii=False, indent=1)); print("p_sup", p_sup)
if "--dogrula" in sys.argv:
    import sicil
    k = sicil.sonuclandir("F24b-INSAAT", float(p_sup), rap,
                          "u~1+z+u1+z1 NW(6) z eğimi t; p = H0 ızgarası (19 senaryo, R 50000) sup-p; 2014+")
    print(k["durum"], k["lord_sira"], k["alfa_i"])

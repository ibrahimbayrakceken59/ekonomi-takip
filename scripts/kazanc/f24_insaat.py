"""F24-INSAAT: hurda$×kur maliyet sinyali → Türkiye ana demir-çelik üretici fiyatının sonraki ay değişimi; alım erteleme kuralı.
Ön kayıt: docs/on_kayit_kazanc_2026_12.md "F24" (bu betik ön kayıtla AYNI commit'te, veri çekilmeden yazıldı; sonradan değiştirilmez —
değişiklik gerekirse yeni dosya + sapma notu).
python scripts/kazanc/f24_insaat.py sonuc/insaat/veri_aylik.csv [--dogrula]"""
import sys, json
import numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus")
import hakem

d = pd.read_csv(sys.argv[1], parse_dates=["ay"]).set_index("ay").sort_index().asfreq("MS")
lp, lc = np.log(d.P), np.log(d.H * d.K)
S = lc.shift(2) - lc.shift(4)                                    # karar ayı m'de bilinen: C_{m-2} / C_{m-4}
def zskor(s):                                                    # yalnız geçmiş: ortalama son 24 ay, std son 60 ay (≥36)
    return (s - s.shift(1).rolling(24, min_periods=24).mean()) / s.shift(1).rolling(60, min_periods=36).std()
z = zskor(S)
y = lp.shift(-1) - lp                                            # m → m+1 fiyat değişimi (log)
r = np.log(1 + d.MT / 100) / 12                                  # aylık brüt mevduat getirisi (log)
own = lp - lp.shift(1)                                           # karar anında bilinen son fiyat değişimi
z_own = zskor(own)
T = pd.DataFrame({"z": z, "z_own": z_own, "y": y, "r": r}).loc["2014-01-01":].dropna()
x = T.z * (T.y - T.r)
ana = hakem.kesit(x.values)                                      # NW(6), tek yönlü ortalama > 0

def nw_ols(yv, X, L=6):
    X = np.column_stack([np.ones(len(yv)), X]); b = np.linalg.lstsq(X, yv, rcond=None)[0]; e = yv - X @ b
    Xi = np.linalg.inv(X.T @ X); Sg = (X * e[:, None]).T @ (X * e[:, None])
    for l in range(1, L + 1):
        G = (X[l:] * e[l:, None]).T @ (X[:-l] * e[:-l, None]); Sg += (1 - l / (L + 1)) * (G + G.T)
    V = Xi @ Sg @ Xi; return b[1:], b[1:] / np.sqrt(np.diag(V)[1:])

ert = T.z < 0
G = np.where(ert, T.r - T.y, 0.0)                                 # erteleme kuralı: şimdi almaya göre kazanç (aylık alımın oranı)
A = (T.r - T.y).values                                            # her ay ertele
gk, ga = hakem.kesit(G), hakem.kesit(A)
b_p, t_p = nw_ols((T.y - T.r).values, T[["z", "z_own"]].values)
alt = {}
for ad, (a, b) in {"2014-2019": ("2014", "2019"), "2020-son": ("2020", "2100")}.items():
    xx = x.loc[a:b]; alt[ad] = {"n": int(len(xx)), "ort_%": round(float(xx.mean() * 100), 3), "t": round(float(hakem.kesit(xx.values)["t"]), 2)}
q = x.quantile([0.01, 0.99]); xk = x[(x >= q.iloc[0]) & (x <= q.iloc[1])]
rap = {"ay": int(len(T)), "bas": str(T.index[0])[:7], "son": str(T.index[-1])[:7],
       "ana_ort_%": round(ana["ort_%"], 3), "ana_t": round(ana["t"], 2), "korelasyon_z_y_eksi_r": round(float(np.corrcoef(T.z, T.y - T.r)[0, 1]), 3),
       "kural_erteleme_payi": round(float(ert.mean()), 3), "kural_ort_kazanc_%": round(gk["ort_%"], 3), "kural_t": round(gk["t"], 2),
       "hep_ertele_ort_%": round(ga["ort_%"], 3), "hep_ertele_t": round(ga["t"], 2),
       "kazanc_olcutu": bool(gk["ort_%"] > max(0.0, ga["ort_%"])),
       "tani_kismi_egim_z": round(float(b_p[0]), 5), "tani_kismi_t_z": round(float(t_p[0]), 2),
       "tani_kismi_egim_kendi": round(float(b_p[1]), 5), "tani_kismi_t_kendi": round(float(t_p[1]), 2),
       "tani_kendi_gecikme_ort_%": round(float((T.z_own * (T.y - T.r)).mean() * 100), 3),
       "tani_kirpilmis_ort_%": round(float(xk.mean() * 100), 3), "alt_donem": alt}
print(json.dumps(rap, ensure_ascii=False, indent=1)); print("p", ana["p_tek"])
if "--dogrula" in sys.argv:
    import sicil
    # 4 Aralık 2026: F24-INSAAT iptal edildi (sicil satırı F24-INSAAT-IPTAL); sonuçlandırma engellenir. Test tanımı değişmedi.
    if any(x.get("tur") == "iptal" and x.get("ilgili") == "F24-INSAAT" for x in sicil.oku()):
        sys.exit("F24-INSAAT iptal edildi (sicil: F24-INSAAT-IPTAL); --dogrula çalıştırılmaz.")
    k = sicil.sonuclandir("F24-INSAAT", float(ana["p_tek"]), rap, "hakem.kesit: NW(6) tek yönlü ortalama>0; x=z·(y−r), 2014+")
    print(k["durum"], k["lord_sira"], k["alfa_i"])

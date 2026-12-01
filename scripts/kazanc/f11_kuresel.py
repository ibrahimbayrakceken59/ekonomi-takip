"""F11 küresel faktör paneli. python f11_kuresel.py /tmp/jkpg"""
import json, sys
import numpy as np, pandas as pd

D = sys.argv[1]
GEL = "usa can gbr fra deu che ita esp nld bel swe nor dnk fin aut irl prt isr jpn aus nzl hkg sgp".split()
EM = "chn ind kor twn bra mex zaf sau are qat kwt idn tha mys phl pol grc hun cze egy chl per col".split()  # Türkiye hariç
DON = {"kesif": ("1990", "2009"), "dogrulama": ("2010", "2025")}


def nw(x, L=6):
    x = np.asarray(pd.Series(x).dropna(), float); n = len(x)
    if n < 24: return np.nan, np.nan, n
    e = x - x.mean(); v = (e @ e) / n
    for l in range(1, L + 1): v += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l]) / n
    return x.mean(), x.mean() / np.sqrt(v / n), n


th = pd.read_csv(f"{D}/all_countries_all_themes_monthly_vw_cap.csv", parse_dates=["date"])
mk = pd.read_csv(f"{D}/all_countries_mkt_monthly_vw_cap.csv", parse_dates=["date"])
hisse = pd.to_numeric(mk["n_stocks"], errors="coerce").groupby(mk["location"]).mean()
temalar = sorted(th.name.unique())
P = {t: th[th.name == t].pivot(index="date", columns="location", values="ret") for t in temalar}
R = {"temalar": temalar, "ulke_sayisi": int(th.location.nunique())}
from scipy.stats import norm
satir = []
for t in temalar:
    X = P[t]
    for g, ulk in (("gelismis", GEL), ("gelisen_exTR", EM)):
        s = X[[c for c in ulk if c in X.columns]].mean(axis=1)
        d = {"tema": t, "grup": g}
        for dn, (b, e) in DON.items():
            m, tt, n = nw(s.loc[b:e]); d[f"{dn}_aylik_%"] = round(m * 100, 3); d[f"{dn}_t"] = round(tt, 2)
        d["p_tek"] = 1 - norm.cdf(d["dogrulama_t"])
        # S2 pozitif ülke oranı (doğrulama)
        cm = X.loc["2010":"2025", [c for c in ulk if c in X.columns]].mean()
        d["pozitif_ulke_orani"] = round(float((cm > 0).mean()), 2)
        satir.append(d)
T = pd.DataFrame(satir).sort_values("p_tek")
# Holm (26)
m = len(T); T["holm_esik"] = [0.05 / (m - i) for i in range(m)]
gec = []; dur = False
for _, r in T.iterrows():
    ok = (not dur) and r.p_tek < r.holm_esik and r["kesif_aylik_%"] > 0 and r["dogrulama_aylik_%"] > 0
    if not ok and not (r.p_tek < r.holm_esik): dur = True
    gec.append(bool(ok))
T["S1_gecti"] = gec
R["S1"] = T.drop(columns=["holm_esik"]).to_dict("records")
# S3 likidite: ülke tema ortalaması vs log hisse sayısı (tüm ülkeler, doğrulama)
s3 = {}
for t in temalar:
    cm = P[t].loc["2010":"2025"].mean() * 100; ok = cm.index.intersection(hisse.index)
    x = np.log(hisse[ok].astype(float)); y = cm[ok]; g_ = np.isfinite(x) & np.isfinite(y) & (x > 0); x, y = x[g_], y[g_]
    k = np.polyfit(x, y, 1)[0]; c = np.corrcoef(x, y)[0, 1]
    s3[t] = {"egim_aylik%_per_logN": round(k, 3), "korelasyon": round(c, 2), "ulke": int(len(x))}
R["S3_likidite"] = s3
# S5 gelişmiş - gelişen
s5 = {}
for t in temalar:
    X = P[t]; a = X[[c for c in GEL if c in X]].mean(axis=1); b = X[[c for c in EM if c in X]].mean(axis=1)
    m_, tt, n = nw((a - b).loc["2010":"2025"]); s5[t] = {"fark_aylik_%": round(m_ * 100, 3), "t": round(tt, 2)}
R["S5_gel_eksi_gelisen"] = s5
# Türkiye sırası (gelişen + TR içinde, doğrulama)
tr = {}
for t in temalar:
    cm = P[t].loc["2010":"2025", [c for c in EM + ["tur"] if c in P[t]]].mean().sort_values(ascending=False)
    tr[t] = {"sira": int(list(cm.index).index("tur")) + 1 if "tur" in cm.index else None, "toplam": len(cm), "tr_aylik_%": round(cm.get("tur", np.nan) * 100, 3)}
R["Turkiye_sirasi"] = tr
json.dump(R, open("/tmp/f11.json", "w"), ensure_ascii=False, indent=1, default=float)
pd.set_option("display.width", 220)
print(T[["tema", "grup", "kesif_aylik_%", "kesif_t", "dogrulama_aylik_%", "dogrulama_t", "pozitif_ulke_orani", "S1_gecti"]].to_string(index=False))
print("S3", s3); print("S5", s5); print("TR", tr)

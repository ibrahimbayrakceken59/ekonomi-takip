"""F10: JKP faktörleri Türkiye'de. Ön kayıt: docs/on_kayit_kazanc_2026_12.md (F10)."""
import sys, json
import numpy as np, pandas as pd
D = sys.argv[1] if len(sys.argv) > 1 else "/tmp/jkp"
DON = {"kesif": ("1990", "2009"), "dogrulama": ("2010", "2017"), "son": ("2018", "2026")}


def nw_t(x, L=6):
    x = np.asarray(x, float); x = x[np.isfinite(x)]; n = len(x)
    if n < 24: return np.nan, n
    e = x - x.mean(); v = (e @ e) / n
    for l in range(1, L + 1):
        v += 2 * (1 - l / (L + 1)) * (e[l:] @ e[:-l]) / n
    return x.mean() / np.sqrt(v / n), n


def ozet(s):
    out = {}
    for k, (b, e) in DON.items():
        x = s.loc[b:e].dropna(); t, n = nw_t(x)
        out[k] = {"aylik_%": round(x.mean() * 100, 3), "t": round(t, 2), "ay": n}
    return out


th = pd.read_csv(f"{D}/tur_all_themes_monthly_vw_cap.csv", parse_dates=["date"])
TH = th.pivot(index="date", columns="name", values="ret")
fa = pd.read_csv(f"{D}/tur_all_factors_monthly_vw_cap.csv", parse_dates=["date"])
FA = fa.pivot(index="date", columns="name", values="ret")
yon = fa.groupby("name")["direction"].first()
em = pd.read_csv(f"{D}/emerging_all_themes_monthly_vw_cap.csv", parse_dates=["date"]).pivot(index="date", columns="name", values="ret")
R = {"temalar": sorted(TH.columns.tolist())}
# H10a: 13 tema eşit ağırlık
bil = TH.mean(axis=1, skipna=True)
R["H10a_tr_bilesim"] = ozet(bil)
R["H10a_em_bilesim_rapor"] = ozet(em.mean(axis=1))
R["tema_tr"] = {c: ozet(TH[c]) for c in TH.columns}
# H10b: keşifte BH-FDR
from scipy.stats import norm
k = FA.loc[DON["kesif"][0]:DON["kesif"][1]]
ts = {c: nw_t(k[c].dropna()) for c in FA.columns}
ts = {c: v for c, v in ts.items() if v[1] >= 60 and c != "mkt"}
p = pd.Series({c: 1 - norm.cdf(v[0]) for c, v in ts.items()}).sort_values()
m = len(p); esik = (np.arange(1, m + 1) / m) * 0.10
gecen = p.index[: (np.where(p.values <= esik)[0].max() + 1) if (p.values <= esik).any() else 0].tolist()
R["H10b_test_edilen"] = m; R["H10b_kesif_secilen"] = gecen
R["H10b_kesif_en_iyi10"] = [(c, round(ts[c][0], 2)) for c in p.index[:10]]
if gecen:
    port = FA[gecen].mean(axis=1)
    R["H10b_secilen_portfoy"] = ozet(port)
    R["H10b_secilen_tek_tek_dogrulama"] = {c: ozet(FA[c])["dogrulama"] for c in gecen}
# Uzun bacak (yalnız rapor): tercil portföyleri
pf = pd.read_csv(f"{D}/portfolios__tur_all_factors_monthly_vw_cap.csv", parse_dates=["date"])
ort = pf.groupby(["date", "pf"])["ret"].mean().unstack()  # tüm faktörlerin ortalama tercil getirisi ~ piyasa yakını
piyasa = pf[pf.name == pf.name.iloc[0]].groupby("date")["ret"].mean()  # bir faktörün üç tercilinin ortalaması
uzun = {}
for c in TH.columns.tolist() and gecen:
    pass
def uzun_bacak(fak):
    q = pf[pf.name == fak].pivot(index="date", columns="pf", values="ret")
    hi = q[q.columns.max()] if yon.get(fak, 1) == 1 else q[q.columns.min()]
    return hi - q.mean(axis=1)
if gecen:
    R["uzun_bacak_secilen_ort"] = ozet(pd.concat([uzun_bacak(c) for c in gecen], axis=1).mean(axis=1))
# devir/başa baş: faktör aylık getirisi / varsayılan aylık devir (%100 iki bacak) → başa baş tek yön maliyet
R["not"] = "Getiriler JKP'nin USD bazlı, maliyetsiz uzun-kısa getirileri; açığa satış ve maliyet dahil değil."
json.dump(R, open("/tmp/f10.json", "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps({k: v for k, v in R.items() if k not in ("tema_tr",)}, ensure_ascii=False, indent=0, default=str)[:4000])
print("tema:", {c: (v['kesif']['aylik_%'], v['dogrulama']['aylik_%'], v['son']['aylik_%']) for c, v in R['tema_tr'].items()})

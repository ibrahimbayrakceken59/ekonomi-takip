"""F13-IPO ve F15-TALEP zaman kümelenmesi boyut denetimi (eleştiri 2026-12-03-2 önemli 4; plan: on_kayit_kazanc_2026_12.md
"F13/F15 boyut denetimi — plan", commit 562b63d). Sicil değişmez.
python scripts/kazanc/f13_f15_boyut.py sayfalar.json data/kazanc/f13_arzlar.csv > data/kazanc/f13_f15_boyut.json
F15 yoğunluk ayrıştırması f15_talep.py ile birebir aynıdır."""
import json, re, sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr, rankdata, t as tdist

B = 200000
rng = np.random.default_rng(20261204)
d = json.load(open(sys.argv[1])); A = pd.read_csv(sys.argv[2])
def sayi(s): return float(s.replace(".", "").replace(",", "."))
oz = {}
for x in d:
    h = x.get("ham", ""); k = re.search(r"Bist Kodu\s*:\s*([A-Z0-9]{3,6})", h)
    if not k: continue
    b = re.search(r"Halka Arz Büyüklüğü\s*～?\s*([\d.,]+)\s*(Milyar|Milyon)\s*TL", h)
    kat = re.search(r"Yurt ?[İi]çi (?:Bireysel|Gerçek Kişi) ([\d.]+) ([\d.]+) %", h)
    kb = re.search(r"([\d.]+) katılım ~", h)
    n = sayi(kb.group(1)) if kb else (sayi(kat.group(1)) if kat else None)
    tl = sayi(b.group(1)) * (1e9 if b.group(2) == "Milyar" else 1e6) if b else None
    oz[k.group(1)] = {"katilimci_b": n, "buyukluk_tl": tl}
A = A.join(pd.DataFrame(oz).T, on="kod")
A["yogunluk"] = np.log(A.katilimci_b.astype(float) / A.buyukluk_tl.astype(float))
W = A[(A.ilk_islem >= "2023-01-01") & (A.ilk_islem <= "2026-11-30")].copy()
W["ay"] = W.ilk_islem.str[:7]
W["ceyrek"] = W.ilk_islem.str[:4] + "Q" + ((W.ilk_islem.str[5:7].astype(int) - 1) // 3 + 1).astype(str)
rap = {"B": B, "tohum": 20261204}

# ---------- F13: H0 ort R1 <= 0 ----------
x = W.R1.values; m = x.mean()
def kume_boot(g, deger, B, esit=False):
    """Kümeleri yerine koyarak örnekle; merkezlenmiş değerlerle boot ortalamalar."""
    gr = pd.Series(deger).groupby(g.values)
    s = gr.sum().values; n = gr.size().values; ort = gr.mean().values; G = len(s)
    idx = rng.integers(0, G, size=(B, G))
    if esit:
        oc = ort - ort.mean(); return (oc[idx]).mean(1), ort.mean()
    xc_s = s - n * deger.mean()
    return xc_s[idx].sum(1) / n[idx].sum(1), deger.mean()
f13 = {"n": int(len(x)), "ort_%": round(m * 100, 2), "ay_sayisi": int(W.ay.nunique()), "ceyrek_sayisi": int(W.ceyrek.nunique())}
bm, _ = kume_boot(W.ay, x, B); f13["birincil_ay_kume_boot_p"] = max(float((bm >= m).mean()), 1 / B)
f13["birincil_ay_kume_boot_esik_aşan"] = int((bm >= m).sum())
bq, _ = kume_boot(W.ceyrek, x, B); f13["duy_i_ceyrek_kume_boot_p"] = max(float((bq >= m).mean()), 1 / B)
# küme-sağlam t (ay)
G = W.ay.nunique(); u = pd.Series(x - m).groupby(W.ay.values).sum().values
se = np.sqrt(G / (G - 1) * (u ** 2).sum()) / len(x)
f13["duy_ii_kume_t"] = round(m / se, 2); f13["duy_ii_kume_t_p"] = float(tdist.sf(m / se, G - 1))
be, me = kume_boot(W.ay, x, B, esit=True); f13["duy_iii_ay_esit_agirlik_ort_%"] = round(me * 100, 2)
f13["duy_iii_ay_esit_boot_p"] = max(float((be >= me).mean()), 1 / B)
aym = pd.Series(x).groupby(W.ay.values).mean()
f13["tani_negatif_ortalamali_ay"] = f"{int((aym < 0).sum())}/{len(aym)}"
f13["tani_orijinal_iid_boot_p_ust_cozunurluk"] = None
xc = x - m; bi = np.array([xc[rng.integers(0, len(x), len(x))].mean() for _ in range(20000)])
f13["tani_iid_boot_p_B20000"] = max(float((bi >= m).mean()), 1 / 20000)
f13["alfa_i"] = 0.0012511306609107014
f13["karar"] = "kümelenmeye dayanıklı" if f13["birincil_ay_kume_boot_p"] <= f13["alfa_i"] else "boyut riski"
rap["F13"] = f13

# ---------- F15: dönem içi ilişki ----------
V = W.dropna(subset=["yogunluk", "R1"]).copy()
rho = spearmanr(V.yogunluk, V.R1).correlation
xr = rankdata(V.yogunluk.values); yr = rankdata(V.R1.values)
def tabakali_perm(tabaka, B):
    """R1 sıralarını yalnız tabaka içinde karıştır; Spearman = sıra korelasyonu (bağsız sıralar, ortalama sabit)."""
    yv = yr.copy(); out = np.empty(B)
    gruplar = [np.where(tabaka.values == t)[0] for t in tabaka.unique()]
    xs = (xr - xr.mean()) / np.sqrt(((xr - xr.mean()) ** 2).sum()); ys0 = yr - yr.mean(); nrm = np.sqrt((ys0 ** 2).sum())
    parca = 20000
    for b0 in range(0, B, parca):
        k = min(parca, B - b0); Y = np.tile(yv, (k, 1))
        for g in gruplar:
            if len(g) > 1:
                Y[:, g] = np.take_along_axis(Y[:, g], rng.random((k, len(g))).argsort(1), 1)
        out[b0:b0 + k] = ((Y - yr.mean()) @ xs) / nrm
    return out
f15 = {"n": int(len(V)), "spearman": round(float(rho), 4), "ceyrek_sayisi": int(V.ceyrek.nunique()), "ay_sayisi": int(V.ay.nunique())}
pq = tabakali_perm(V.ceyrek, B); f15["birincil_ceyrek_ici_perm_p"] = max(float((pq >= rho - 1e-12).mean()), 1 / B)
f15["birincil_bos_ortalama"] = round(float(pq.mean()), 4); f15["birincil_bos_dagilim_sd"] = round(float(pq.std()), 4); f15["birincil_bos_99_9_kantil"] = round(float(np.quantile(pq, 0.999)), 4)
pa = tabakali_perm(V.ay, B); f15["duy_i_ay_ici_perm_p"] = max(float((pa >= rho - 1e-12).mean()), 1 / B)
f15["duy_i_tekil_ay_arz"] = int((V.ay.value_counts() == 1).sum())
# kısmi: ay ortalamasından arındırılmış sıralar
xd = xr - pd.Series(xr).groupby(V.ay.values).transform("mean").values
yd = yr - pd.Series(yr).groupby(V.ay.values).transform("mean").values
f15["duy_ii_ay_arindirilmis_rho"] = round(float(np.corrcoef(xd, yd)[0, 1]), 4)
xq = xr - pd.Series(xr).groupby(V.ceyrek.values).transform("mean").values
yq = yr - pd.Series(yr).groupby(V.ceyrek.values).transform("mean").values
f15["tani_ceyrek_arindirilmis_rho"] = round(float(np.corrcoef(xq, yq)[0, 1]), 4)
# ay kümeli bootstrap ile rho %99,9 aralığı (B 20000)
ay = V.ay.values; uay = np.unique(ay); ix = {a: np.where(ay == a)[0] for a in uay}
bs = []
for _ in range(20000):
    sec = np.concatenate([ix[a] for a in rng.choice(uay, len(uay))])
    bs.append(spearmanr(V.yogunluk.values[sec], V.R1.values[sec]).correlation)
f15["duy_iii_ay_kume_boot_rho_99_9_aralik"] = [round(float(q), 3) for q in np.quantile(bs, [0.0005, 0.9995])]
# dönem ortalamaları arası ilişki (tanı): çeyrek ortalama yoğunluk vs çeyrek ortalama R1
cq = V.groupby("ceyrek")[["yogunluk", "R1"]].mean()
f15["tani_ceyrekler_arasi_rho"] = round(float(spearmanr(cq.yogunluk, cq.R1).correlation), 3)
f15["alfa_i"] = 0.000503818649765886
f15["karar"] = "kümelenmeye dayanıklı" if f15["birincil_ceyrek_ici_perm_p"] <= f15["alfa_i"] else "boyut riski"
rap["F15"] = f15
print(json.dumps(rap, ensure_ascii=False, indent=1))

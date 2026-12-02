"""F15 halka arz talep yoğunluğu. python f15_talep.py sayfalar.json f13_arzlar.csv [--dogrula]"""
import json, re, sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr
sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/donmus")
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
V = A[(A.ilk_islem >= "2023-01-01") & (A.ilk_islem <= "2026-11-30")].dropna(subset=["yogunluk", "R1"])
rho = spearmanr(V.yogunluk, V.R1).correlation
rng = np.random.default_rng(20261201); y = V.R1.values; xr = V.yogunluk.rank().values
perm = np.array([spearmanr(xr, rng.permutation(y)).correlation for _ in range(5000)])
p = max(float((perm >= rho).mean()), 1 / 5000)
V = V.assign(ucte=pd.qcut(V.yogunluk, 3, labels=["düşük", "orta", "yüksek"]))
tab = V.groupby("ucte", observed=True).R1.agg(n="size", ort="mean", medyan="median", zarar=lambda s: (s < 0).mean()).round(3)
print(tab.to_string()); print(f"n={len(V)} rho={rho:.3f} p={p:.4f}; hepsi ort {V.R1.mean():.3f}, düşük üçte bir hariç ort {V[V.ucte != 'düşük'].R1.mean():.3f}")
if "--dogrula" in sys.argv:
    import sicil
    r = sicil.sonuclandir("F15-TALEP", p, {"n": int(len(V)), "spearman": round(float(rho), 3), "ucte": json.loads(tab.to_json())}, "hakem: permütasyon")
    print(r["durum"], r["alfa_i"])

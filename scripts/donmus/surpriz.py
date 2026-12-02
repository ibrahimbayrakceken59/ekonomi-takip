"""Sürprize dayalı yön seçimi (AutoDiscovery fikri: Bayes sürprizi + UCB1; kod kopyalanmadı — depoda lisans dosyası yok, yalnız yöntem uygulandı).
Dil modeli inancı yerine nesnel önsel: her testten ÖNCE aynı alandaki önceki sonuçlardan Beta(0,5+geçen, 0,5+geçmeyen).
Sonuç gelince sonsal; |sonsal − önsel| ≥ 0,2 ise "sürpriz" (AutoDiscovery varsayılan genişliği). Ödül = sürpriz.
UCB1: alanlar (sicildeki alanlar + hiç denenmemiş katalog grupları) arasında sonraki araştırma yönü önerisi. Karar değil, girdi.
Ayrıca ön kayıtta 'on_inanc' (araştırmacının geçme olasılığı tahmini) varsa kalibrasyon (Brier) hesaplanır."""
import json, math, collections
import numpy as np, pandas as pd
from scipy.special import betaln, psi
S = [json.loads(l) for l in open("data/kazanc/sicil.jsonl")]
A = pd.read_csv("data/kazanc/sicil_alan.csv").set_index("id")
K = pd.read_csv("data/kazanc/mekanizma_katalogu.csv").fillna("")
def kl(a1, b1, a2, b2):  # KL(Beta1 || Beta2)
    return float(betaln(a2, b2) - betaln(a1, b1) + (a1 - a2) * psi(a1) + (b1 - b2) * psi(b1) + (a2 - a1 + b2 - b1) * psi(a1 + b1))
say = collections.defaultdict(lambda: [0, 0]); satir = []; brier = []
for x in S:
    if x["id"] not in A.index: continue
    gecti = x.get("durum") == "gecti" or x.get("hukum") == "gecti"
    if x.get("durum") not in ("gecti", "gecmedi", "sonuclandi"): continue
    if x.get("tur") == "tarama" and not gecti and "hukum" not in x: gecti = False
    al = A.loc[x["id"], "alan"]; g, f = say[al]
    a0, b0 = 0.5 + g, 0.5 + f; on = a0 / (a0 + b0)
    a1, b1 = a0 + gecti, b0 + (not gecti); son = a1 / (a1 + b1)
    d = abs(son - on); sur = d >= 0.2
    satir.append({"id": x["id"], "alan": al, "onsel": round(on, 2), "sonsal": round(son, 2), "degisim": round(d, 2), "kl": round(kl(a1, b1, a0, b0), 3), "surpriz": sur, "gecti": gecti})
    if "on_inanc" in x: brier.append((float(x["on_inanc"]) - gecti) ** 2)
    say[al][0 if gecti else 1] += 1
D = pd.DataFrame(satir)
# UCB1 düğümleri: denenmiş alanlar + hiç denenmemiş katalog grupları
dugum = {a: {"ziyaret": int(len(g)), "odul": int(g.surpriz.sum()), "gecen": int(g.gecti.sum())} for a, g in D.groupby("alan")}
K["test"] = ~K.durum.str.startswith("test edilmedi")
for grp, g in K.groupby("grup"):
    if g.test.sum() == 0: dugum[f"katalog {grp} (hiç denenmedi)"] = {"ziyaret": 0, "odul": 0, "gecen": 0}
N = sum(v["ziyaret"] for v in dugum.values())
for a, v in dugum.items():
    v["ucb1"] = float("inf") if v["ziyaret"] == 0 else round(v["odul"] / v["ziyaret"] + math.sqrt(2 * math.log(N) / v["ziyaret"]), 3)
sira = sorted(dugum.items(), key=lambda kv: -kv[1]["ucb1"])
rap = {"test": len(D), "surpriz_sayisi": int(D.surpriz.sum()), "en_surpriz": D.sort_values("degisim", ascending=False).head(6)[["id", "alan", "onsel", "sonsal", "degisim"]].to_dict("records"),
       "ucb1_sirasi": [{"alan": a, **v} for a, v in sira], "kalibrasyon_brier": round(float(np.mean(brier)), 3) if brier else None, "on_inancli_test": len(brier)}
json.dump(rap, open("data/kazanc/surpriz.json", "w"), ensure_ascii=False, indent=1, default=str)
print(json.dumps(rap, ensure_ascii=False, indent=1, default=str))

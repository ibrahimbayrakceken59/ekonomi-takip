"""FIGARO (Eurostat) endüstri × endüstri tablolarından Türk sektörlerinin satış dağılımı: yurt içi / yabancı ara kullanım (alıcı ülke-sektör) /
nihai talep. Yapı yılları 2010, 2015, 2019 (sürüm sızıntısına karşı: bir test ayında yalnız ≥3 yıl önceki yapı yılı kullanılacak; tablolar
2026 sürümü olduğundan geçmiş yılların sonradan revize edilmiş değerleridir — sınırlılık). python figaro_baglar.py dizin → data/kazanc/figaro_tr_baglar.csv"""
import sys, json, itertools
import numpy as np, pandas as pd
def oku(yol):
    J = json.load(open(yol)); ids, size = J["id"], J["size"]
    kat = {d: {v: k for k, v in J["dimension"][d]["category"]["index"].items()} for d in ids}
    lab = {d: J["dimension"][d]["category"].get("label", {}) for d in ids}
    val = J["value"]; rows = []
    strides = np.cumprod([1] + size[::-1][:-1])[::-1]
    for k, v in (val.items() if isinstance(val, dict) else enumerate(val)):
        if v is None: continue
        k = int(k); idx = []
        for s in strides: idx.append(k // s); k %= s
        rows.append({d: kat[d][i] for d, i in zip(ids, idx)} | {"deger": v})
    return pd.DataFrame(rows), lab
out = []
for ad, yil in (("ii1_2010", 2010), ("ii2_2015", 2015), ("ii3_2019", 2019)):
    D, lab = oku(f"{sys.argv[1]}/{ad}.json")
    D = D[D.time == str(yil)] if "time" in D else D
    D["yurt_ici"] = D.c_dest == "TR"
    top = D.groupby("ind_ava").deger.sum()
    yab = D[~D.yurt_ici].groupby(["ind_ava", "c_dest", "ind_use"]).deger.sum().reset_index()
    yab["pay"] = yab.deger / yab.ind_ava.map(top)
    yab["yil"] = yil; yab["satici_ad"] = yab.ind_ava.map(lab["ind_ava"]); yab["alici_ad"] = yab.ind_use.map(lab["ind_use"])
    out.append(yab[yab.pay >= 0.001])
    ozet = yab.groupby("ind_ava").pay.sum().sort_values(ascending=False)
    print(yil, "satıcı sektör", len(top), "yabancıya giden pay medyan", round(ozet.median(), 3), "en yüksek:", ozet.head(5).round(2).to_dict())
pd.concat(out).to_csv("data/kazanc/figaro_tr_baglar.csv", index=False)

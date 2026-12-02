"""X2 veri: OECD ICIO 2025 (ücretsiz, CC BY). 2016-2022 küçük sürüm indirilir; 2019 ve 2022 tabloları için tedarikçi→müşteri satış payları
(satıcı ülke-sektör çıktısının alıcı ülke-sektöre ara girdi olarak giden payı; ≥ %0,5 olanlar, seyrek) ve nihai talep payları kaydedilir.
Çıktı: sonuc/icio/baglar_{yil}.csv (satici, alici, pay), sonuc/icio/nihai_{yil}.csv, sonuc/icio/sutunlar.txt"""
import os, io, zipfile, requests, pandas as pd, numpy as np
O = "sonuc/icio"; os.makedirs(O, exist_ok=True)
URL = "https://webfs-sti.oecd.org/files/STI-PIE/ICIO/2025/2016-2022_SML.zip"
yol = "/tmp/icio.zip"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
with requests.get(URL, stream=True, timeout=600, headers=UA) as r:
    r.raise_for_status()
    with open(yol, "wb") as fh:
        for c in r.iter_content(1 << 20): fh.write(c)
z = zipfile.ZipFile(yol); ad = z.namelist(); open(f"{O}/zip_icerik.txt", "w").write("\n".join(ad)); print(ad)
for yil in ("2019", "2022"):
    f = next(n for n in ad if yil in n and n.lower().endswith(".csv"))
    D = pd.read_csv(z.open(f), index_col=0)
    if yil == "2019": open(f"{O}/sutunlar.txt", "w").write("\n".join(map(str, D.columns)))
    satir = [i for i in D.index if "_" in str(i) and not str(i).startswith(("TLS", "VA", "OUT"))]
    ara = [c for c in D.columns if c in satir]                       # ara kullanım sütunları (ülke_sektör)
    nihai = [c for c in D.columns if c not in ara and c != "OUT"]
    cikti = D.loc[satir, "OUT"].replace(0, np.nan)
    A = D.loc[satir, ara].div(cikti, axis=0)
    s = A.stack(); s = s[s >= 0.005].reset_index(); s.columns = ["satici", "alici", "pay"]
    s.to_csv(f"{O}/baglar_{yil}.csv", index=False)
    F = D.loc[satir, nihai].div(cikti, axis=0)
    F.columns = [str(c) for c in F.columns]
    # nihai talebi ülkeye topla (sütun adları ÜLKE_TÜR biçiminde)
    Fu = F.T.groupby(F.columns.str.split("_").str[0]).sum().T
    Fu.loc[[i for i in Fu.index if str(i).startswith("TUR_")] + [i for i in Fu.index if not str(i).startswith("TUR_")][:0]].to_csv(f"{O}/nihai_TUR_{yil}.csv")
    Fu.to_csv(f"{O}/nihai_{yil}.csv.gz", compression="gzip")
    print(yil, A.shape, len(s))

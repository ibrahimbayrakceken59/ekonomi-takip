"""X2 veri (OECD ICIO 403 verdiği için): Eurostat FIGARO ülkeler arası girdi-çıktı tabloları, Eurostat açık API'si.
1) İçindekiler listesinden FIGARO/naio_10_fcp veri kümelerini bul. 2) Her biri için Türkiye satıcılı (c_orig=TR) dilim, 2010/2015/2019 yılları.
Çıktı: sonuc/figaro/toc.txt, sonuc/figaro/<kod>_<yil>_TR.json (JSON-stat), sonuc/figaro/ozet.json"""
import os, json, requests
O = "sonuc/figaro"; os.makedirs(O, exist_ok=True)
UA = {"User-Agent": "ekonomi-takip arastirma (github actions)"}
B = "https://ec.europa.eu/eurostat/api/dissemination"
toc = requests.get(f"{B}/catalogue/toc/txt?lang=en", headers=UA, timeout=120).text
sat = [l for l in toc.splitlines() if "naio_10_fcp" in l or "FIGARO" in l.upper()]
open(f"{O}/toc.txt", "w").write("\n".join(sat)); print("\n".join(sat[:40]))
kodlar = sorted({p.strip().strip('"') for l in sat for p in l.split("\t") if p.strip().strip('"').startswith("naio_10_fcp")})
oz = {"kodlar": kodlar, "dilim": {}}
for k in kodlar:
    try:
        meta = requests.get(f"{B}/statistics/1.0/data/{k}", params={"lang": "EN", "time": "2015", "c_orig": "TR", "c_dest": "DE"}, headers=UA, timeout=180)
        oz["dilim"][k + "_deneme"] = {"durum": meta.status_code, "boy": len(meta.content), "bas": meta.text[:300]}
    except Exception as e:
        oz["dilim"][k + "_deneme"] = {"hata": str(e)[:200]}
    for y in ("2010", "2015", "2019"):
        try:
            r = requests.get(f"{B}/statistics/1.0/data/{k}", params={"lang": "EN", "time": y, "c_orig": "TR"}, headers=UA, timeout=600)
            oz["dilim"][f"{k}_{y}"] = {"durum": r.status_code, "boy": len(r.content)}
            if r.ok: open(f"{O}/{k}_{y}_TR.json", "w").write(r.text)
            else: oz["dilim"][f"{k}_{y}"]["bas"] = r.text[:300]
        except Exception as e:
            oz["dilim"][f"{k}_{y}"] = {"hata": str(e)[:200]}
json.dump(oz, open(f"{O}/ozet.json", "w"), indent=1); print(json.dumps(oz, indent=1)[:3000])

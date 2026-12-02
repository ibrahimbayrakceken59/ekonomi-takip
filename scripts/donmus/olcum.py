"""Kendini geliştirme ölçümü (GPT listesi). Beyan değil ölçüm: sicil, dersler, oturum ve eleştiri dosyalarından.
python olcum.py → data/kazanc/olcum.jsonl'a bir satır ekler ve yazdırır."""
import json, glob, re, datetime as dt, subprocess
import pandas as pd
S = [json.loads(l) for l in open("data/kazanc/sicil.jsonl")]
A = pd.read_csv("data/kazanc/sicil_alan.csv").set_index("id")
D = pd.DataFrame(S).join(A, on="id")
dog = D[D.tur == "dogrulayici"]
olu = {"finansal piyasa zamanlama", "coklu varlik kesiti"}  # dersler.jsonl ölü bölgeleri (D-zamanlama, D-genis-arama)
oturum = glob.glob("docs/oturumlar/*.md"); elest = glob.glob("docs/elestiri/*.md")
otonom = sum(1 for f in oturum if re.search(r"baslatan:\s*zamanlayici", open(f).read()))
ders_atfi = sum(len(set(re.findall(r"D-[a-z0-9-]+", open(f).read()))) for f in oturum)
kritik = sum(len(re.findall(r"(?im)^\s*[-*].*kritik", open(f).read())) for f in elest)
def hhi(s):
    p = s.value_counts(normalize=True); return round(float((p ** 2).sum()), 3)
satir = {"tarih": str(dt.date.today()), "dogrulayici_test": int(len(dog)), "gecen": int((dog.durum == "gecti").sum()),
         "etiketsiz_test": int(D.alan.isna().sum()),
         "alan_cesitliligi_hhi": hhi(D.alan.dropna()), "ulke_sayisi": int(D.ulke.dropna().nunique()),
         "olu_bolgede_test_son10": int(D.tail(10).alan.isin(olu).sum()),
         "ders_sayisi": sum(1 for _ in open("data/kazanc/dersler.jsonl")),
         "oturum": len(oturum), "oturumlarda_ders_atfi": ders_atfi, "otonom_oturum": otonom, "elestiri": len(elest), "kritik_bulgu": kritik,
         "canli_defter_ay": None}
try:
    out = subprocess.run(["git", "show", "origin/sue-veri:data/sue/defter_v2.csv"], capture_output=True, text=True).stdout
    satir["canli_defter_ay"] = max(0, len(out.strip().splitlines()) - 1) if out else 0
except Exception:
    pass
with open("data/kazanc/olcum.jsonl", "a") as f: f.write(json.dumps(satir, ensure_ascii=False) + "\n")
print(json.dumps(satir, ensure_ascii=False, indent=1))

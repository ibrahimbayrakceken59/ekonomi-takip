"""Kendini geliştirme ölçümü (GPT listesi). Beyan değil ölçüm: sicil, dersler, oturum ve eleştiri dosyalarından.
python olcum.py → data/kazanc/olcum.jsonl'a bir satır ekler ve yazdırır.
Sürüm 2 (3 Aralık 2026, eleştiri 2026-12-02 önemli 1): v1 'oturumlarda_ders_atfi' oturum dosyasında geçen her D-… kimliğini sayıyordu
(oturumun kendi yarattığı ders ve araç notları dahil → beyan ölçümü). v2 yalnız "## Ders etkisi" bölümündeki ve oturum dosyası eklenmeden
önce dersler.jsonl'da var olan kimlikleri sayar ('ders_atfi_v2'). Araç/erişim notları data/kazanc/arac_notlari.jsonl'a taşındı; ders_sayisi
yalnız dersler.jsonl. v1 alanı karşılaştırma için korunur.
Sürüm 3 (3 Aralık 2026 ikinci oturum, eleştiri 2026-12-03 önemli 2 ve küçük 1): 'ders_atfi_v3' yalnız "## Ders etkisi" bölümünde,
"karar değişikliği:" ifadesini içeren SATIRLARDAKİ (önceden var olan) kimlikleri sayar — uyum beyanı sayılmaz. ("→" işareti eleştiride önerilmişti ama 2 Aralık dosyasında uyum beyanları da "→" ile yazılmış; ayırt etmediği için alınmadı.)
'kritik_bulgu_v3': eleştiri dosyasında makinece okunur "kritik_sayisi: N" satırı varsa N, yoksa v2 kuralı (satır deseni).
v2 alanları ('ders_atfi_v2', 'kritik_bulgu') karşılaştırma için korunur.
Sürüm 4 (4 Aralık 2026, eleştiri 2026-12-03-2 önemli 2): sicilde tur "iptal" satırları (sicil.kaydet ile; ilgili = iptal edilen kimlik).
'dogrulayici_test_v4' iptal edilmiş kimlikleri saymaz; 'iptal_edilen' ayrı sayılır; 'dogrulayici_sonuclanan' yalnız gecti/gecmedi.
'etiketsiz_test' ve alan HHI iptal satırlarını dışlar (test değiller). v1–v3 alanları korunur; dogrulayici_test (v1) değişmeden kalır.
Sürüm 5 (5 Aralık 2026, eleştiri 2026-12-04 önemli 2): 'ders_atfi_v5' v3 satırlarından yalnız (i) "ders olmasaydı" ifadesini içeren
(karşı-olgusal yazılmış) ve (ii) bir eleştiri maddesine atıf yapmayan ("eleştiri 20…", "elestiri/20…") satırları sayar — eleştiriye uyum ders
etkisi sayılmaz. 'tarama_on_inancli': on_inanc alanı olan tarama kayıtları (Brier için ileride). v1–v4 alanları korunur."""
import json, glob, re, datetime as dt, subprocess
import pandas as pd
SURUM = 5
S = [json.loads(l) for l in open("data/kazanc/sicil.jsonl")]
A = pd.read_csv("data/kazanc/sicil_alan.csv").set_index("id")
D = pd.DataFrame(S).join(A, on="id")
dog = D[D.tur == "dogrulayici"]
iptal_id = set(D[D.tur == "iptal"].get("ilgili", pd.Series(dtype=object)).dropna())
Dt = D[D.tur != "iptal"]
olu = {"finansal piyasa zamanlama", "coklu varlik kesiti"}  # dersler.jsonl ölü bölgeleri (D-zamanlama, D-genis-arama)
oturum = glob.glob("docs/oturumlar/*.md"); elest = glob.glob("docs/elestiri/*.md")
otonom = sum(1 for f in oturum if re.search(r"baslatan:\s*zamanlayici", open(f).read()))
ders_atfi = sum(len(set(re.findall(r"D-[a-z0-9-]+", open(f).read()))) for f in oturum)
def _onceki_dersler(f):
    """Oturum dosyasının ilk eklendiği commit'in ebeveyninde dersler.jsonl'daki kimlikler (git yoksa boş küme)."""
    try:
        c = subprocess.run(["git", "log", "--diff-filter=A", "--format=%H", "--", f], capture_output=True, text=True).stdout.split()
        ref = (c[-1] + "^") if c else "HEAD"
        out = subprocess.run(["git", "show", f"{ref}:data/kazanc/dersler.jsonl"], capture_output=True, text=True).stdout
        return {json.loads(l)["id"] for l in out.splitlines() if l.strip()}
    except Exception:
        return set()
def _ders_etkisi_atfi(f):
    m = re.search(r"(?ms)^##\s*Ders etkisi\s*$(.*?)(?=^##\s|\Z)", open(f).read())
    return len(set(re.findall(r"D-[a-z0-9-]+", m.group(1))) & _onceki_dersler(f)) if m else 0
ders_atfi_v2 = sum(_ders_etkisi_atfi(f) for f in oturum)
def _ders_etkisi_atfi_v3(f):
    m = re.search(r"(?ms)^##\s*Ders etkisi\s*$(.*?)(?=^##\s|\Z)", open(f).read())
    if not m: return 0
    satirlar = [l for l in m.group(1).splitlines() if re.search(r"(?i)karar değişikliği:", l)]
    return len(set(re.findall(r"D-[a-z0-9-]+", "\n".join(satirlar))) & _onceki_dersler(f))
ders_atfi_v3 = sum(_ders_etkisi_atfi_v3(f) for f in oturum)
def _ders_etkisi_atfi_v5(f):
    m = re.search(r"(?ms)^##\s*Ders etkisi\s*$(.*?)(?=^##\s|\Z)", open(f).read())
    if not m: return 0
    satirlar = [l for l in m.group(1).splitlines() if re.search(r"(?i)karar değişikliği:", l) and re.search(r"(?i)ders olmasaydı", l)
                and not re.search(r"(?i)ele[sş]tiri[ /]+20\d\d", l)]
    return len(set(re.findall(r"D-[a-z0-9-]+", "\n".join(satirlar))) & _onceki_dersler(f))
ders_atfi_v5 = sum(_ders_etkisi_atfi_v5(f) for f in oturum)
kritik = sum(len(re.findall(r"(?im)^\s*[-*].*kritik", open(f).read())) for f in elest)
def _kritik_v3(f):
    m = re.search(r"(?im)^kritik_sayisi:\s*(\d+)", open(f).read())
    return int(m.group(1)) if m else len(re.findall(r"(?im)^\s*[-*].*kritik", open(f).read()))
kritik_v3 = sum(_kritik_v3(f) for f in elest)
def hhi(s):
    p = s.value_counts(normalize=True); return round(float((p ** 2).sum()), 3)
satir = {"tarih": str(dt.date.today()), "dogrulayici_test": int(len(dog)), "gecen": int((dog.durum == "gecti").sum()),
         "etiketsiz_test": int(Dt.alan.isna().sum()),
         "dogrulayici_test_v4": int((~dog.id.isin(iptal_id)).sum()), "iptal_edilen": int(dog.id.isin(iptal_id).sum()),
         "dogrulayici_sonuclanan": int(dog.durum.isin(["gecti", "gecmedi"]).sum()),
         "alan_cesitliligi_hhi": hhi(Dt.alan.dropna()), "ulke_sayisi": int(Dt.ulke.dropna().nunique()),
         "olu_bolgede_test_son10": int(Dt.tail(10).alan.isin(olu).sum()),
         "ders_sayisi": sum(1 for l in open("data/kazanc/dersler.jsonl") if l.strip()), "olcum_surumu": SURUM,
         "oturum": len(oturum), "oturumlarda_ders_atfi": ders_atfi, "ders_atfi_v2": ders_atfi_v2, "ders_atfi_v3": ders_atfi_v3, "ders_atfi_v5": ders_atfi_v5,
         "tarama_on_inancli": int(((D.tur == "tarama") & D.get("on_inanc", pd.Series(index=D.index, dtype=float)).notna()).sum()),
         "arac_notu_sayisi": sum(1 for l in open("data/kazanc/arac_notlari.jsonl") if l.strip()) if __import__("os").path.exists("data/kazanc/arac_notlari.jsonl") else 0, "otonom_oturum": otonom, "elestiri": len(elest), "kritik_bulgu": kritik, "kritik_bulgu_v3": kritik_v3,
         "canli_defter_ay": None}
try:
    out = subprocess.run(["git", "show", "origin/sue-veri:data/sue/defter_v2.csv"], capture_output=True, text=True).stdout
    satir["canli_defter_ay"] = max(0, len(out.strip().splitlines()) - 1) if out else 0
except Exception:
    pass
with open("data/kazanc/olcum.jsonl", "a") as f: f.write(json.dumps(satir, ensure_ascii=False) + "\n")
print(json.dumps(satir, ensure_ascii=False, indent=1))

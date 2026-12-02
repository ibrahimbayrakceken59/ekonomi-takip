"""Özgünlük denetimi: yeni hipotez metnini sicil ve katalogdaki önceki metinlerle karşılaştırır (karakter 3-5 gram TF-IDF kosinüs).
Benzerlik ≥ ESIK → "varyasyon": ön kayıtta hangi öncekinden farklı olduğu yazılmak zorunda. Kullanım: from ozgunluk import benzer; benzer("metin")"""
import json
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
ESIK = 0.35
def _korpus():
    S = [json.loads(l) for l in open("data/kazanc/sicil.jsonl")]
    K = pd.read_csv("data/kazanc/mekanizma_katalogu.csv").fillna("")
    return [("sicil:" + x["id"], x.get("ad", "")) for x in S] + [("katalog:" + str(r.no), r.mekanizma + " " + r.not_ve_en_ucuz_test) for r in K.itertuples()]
def benzer(metin, k=5, korpus=None):
    C = korpus or _korpus()
    v = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), lowercase=True).fit([t for _, t in C] + [metin])
    s = cosine_similarity(v.transform([metin]), v.transform([t for _, t in C]))[0]
    o = sorted(zip(s, [i for i, _ in C]), reverse=True)[:k]
    return [(i, round(float(x), 3)) for x, i in o]
if __name__ == "__main__":
    # geriye dönük ölçüm: her doğrulayıcı test, kendinden ÖNCEKİ sicil kayıtlarına karşı
    S = [json.loads(l) for l in open("data/kazanc/sicil.jsonl")]
    bilinen = {"F17b-SUE-EM": "F17-SUE", "F19-SUE-MOM": "F18-SUE-BIST", "F22-FAALIYET": "F18-SUE-BIST", "F18-SUE-BIST": "F17-SUE", "F15-TALEP": "F13-IPO", "H10c": "H10b"}
    sonuc = []
    for i, x in enumerate(S):
        if i == 0: continue
        onceki = [("sicil:" + y["id"], y.get("ad", "")) for y in S[:i]]
        b = benzer(x.get("ad", ""), k=1, korpus=onceki)[0]
        sonuc.append({"id": x["id"], "en_benzer": b[0].split(":")[1], "benzerlik": b[1], "bilinen_varyasyon": bilinen.get(x["id"], "")})
    D = pd.DataFrame(sonuc)
    v = D[D.bilinen_varyasyon != ""]
    yakalanan = ((v.benzerlik >= ESIK) & (v.en_benzer == v.bilinen_varyasyon)).sum()
    yanlis = ((D.bilinen_varyasyon == "") & (D.benzerlik >= ESIK) & ~D.id.str.match(r"^A\d|^B-")).sum()
    print(D.to_string()); print(f"bilinen varyasyon {len(v)}, yakalanan {yakalanan}; varyasyon olmayıp işaretlenen {yanlis} / {int((D.bilinen_varyasyon=='').sum())}")

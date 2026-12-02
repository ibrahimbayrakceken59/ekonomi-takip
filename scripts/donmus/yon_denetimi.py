"""Araştırma yönü denetimi (öz-sorgulama, ölçülebilir). Sicil + alan etiketleri + katalog → yoğunlaşma, ihmal edilen alanlar,
veri kolaylığı yanlılığı, tekrar eden başarısızlık aileleri. Sicili değiştirmez. python yon_denetimi.py → docs/yon_denetimi.md, data/kazanc/yon_denetimi.json"""
import json, math, collections
import pandas as pd
S = [json.loads(l) for l in open("data/kazanc/sicil.jsonl")]
A = pd.read_csv("data/kazanc/sicil_alan.csv").set_index("id")
K = pd.read_csv("data/kazanc/mekanizma_katalogu.csv").fillna("")
D = pd.DataFrame(S); D = D.join(A, on="id"); D["sira"] = range(len(D))
D["gecti"] = (D.durum == "gecti") | (D.get("hukum", pd.Series(index=D.index, dtype=object)) == "gecti")
eksik = D[D.alan.isna()].id.tolist()
def hhi(s):
    p = s.value_counts(normalize=True); return round(float((p ** 2).sum()), 3)
def pay(s, k): return round(float((s == k).mean()), 2)
son = D.tail(10)
rap = {"test_sayisi": len(D), "etiketsiz": eksik,
       "ulke_pay_tumu": D.ulke.value_counts(normalize=True).round(2).to_dict(), "ulke_pay_son10": son.ulke.value_counts(normalize=True).round(2).to_dict(),
       "alan_pay_tumu": D.alan.value_counts(normalize=True).round(2).to_dict(), "alan_pay_son10": son.alan.value_counts(normalize=True).round(2).to_dict(),
       "hhi_alan_tumu": hhi(D.alan), "hhi_alan_son10": hhi(son.alan),
       "veri_hazir_pay_tumu": round(float(D.veri_hazirdi.mean()), 2), "veri_hazir_pay_son10": round(float(son.veri_hazirdi.mean()), 2)}
# başarı oranı alan bazında (doğrulayıcı + geçmiş)
d2 = D[D.durum.isin(["gecti", "gecmedi", "sonuclandi"])]
rap["alan_basari"] = {a: {"n": int(len(g)), "gecti": int(g.gecti.sum())} for a, g in D.groupby("alan")}
# katalog: grup bazında test edilmemiş oranı
K["test"] = ~K.durum.str.startswith("test edilmedi")
rap["katalog_grup"] = {g: {"n": int(len(x)), "test_edilen": int(x.test.sum())} for g, x in K.groupby("grup")}
# uyarılar
uy = []
for k, v in rap["ulke_pay_son10"].items():
    if v >= 0.6: uy.append(f"Son 10 testin %{int(v*100)}'i tek ülkede ({k}); tüm geçmişte bu pay %{int(rap['ulke_pay_tumu'].get(k,0)*100)}.")
if rap["hhi_alan_son10"] > rap["hhi_alan_tumu"] * 1.3: uy.append(f"Alan yoğunlaşması arttı (HHI {rap['hhi_alan_tumu']} → son 10: {rap['hhi_alan_son10']}).")
if rap["veri_hazir_pay_son10"] >= 0.7: uy.append(f"Son 10 testin %{int(rap['veri_hazir_pay_son10']*100)}'i sistemde zaten olan veriyle yapıldı (veri kolaylığı yanlılığı riski).")
hic = [g for g, v in rap["katalog_grup"].items() if v["test_edilen"] == 0]
if hic: uy.append("Katalogda hiç test edilmemiş gruplar: " + ", ".join(hic) + ".")
for a, v in rap["alan_basari"].items():
    if v["n"] >= 5 and v["gecti"] == 0: uy.append(f"'{a}' alanında {v['n']} denemenin hiçbiri geçmedi → ölü bölge adayı; yeni test öncesi gerekçe şart.")
rap["uyarilar"] = uy
json.dump(rap, open("data/kazanc/yon_denetimi.json", "w"), ensure_ascii=False, indent=1)
with open("docs/yon_denetimi.md", "w") as f:
    f.write("# Araştırma yönü denetimi (otomatik)\n\n" + "\n".join(f"- {u}" for u in uy) + "\n\n```json\n" + json.dumps(rap, ensure_ascii=False, indent=1) + "\n```\n")
print("\n".join(uy))

"""Donmuş araştırma ortamı — sicil ve çevrimiçi yanlış keşif kontrolü (LORD++, Ramdas vd. 2017).
Kurallar (değiştirilemez; değişiklik ancak yeni sürüm numarasıyla ve geçmiş kayıtlar korunarak yapılır):
1. Her hipotez test edilmeden önce sicile 'kayitli' durumda yazılır (spesifikasyon + ön kayıt commit'i).
2. Doğrulayıcı (confirmatory) testler sırayla LORD++ ile değerlendirilir: i. teste ayrılan anlamlılık düzeyi α_i,
   o ana kadarki keşiflere bağlıdır. Geçmiş testlerin sonucu sonradan değiştirilemez.
3. Tarama (keşif) aileleri kendi içinde düzeltilir (SPA/StepM/FDR) ve sicile aile büyüklüğüyle yazılır; doğrulayıcı
   akışa ancak tek, önceden kaydedilmiş hipotez olarak girebilir.
4. Başarısızlıklar silinmez."""
import json, math, os, sys, datetime as dt

SURUM = "1.0"
YOL = os.path.join(os.path.dirname(__file__), "../../data/kazanc/sicil.jsonl")
ALFA = 0.05; W0 = ALFA / 2


def gamma(j):  # LORD++ ağırlık dizisi (toplamı ~1)
    return 0.0722 * math.log(max(j, 2)) / (j * math.exp(math.sqrt(math.log(j)))) if j >= 1 else 0.0


def oku():
    if not os.path.exists(YOL): return []
    return [json.loads(l) for l in open(YOL, encoding="utf-8") if l.strip()]


def yaz(kayitlar):
    with open(YOL, "w", encoding="utf-8") as f:
        for k in kayitlar: f.write(json.dumps(k, ensure_ascii=False) + "\n")


def lord_alfa(kayitlar):
    """Sıradaki doğrulayıcı test için α (LORD++)."""
    d = [k for k in kayitlar if k["tur"] == "dogrulayici" and k["durum"] in ("gecti", "gecmedi")]
    i = len(d) + 1
    redler = [j + 1 for j, k in enumerate(d) if k["durum"] == "gecti"]
    a = gamma(i) * W0
    if redler:
        a += (ALFA - W0) * gamma(i - redler[0])
        a += ALFA * sum(gamma(i - t) for t in redler[1:])
    return a, i


def kaydet(**k):
    s = oku()
    if any(x["id"] == k["id"] for x in s): raise ValueError("id var: " + k["id"])
    k.setdefault("durum", "kayitli"); k["kayit_zamani"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"); k["surum"] = SURUM
    s.append(k); yaz(s); return k


def sonuclandir(id_, p, etki, not_=""):
    s = oku(); k = next(x for x in s if x["id"] == id_)
    if k["durum"] != "kayitli": raise ValueError("zaten sonuçlandı")
    if k["tur"] == "dogrulayici":
        onceki = [x for x in s if x is not k]
        a, i = lord_alfa(onceki)
        k.update({"lord_sira": i, "alfa_i": a, "p": p, "durum": "gecti" if p <= a else "gecmedi"})
    else:
        k.update({"p": p, "durum": "sonuclandi"})
    k.update({"etki": etki, "not": not_, "sonuc_zamani": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
    yaz(s); return k


def ozet():
    s = oku()
    tar = [k for k in s if k["tur"] == "tarama"]
    dog = [k for k in s if k["tur"] == "dogrulayici"]
    gecm = [k for k in s if k["tur"] == "gecmis"]
    return {"kayit": len(s), "gecmis_kayit": len(gecm), "gecmis_gecen": sum(k.get("hukum") == "gecti" for k in gecm),
            "tarama_aileleri": len(tar), "taranan_hipotez": sum(k.get("aile_buyuklugu", 0) for k in tar),
            "dogrulayici_test": sum(k["durum"] in ("gecti", "gecmedi") for k in dog), "dogrulayici_gecen": sum(k["durum"] == "gecti" for k in dog),
            "siradaki_alfa": lord_alfa(s)[0]}


if __name__ == "__main__":
    print(json.dumps(ozet(), ensure_ascii=False, indent=1))

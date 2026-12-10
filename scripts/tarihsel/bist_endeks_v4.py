"""BIST pay endeksleri dönemsel değişiklikleri (katalog 37) — ön kayıt öncesi örneklem denetimi v4 (10 Aralık 2026 otonom oturumu).

Eleştiri 2026-12-09 önemli 1 ve küçük 1–2 için; ön kayıttan ÖNCE. v3 (bist_endeks_v3.py) DEĞİŞMEZ; bu betik v3 çıktısını okur.
- Ağdan borsaistanbul.com İSTENMEZ. Getiri/fiyat olay pencereleri içinde HESAPLANMAZ ve YAZILMAZ (D-veri-korlugu).
(1) Takvim denetimi (önemli 1): beklenen yürürlük çeyrekleri 2015T4–2026T4 (45) takvimden üretilir; her çeyrek için BIST 100 satırı
    v3 endeks_denetimi.csv'den, yoksa v3 duyurular.csv'deki liste tarihinden (yürürlük = liste tarihinden SONRAKİ ilk çeyrek başı) eşlenir
    ve nedeni (ör. basarisiz:http_kapali) yazılır. Hiç duyurusu olmayan çeyrek "basarisiz:duyuru_yok".
(2) Yahoo geçmiş kesimi (küçük 1) — kural veriye bakmadan: bir kod "yahoo_kesimi" sayılır, eğer BIST duyurularında (her endeks, her tür)
    Yahoo serisinin ilk tarihinden ≥ 30 gün önce bir duyuruda geçiyorsa (pay o tarihte işlem görüyordu, Yahoo geçmişi eksik)
    YA DA Yahoo ilk tarihi en az 3 kodla aynıysa (ortak kesim; 9 Ara eleştirisi 2024-03-21'de 9 kod gösterdi — bu kol yahoo_meta görülerek
    eklendi, yalnız metaveri; fiyat yok).
    Ana örneklem (BIST 100, 2015T4+) olaylarından kapsamı tam olmayanların nedeni: birlesme / yahoo_kesimi / seri_yok / diger.
(3) Bölünme/bedelsiz (küçük 2): Yahoo chart `events=split` metaverisi (tarih, pay/payda). Her olay için pencere
    [duyuru −30 g, yürürlük +30 g] içine düşen bölünme sayısı yazılır (fiyat yok).
    Düzeltme doğrulaması YALNIZ olay pencerelerinin DIŞINDA: kodun hiçbir olayının [duyuru −90 g, yürürlük +90 g] aralığına düşmeyen
    bölünmelerde, bölünme günü kapanışı / önceki işlem günü kapanışı r ile f = pay/payda karşılaştırılır:
    |ln r| < |ln r + ln f| ise "duzeltilmis", değilse "duzeltilmemis"; |ln f| < 0,05 ise "belirsiz" (sayılmaz).
    Ayrıca pencere dışında, ±3 gün içinde bölünme kaydı olmayan günlük düşüş < −%30 (BIST günlük fiyat sınırı bunu dışlar) sayılır:
    Yahoo'nun bölünme kaydı kaçırma oranı tahmini. Pencere içi fiyat okunmaz.
    ÖNCEDEN YAZILI KURAL (ön kayda aynen aktarılacak): doğrulama örneğinde n ≥ 20 ve düzeltilmiş payı ≥ %95 ise birincil analiz Yahoo
    kapanışını olduğu gibi kullanır, penceresinde bölünme olan olaylar yalnız duyarlılıkta dışlanır; aksi halde birincil analizde
    penceresinde bölünme olan olaylar dışlanır ve sayılır. Pencere dışı açıklanmamış sıçrama oranı > %20 ise ön kayıt ayrıca
    "pencere içi açıklanmamış < −%30 günlük düşüş olan olay dışlanır" kuralını birincile koyar.
Çalıştırma: python scripts/tarihsel/bist_endeks_v4.py  (YAHOO=0: yalnız (1) ve (2))
Çıktı: sonuc/bist_endeks4/ (takvim_denetimi.csv, kapsam_nedeni.csv, bolunmeler.csv, bolunme_dogrulama.csv, olay_bolunme.csv, ozet.txt)"""
import csv, json, math, os, time
from collections import Counter
from datetime import date, datetime, timedelta, timezone

G3 = os.environ.get("BIST_GIRDI3", "sonuc/bist_endeks3")
O = os.environ.get("BIST_CIKTI", "sonuc/bist_endeks4")
ANA_ENDEKS = "BIST 100"
ILK_CEYREK, SON_CEYREK = (2015, 4), (2026, 4)


def oku(ad):
    return list(csv.DictReader(open(f"{G3}/{ad}", encoding="utf-8")))


def csvyaz(ad, rows):
    if not rows:
        open(f"{O}/{ad}", "w").write(""); return
    alanlar = list(dict.fromkeys(k for r in rows for k in r))
    with open(f"{O}/{ad}", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=alanlar); w.writeheader(); w.writerows(rows)


def ceyrekler(ilk=ILK_CEYREK, son=SON_CEYREK):
    y, q = ilk; out = []
    while (y, q) <= son:
        out.append(f"{y}T{q}"); q += 1
        if q == 5: y, q = y + 1, 1
    return out


def ceyrek(tarih):
    d = date.fromisoformat(tarih[:10]); return f"{d.year}T{(d.month - 1) // 3 + 1}"


def sonraki_ceyrek(liste_tarihi):
    """Liste tarihinden SONRAKİ ilk çeyrek başının çeyreği (aynı gün çeyrek başıysa o çeyrek değil, sonraki)."""
    d = date.fromisoformat(liste_tarihi[:10]); q = (d.month - 1) // 3 + 1
    y, q = (d.year + 1, 1) if q == 4 else (d.year, q + 1)
    return f"{y}T{q}"


def takvim_denetimi(den, duyurular):
    """45 satır: her beklenen çeyrek için BIST 100 durumu."""
    by_q = {}
    for x in den:
        by_q.setdefault(ceyrek(x["yururluk_bas"]), x)
    yur_yok = {}
    for d in duyurular:
        if not d.get("yururluk_bas") and d.get("liste_tarihi"):
            yur_yok.setdefault(sonraki_ceyrek(d["liste_tarihi"]), d)
    rows = []
    for q in ceyrekler():
        if q in by_q:
            x = by_q[q]
            rows.append({"ceyrek": q, "duyuru_id": x["duyuru_id"], "yururluk_bas": x["yururluk_bas"], "durum": x["durum"],
                         "neden": x.get("sorunlar", ""), "alinacak": x["alinacak"], "cikarilacak": x["cikarilacak"], "yedek": x["yedek"]})
        elif q in yur_yok:
            d = yur_yok[q]
            rows.append({"ceyrek": q, "duyuru_id": d["id"], "liste_tarihi": d["liste_tarihi"], "durum": "basarisiz",
                         "neden": d.get("neden") or d.get("v2_neden") or "yururluk_yok", "alinacak": "", "cikarilacak": "", "yedek": ""})
        else:
            rows.append({"ceyrek": q, "duyuru_id": "", "durum": "basarisiz", "neden": "duyuru_yok", "alinacak": "", "cikarilacak": "", "yedek": ""})
    return rows


def yahoo_kesimi(olaylar, meta, gun=30, ortak=3):
    """Kod -> True eğer (A) en erken duyurusu Yahoo ilk tarihinden ≥ gun önceyse ya da (B) Yahoo ilk tarihi ≥ ortak kodla aynıysa
    (BIST'te aynı gün ≥3 halka arz olağan değil; ortak başlangıç Yahoo veri kesimidir). (B) yalnız olaylarda geçen kodlar için."""
    ilk = {m["kod"]: m.get("ilk", "") for m in meta}
    say = Counter(v for v in ilk.values() if v and v > "2010-01-04")
    erken = {}
    for o in olaylar:
        if o["kod"] and o["duyuru_tarihi"]:
            erken[o["kod"]] = min(erken.get(o["kod"], "9999"), o["duyuru_tarihi"])
    out = {}
    for k, e in erken.items():
        i = ilk.get(k, "")
        out[k] = bool(i) and ((date.fromisoformat(i) - date.fromisoformat(e)).days >= gun or say[i] >= ortak)
    return out


def kapsam_nedeni(kap, kesim, birlesme_kodlari, meta_kodlari):
    rows = []
    for r in kap:
        if r["endeks"] != ANA_ENDEKS or r["yururluk_bas"] < "2015-10":
            continue
        if r["tam"] == "1":
            neden = ""
        elif r["kod"] in birlesme_kodlari:
            neden = "birlesme"
        elif kesim.get(r["fiyat_kodu"]):
            neden = "yahoo_kesimi"
        elif r["fiyat_kodu"] not in meta_kodlari or r["dolu_kapanis"] == "0":
            neden = "seri_yok"
        else:
            neden = "diger_kismi"
        rows.append({**r, "eksik_nedeni": neden})
    return rows


def pencere(o, gun):
    a = date.fromisoformat(o["duyuru_tarihi"][:10]) - timedelta(days=gun)
    b = date.fromisoformat(o["yururluk_bas"][:10]) + timedelta(days=gun)
    return a.isoformat(), b.isoformat()


def dogrula(r, f):
    """r: bölünme günü kapanış oranı, f: pay/payda. Döner: duzeltilmis / duzeltilmemis / belirsiz."""
    if f <= 0 or abs(math.log(f)) < 0.05 or r is None or r <= 0:
        return "belirsiz"
    lr = math.log(r)
    return "duzeltilmis" if abs(lr) < abs(lr + math.log(f)) else "duzeltilmemis"


def main():
    os.makedirs(O, exist_ok=True)
    log = []

    def yaz(b, x):
        s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, default=str)[:4000]
        log.append(f"### {b}\n{s}\n"); print(b, s[:400], flush=True)

    den, duy, olaylar, kap, meta = oku("endeks_denetimi.csv"), oku("duyurular.csv"), oku("olaylar.csv"), oku("olay_kapsama.csv"), oku("yahoo_meta.csv")
    td = takvim_denetimi(den, duy)
    csvyaz("takvim_denetimi.csv", td)
    yaz("takvim denetimi BIST 100 (2015T4–2026T4)", {"beklenen": len(td), "mevcut": sum(r["durum"] != "basarisiz" for r in td),
        "eksik": [(r["ceyrek"], r["neden"]) for r in td if r["durum"] == "basarisiz"],
        "mevcut_alinacak": sum(int(r["alinacak"]) for r in td if r["durum"] != "basarisiz"),
        "mevcut_cikarilacak": sum(int(r["cikarilacak"]) for r in td if r["durum"] != "basarisiz")})
    son8 = ceyrekler()[-8:]
    yaz("son 8 çeyrek", {q: next(r["durum"] for r in td if r["ceyrek"] == q) for q in son8})

    import importlib.util, pathlib
    _p = pathlib.Path(__file__).resolve().parent / "bist_endeks_v3.py"
    _s = importlib.util.spec_from_file_location("v3", _p); v3 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v3)
    esl = {e["eski"]: e["yeni"] for e in oku("kod_esleme.csv") if e["karar"] == "kabul"}
    olaylar_f = [{**o, "kod": esl.get(o["kod"], o["kod"])} for o in olaylar]
    kesim = yahoo_kesimi(olaylar_f, meta)
    yaz("yahoo_kesimi kodları (tüm endeksler)", sorted(k for k, v in kesim.items() if v))
    kn = kapsam_nedeni(kap, kesim, set(v3.BIRLESME), {m["kod"] for m in meta if m.get("satir") not in ("", "0")})
    csvyaz("kapsam_nedeni.csv", kn)
    yaz("BIST 100 ana örneklem kapsam eksik nedenleri", {t: dict(Counter(r["eksik_nedeni"] for r in kn if r["tur"] == t)) for t in ("alinacak", "cikarilacak", "yedek")})
    yaz("yahoo_kesimi olayları (BIST 100 ana örneklem)", [(r["yururluk_bas"][:7], r["tur"], r["kod"], r["dolu_kapanis"], r["takvim_gunu"]) for r in kn if r["eksik_nedeni"] == "yahoo_kesimi"])
    if os.environ.get("YAHOO", "1") == "0":
        open(f"{O}/ozet.txt", "w").write("\n".join(log)); return

    import requests
    S = requests.Session(); S.headers["User-Agent"] = "ekonomi-takip-arastirma/1.0"
    ana = [o for o in olaylar_f if o["endeks"] == ANA_ENDEKS and o["yururluk_bas"] >= "2015-10" and o["kod"]]
    kodlar = sorted({o["kod"] for o in olaylar_f if o["kod"]})
    p1 = int(datetime(2010, 1, 1, tzinfo=timezone.utc).timestamp()); p2 = int(time.time())
    bol, dog, hata = [], [], Counter()
    bol_kod = {}
    for kd in kodlar:
        try:
            r = S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{kd}.IS",
                      params=dict(period1=p1, period2=p2, interval="1d", events="split"), timeout=40)
            if r.status_code != 200:
                hata[str(r.status_code)] += 1; time.sleep(0.7); continue
            res = r.json()["chart"]["result"][0]
        except Exception as e:
            hata[type(e).__name__] += 1; time.sleep(0.7); continue
        sp = (res.get("events") or {}).get("splits") or {}
        ts = res.get("timestamp") or []; cl = res["indicators"]["quote"][0].get("close") or []
        seri = [(time.strftime("%Y-%m-%d", time.gmtime(t)), c) for t, c in zip(ts, cl) if c is not None]
        ol_k = [o for o in olaylar_f if o["kod"] == kd and o["duyuru_tarihi"] and o["yururluk_bas"]]
        genis = [pencere(o, 90) for o in ol_k]
        dis = lambda g: not any(a <= g <= b for a, b in genis)
        liste = []
        for v in sp.values():
            g = time.strftime("%Y-%m-%d", time.gmtime(v["date"])); f = (v.get("numerator") or 0) / (v.get("denominator") or 1)
            liste.append(g)
            bol.append({"kod": kd, "tarih": g, "pay": v.get("numerator"), "payda": v.get("denominator"), "oran": v.get("splitRatio", "")})
            if dis(g):
                i = next((j for j, (d, _) in enumerate(seri) if d >= g), None)
                rr = seri[i][1] / seri[i - 1][1] if i not in (None, 0) else None
                if rr is not None and not (dis(seri[i - 1][0]) and dis(seri[i][0])):
                    continue
                dog.append({"kod": kd, "tarih": g, "f": round(f, 4), "sinif": dogrula(rr, f)})
        bol_kod[kd] = liste
        # pencere dışı açıklanmamış < -%30 günlük düşüş
        for j in range(1, len(seri)):
            d0, c0 = seri[j - 1]; d1, c1 = seri[j]
            if c0 > 0 and c1 / c0 < 0.7 and dis(d0) and dis(d1):
                yakin = any(abs((date.fromisoformat(d1) - date.fromisoformat(s)).days) <= 3 for s in liste)
                hata["dusus_aciklanmis" if yakin else "dusus_aciklanmamis"] += 1
        time.sleep(0.7)
    csvyaz("bolunmeler.csv", bol); csvyaz("bolunme_dogrulama.csv", dog)
    sinif = Counter(d["sinif"] for d in dog)
    n = sinif["duzeltilmis"] + sinif["duzeltilmemis"]
    pay = sinif["duzeltilmis"] / n if n else float("nan")
    acik, aciksiz = hata["dusus_aciklanmis"], hata["dusus_aciklanmamis"]
    yaz("bölünme kayıtları", {"kod": len(kodlar), "bolunmeli_kod": sum(1 for v in bol_kod.values() if v), "bolunme": len(bol), "istek_hata": {k: v for k, v in hata.items() if not k.startswith("dusus")}})
    yaz("pencere dışı düzeltme doğrulaması", {"sinif": dict(sinif), "n": n, "duzeltilmis_payi": round(pay, 3) if n else None})
    yaz("pencere dışı < -%30 günlük düşüş", {"bolunme_kaydiyla": acik, "kayitsiz": aciksiz,
        "kayitsiz_orani": round(aciksiz / (acik + aciksiz), 3) if acik + aciksiz else None})
    ob = []
    for o in ana:
        a, b = pencere(o, 30)
        ob.append({"duyuru_id": o["duyuru_id"], "yururluk_bas": o["yururluk_bas"], "tur": o["tur"], "kod": o["kod"],
                   "bolunme_pencerede": sum(1 for g in bol_kod.get(o["kod"], []) if a <= g <= b)})
    csvyaz("olay_bolunme.csv", ob)
    yaz("BIST 100 ana örneklem: penceresinde bölünme olan olay", {t: {"olay": sum(1 for x in ob if x["tur"] == t),
        "bolunmeli": sum(1 for x in ob if x["tur"] == t and x["bolunme_pencerede"] > 0)} for t in ("alinacak", "cikarilacak", "yedek")})
    kural = ("birincil: Yahoo kapanışı olduğu gibi; bölünmeli olay yalnız duyarlılıkta dışlanır" if n >= 20 and pay >= 0.95
             else "birincil: penceresinde bölünme olan olay dışlanır")
    if acik + aciksiz and aciksiz / (acik + aciksiz) > 0.2:
        kural += "; ayrıca pencere içi açıklanmamış < -%30 düşüşlü olay dışlanır"
    yaz("önceden yazılı kuralın sonucu", kural)
    open(f"{O}/ozet.txt", "w").write("\n".join(log))


if __name__ == "__main__":
    main()

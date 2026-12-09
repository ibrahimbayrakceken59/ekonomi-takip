"""BIST pay endeksleri dönemsel değişiklikleri (katalog 37) — olay listesi v3 + eski→yeni kod eşlemesi (9 Aralık 2026 otonom oturumu).

Eleştiri 2026-12-08 önemli 1 (endeks × dönem denetimi), küçük 1–3 ve 2026-12-07 önemli 2'nin kalanı (kod eşlemesi) için; ön kayıttan ÖNCE.
- Ağdan borsaistanbul.com İSTENMEZ: v2'nin sakladığı ham HTML'ler (sonuc/bist_endeks2/ham) v3 ayrıştırıcıyla çevrimdışı yeniden işlenir.
- Getiri/fiyat HESAPLANMAZ ve YAZILMAZ (D-veri-korlugu). Yahoo'dan yalnız: satır sayısı, ilk/son tarih, boş kapanış, chart meta adı
  (longName/shortName), ilk işlem tarihi ve olay penceresinde dolu kapanış SAYISI.
- Kod eşleme kuralı (veriye bakmadan, bu dosyada sabit; aday listesi bilgiye dayalıdır, KAP'tan doğrulanamadı):
  Bir eski kod için aday yeni kod ancak (i) Yahoo serisinin ilk tarihi ≤ eski kodun en erken olay duyurusu − 30 gün VE
  (ii) eski kodun 2015T4+ her olay penceresinde [duyuru −30 g, yürürlük +30 g] dolu kapanış ≥ %90 XU100 takvim günü ise KABUL edilir.
  Aksi halde RED; o olaylar "eşlenemedi" diye dışlanır ve sayılır. Birleşmeyle ortadan kalkan kodlar (SISE'ye: TRKCM, SODA, ANACM;
  OYAKC'ye: ADANA, ADNAC, ASLAN, BOLUC, MRDIN) eşlenmez: birleşen şirketin fiyat geçmişi devralan şirketin serisinde yoktur.
Çalıştırma: python scripts/tarihsel/bist_endeks_v3.py  (YAHOO=0 ortam değişkeniyle yalnız çevrimdışı olay listesi)
Çıktı: sonuc/bist_endeks3/ (duyurular.csv, olaylar.csv, endeks_denetimi.csv, kod_esleme.csv, yahoo_meta.csv, olay_kapsama.csv, ozet.txt)"""
import csv, gzip, importlib.util, json, os, pathlib, sys, time
from collections import Counter
from datetime import datetime, timezone

GIRDI = os.environ.get("BIST_GIRDI", "sonuc/bist_endeks2")
O = os.environ.get("BIST_CIKTI", "sonuc/bist_endeks3")
ANA_BAS = "2015-10"  # ana örneklem: yürürlük 2015T4+

_p = pathlib.Path(__file__).resolve().parent / "bist_endeks_metaveri.py"
_s = importlib.util.spec_from_file_location("bem", _p); bem = importlib.util.module_from_spec(_s); _s.loader.exec_module(bem)

# Eski kod -> aday yeni kod (yeniden adlandırma; bilgiye dayalı aday, yukarıdaki (i)+(ii) kuralıyla Yahoo metaverisinde sınanır)
ESLEME_ADAY = {"KOZAA": "TRMET", "KOZAL": "TRALT", "IPEKE": "TRENJ", "GUSGR": "TURSG", "AVISA": "AGESA", "YAZIC": "AGHOL", "TEKST": "ICBCT"}
BIRLESME = {"TRKCM": "SISE", "SODA": "SISE", "ANACM": "SISE", "ADANA": "OYAKC", "ADNAC": "OYAKC", "ASLAN": "OYAKC", "BOLUC": "OYAKC", "MRDIN": "OYAKC"}


def csvyaz(ad, rows):
    if not rows:
        open(f"{O}/{ad}", "w").write(""); return
    alanlar = list(dict.fromkeys(k for r in rows for k in r))
    with open(f"{O}/{ad}", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=alanlar); w.writeheader(); w.writerows(rows)


def olay_listesi(log):
    drows, olaylar, den = [], [], []
    v2 = list(csv.DictReader(open(f"{GIRDI}/duyurular.csv")))
    for d in v2:
        f = f"{GIRDI}/ham/{d['id']}.html.gz"
        r = {"id": d["id"], "liste_tarihi": d["liste_tarihi"], "v2_durum": d.get("durum", ""), "v2_neden": d.get("neden", "")}
        if not os.path.exists(f):
            r.update(durum="basarisiz", neden=d.get("neden") or "ham_yok"); drows.append(r); continue
        p = bem.ayristir(gzip.open(f, "rt", encoding="utf-8").read())
        eksik = [n for n, v in [("duyuru_tarihi", p["duyuru_tarihi"]), ("yururluk", p["yururluk_bas"])] if not v]
        ed, sor = bem.endeks_denetimi(p)
        r.update(duyuru_tarihi=p["duyuru_tarihi"], yururluk_bas=p["yururluk_bas"], yururluk_bit=p["yururluk_bit"], tablo_sayisi=p["tablo_sayisi"],
                 satir=len(p["satirlar"]), kodlu_satir=sum(1 for s in p["satirlar"] if s["kod"]), sorunlar="|".join(p["sorunlar"])[:300],
                 endeks_denetimi=ed, endeks_sorunlari="|".join(sor))
        if eksik:
            r.update(durum="basarisiz", neden="eksik:" + ",".join(eksik))
        elif ed == "basarisiz":
            r.update(durum="basarisiz", neden="|".join(sor))
        else:
            r.update(durum="basarili" if ed == "tam" else "kismi", neden="|".join(sor))
            for s in p["satirlar"]:
                olaylar.append({"duyuru_id": d["id"], "duyuru_tarihi": d["liste_tarihi"] or p["duyuru_tarihi"], "metin_tarihi": p["duyuru_tarihi"],
                                "yururluk_bas": p["yururluk_bas"], "yururluk_bit": p["yururluk_bit"],
                                **{x: s[x] for x in ("endeks", "tur", "sira", "kod", "unvan", "hata")}})
        drows.append(r)
        if p["yururluk_bas"]:
            s100 = [s for s in p["satirlar"] if s["endeks"] == bem.ANA_ENDEKS and s["kod"]]
            den.append({"yururluk_bas": p["yururluk_bas"], "duyuru_id": d["id"], "durum": r["durum"],
                        "alinacak": sum(s["tur"] == "alinacak" for s in s100), "cikarilacak": sum(s["tur"] == "cikarilacak" for s in s100),
                        "yedek": sum(s["tur"] == "yedek" for s in s100), "sorunlar": "|".join(sor)})
    return drows, olaylar, den


def main():
    os.makedirs(O, exist_ok=True)
    log = []

    def yaz(b, x):
        s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, default=str)[:4000]
        log.append(f"### {b}\n{s}\n"); print(b, s[:400], flush=True)

    drows, olaylar, den = olay_listesi(log)
    csvyaz("duyurular.csv", drows); csvyaz("olaylar.csv", olaylar); csvyaz("endeks_denetimi.csv", den)
    yaz("duyuru sonuçları (v3)", {"aday": len(drows), "durum": Counter(d["durum"] for d in drows),
                                 "neden": Counter(d.get("neden", "") for d in drows if d["durum"] != "basarili")})
    v2_v3 = Counter((d["v2_durum"], d["durum"]) for d in drows)
    yaz("v2 → v3 duyuru durumu", {f"{a}->{b}": n for (a, b), n in v2_v3.items()})
    ana = [x for x in den if x["yururluk_bas"] >= ANA_BAS]
    yaz("ana örneklem BIST 100 (yürürlük 2015T4+)", {"donem": len({x['yururluk_bas'] for x in ana if x['durum'] != 'basarisiz'}),
        "alinacak": sum(x["alinacak"] for x in ana if x["durum"] != "basarisiz"), "cikarilacak": sum(x["cikarilacak"] for x in ana if x["durum"] != "basarisiz"),
        "yedek": sum(x["yedek"] for x in ana if x["durum"] != "basarisiz"), "kismi": [x["yururluk_bas"] for x in ana if x["durum"] == "kismi"],
        "basarisiz": [x["yururluk_bas"] for x in ana if x["durum"] == "basarisiz"]})
    if os.environ.get("YAHOO", "1") == "0":
        open(f"{O}/ozet.txt", "w").write("\n".join(log)); return

    import requests, pandas as pd
    S = requests.Session(); S.headers["User-Agent"] = "ekonomi-takip-arastirma/1.0"
    kodlar = sorted({o["kod"] for o in olaylar if o["kod"]} | set(ESLEME_ADAY.values()) | set(BIRLESME.values()) | {"XU100", "XU030"})
    p1 = int(datetime(2010, 1, 1, tzinfo=timezone.utc).timestamp()); p2 = int(time.time())
    meta, gunler = [], {}
    for kd in kodlar:
        satir = {"kod": kd, "http": None, "satir": 0, "ilk": "", "son": "", "bos_kapanis": "", "ad": "", "ilk_islem": "", "hata": ""}
        try:
            r = S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{kd}.IS", params=dict(period1=p1, period2=p2, interval="1d"), timeout=40)
            satir["http"] = r.status_code
            if r.status_code == 200:
                res = r.json()["chart"]["result"][0]; mt = res.get("meta", {})
                ts = res.get("timestamp") or []; cl = res["indicators"]["quote"][0].get("close") or []
                dolu = {time.strftime("%Y-%m-%d", time.gmtime(t)) for t, c in zip(ts, cl) if c is not None}
                gunler[kd] = dolu
                fte = mt.get("firstTradeDate")
                satir.update(satir=len(ts), ilk=time.strftime("%Y-%m-%d", time.gmtime(ts[0])) if ts else "",
                             son=time.strftime("%Y-%m-%d", time.gmtime(ts[-1])) if ts else "", bos_kapanis=len(ts) - len(dolu),
                             ad=(mt.get("longName") or mt.get("shortName") or "")[:80],
                             ilk_islem=time.strftime("%Y-%m-%d", time.gmtime(fte)) if isinstance(fte, (int, float)) else "")
            else:
                satir["hata"] = r.text[:120]
        except Exception as e:
            satir["hata"] = str(e)[:120]
        meta.append(satir); time.sleep(0.7)
    csvyaz("yahoo_meta.csv", meta)
    takvim = sorted(gunler.get("XU100", set()))

    def pencere(o):
        import pandas as pd
        a = (pd.Timestamp(o["duyuru_tarihi"]) - pd.Timedelta(days=30)).strftime("%Y-%m-%d")
        b = (pd.Timestamp(o["yururluk_bas"]) + pd.Timedelta(days=30)).strftime("%Y-%m-%d")
        return [g for g in takvim if a <= g <= b]

    def dolu_oran(kod, o):
        tk = pencere(o); d = gunler.get(kod, set())
        return len(tk), sum(1 for g in tk if g in d)

    # Kod eşleme kuralı (i)+(ii)
    esl = []
    for eski, yeni in sorted(ESLEME_ADAY.items()):
        ol = [o for o in olaylar if o["kod"] == eski and o["yururluk_bas"] >= ANA_BAS]
        m = next((x for x in meta if x["kod"] == yeni), {})
        if not ol:
            esl.append({"eski": eski, "yeni": yeni, "olay": 0, "karar": "olay_yok", "yeni_ad": m.get("ad", ""), "yeni_ilk": m.get("ilk", "")}); continue
        enerken = min(o["duyuru_tarihi"] for o in ol)
        sinir = (pd.Timestamp(enerken) - pd.Timedelta(days=30)).strftime("%Y-%m-%d")
        k1 = bool(m.get("ilk")) and m["ilk"] <= sinir
        oranlar = [dolu_oran(yeni, o) for o in ol]
        k2 = all(t > 0 and n >= 0.9 * t for t, n in oranlar)
        esl.append({"eski": eski, "yeni": yeni, "olay": len(ol), "en_erken_duyuru": enerken, "yeni_ilk": m.get("ilk", ""), "yeni_ad": m.get("ad", ""),
                    "kural_i": int(k1), "kural_ii": int(k2), "tam_pencere": sum(1 for t, n in oranlar if t > 0 and n >= 0.9 * t),
                    "karar": "kabul" if (k1 and k2) else "red"})
    csvyaz("kod_esleme.csv", esl)
    kabul = {e["eski"]: e["yeni"] for e in esl if e["karar"] == "kabul"}
    yaz("kod eşleme", esl)

    kap = []
    for o in olaylar:
        if not o["kod"] or not o["duyuru_tarihi"] or not o["yururluk_bas"]:
            continue
        kod_f = kabul.get(o["kod"], o["kod"])
        t, n = dolu_oran(kod_f, o)
        kap.append({"duyuru_id": o["duyuru_id"], "yururluk_bas": o["yururluk_bas"], "endeks": o["endeks"], "tur": o["tur"], "kod": o["kod"],
                    "fiyat_kodu": kod_f, "esleme": "esleme" if kod_f != o["kod"] else ("birlesme" if o["kod"] in BIRLESME else ""),
                    "takvim_gunu": t, "dolu_kapanis": n, "tam": int(t > 0 and n >= 0.9 * t)})
    csvyaz("olay_kapsama.csv", kap)
    kp = pd.DataFrame(kap)
    kp = kp[(kp.endeks == bem.ANA_ENDEKS) & (kp.yururluk_bas >= ANA_BAS)]
    oz = kp.groupby("tur").agg(olay=("kod", "size"), tam=("tam", "sum"), hic_yok=("dolu_kapanis", lambda s: int((s == 0).sum())),
                                esleme_ile=("esleme", lambda s: int((s == "esleme").sum())), birlesme=("esleme", lambda s: int((s == "birlesme").sum()))).reset_index()
    yaz("BIST 100 ana örneklem kapsaması (v3, eşleme sonrası)", oz.to_dict("records"))
    yaz("hâlâ serisi olmayan kodlar (ana örneklem, BIST 100)", sorted({r.kod for r in kp.itertuples() if r.dolu_kapanis == 0}))
    open(f"{O}/ozet.txt", "w").write("\n".join(log))


if __name__ == "__main__":
    main()

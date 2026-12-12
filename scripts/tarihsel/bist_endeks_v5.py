"""BIST endeks dönemsel değişiklikleri (katalog 37) — kayıtsız kurumsal işlem ölçütü v5 (11 Aralık 2026 otonom oturumu).

Eleştiri 2026-12-10 önemli 1 için; ön kayıttan ÖNCE. v3 ve v4 DEĞİŞMEZ; bu betik v3/v4 çıktısını ve v4 fonksiyonlarını kullanır.
- Ağdan borsaistanbul.com İSTENMEZ. Olay pencerelerinin içi OKUNMAZ: yalnız kodun hiçbir olayının [duyuru −90 g, yürürlük +90 g]
  aralığına girmeyen ardışık iki işlem günü kullanılır (D-veri-korlugu). Pencere içi fiyat/getiri hesaplanmaz, yazılmaz.

Sorun (v4): "< −%30 günlük düşüş" ölçütü yalnız aşağı yönü ve f ≥ 1,43 bölünmeleri görür; kayıtlı bölünmelerin %36'sı daha küçük.
Gerekçe: BIST pay piyasasında günlük fiyat değişim sınırı ±%20 (BISTECH, 30.11.2015 sonrası baz fiyat = önceki kapanış — bu oturumun
bilgisi; borsaistanbul.com otomatik erişime kapalı olduğu için belgeyle doğrulanmadı, aşağıdaki VERİ TANISI bu varsayımı sınar).
Sınır doğruysa ardışık iki işlem günü arasında |kapanış değişimi| > ~%20 ancak kurumsal işlem (bedelsiz/bölünme/birleşme/sermaye azaltımı),
sınırsız ilk işlem günü ya da veri hatasıdır.

ÖNCEDEN YAZILI KURAL (veri görülmeden, bu commit'te):
(1) Gün çifti: ardışık iki Yahoo işlem günü, aradaki takvim günü ≤ 5 ("kısa"; > 5 "uzun boşluk", ayrı sayılır, eşiğe girmez).
    r = kapanış_t / kapanış_{t-1}. "Kayıtsız": bölünme kaydı t'ye ±3 takvim günü içinde yok.
(2) Dönem: "once" (t < 2015-11-30) ve "sonra" (t ≥ 2015-11-30) ayrı.
(3) VERİ TANISI (sınırın varlığı), her dönem için ayrı, kısa ve kayıtsız gün çiftlerinde:
    L = |r−1| ∈ [%19, %20] olan gün sayısı; H = |r−1| ∈ (%21, %25] olan gün sayısı.
    L ≥ 20 ve H ≤ 0,5·L ise sınır varsayımı DOĞRULANDI → o dönemin eşiği T = %21; aksi halde DOĞRULANMADI → T = %30 (v4 eşiği), iki yön.
(4) Kayıtsız sıçrama: kısa ve kayıtsız gün çifti, |r−1| > T — iki yön ayrı sayılır: düşüş r < 1−T, yükseliş r > 1+T (simetrik yüzde).
(5) Kayıt kapsaması (ALT sınır tahmini, pencere dışı; 12 Ara düzeltmesi, eleştiri 2026-12-11 küçük 2a — önceki metin "üst sınır" diyordu): kayıtlı büyük işlem = pencere dışı bölünme kaydı, f = pay/payda,
    f ≥ 1/(1−T) (bedelsiz/bölünme; düzeltilmese düşüş eşiği aşardı) ya da f ≤ 1/(1+T) (ters bölünme). Kapsama = kayıtlı / (kayıtlı + kayıtsız düşüş/yükseliş).
    Kayıtsız sıçramaların bir kısmı veri hatası olabileceğinden kapsama ALT sınırdır (kayıtsız oranı üst sınır).
(6) Ön kayda aktarılacak birincil dışlama (bu betik pencere içine BAKMAZ; test oturumu uygular): olay penceresi [duyuru −30, yürürlük +30]
    içinde (4) tanımlı kayıtsız sıçrama (o dönemin T'siyle) olan olay birincilde dışlanır ve sayılır. Uzun boşluk ayrıca sayılır, dışlanmaz.
    "Yahoo kapanışı %98,8 düzeltilmiş" ifadesi yalnız "kayıtlı bölünmelerin düzeltilme oranı" adıyla kullanılır.
Çalıştırma: python scripts/tarihsel/bist_endeks_v5.py   Çıktı: sonuc/bist_endeks5/ (tani.csv, kayitsiz_sicrama.csv, ozet.txt)"""
import csv, importlib.util, json, os, pathlib, time
from collections import Counter
from datetime import date, datetime, timezone

_p = pathlib.Path(__file__).resolve().parent / "bist_endeks_v4.py"
_s = importlib.util.spec_from_file_location("v4", _p); v4 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v4)

G3 = os.environ.get("BIST_GIRDI3", "sonuc/bist_endeks3")
O = os.environ.get("BIST_CIKTI5", "sonuc/bist_endeks5")
BISTECH = "2015-11-30"
KISA_GUN = 5
YAKIN_GUN = 3
T_SINIR, T_YEDEK = 0.21, 0.30
BANT_L = (0.19, 0.20)
BANT_H = (0.21, 0.25)


def donem(g):
    return "sonra" if g >= BISTECH else "once"


def ciftler(seri, kayit_tarihleri, dis):
    """seri: [(YYYY-MM-DD, kapanış)], kayit_tarihleri: bölünme tarihleri, dis(g): g tüm olay pencerelerinin dışında mı.
    Döner: pencere dışı ardışık gün çiftleri [{tarih, r, gun, kisa, kayitli, donem}]."""
    kt = [date.fromisoformat(s) for s in kayit_tarihleri]
    out = []
    for j in range(1, len(seri)):
        d0, c0 = seri[j - 1]; d1, c1 = seri[j]
        if not (c0 and c0 > 0 and c1 and c1 > 0) or not (dis(d0) and dis(d1)):
            continue
        t0, t1 = date.fromisoformat(d0), date.fromisoformat(d1)
        out.append({"tarih": d1, "r": c1 / c0, "gun": (t1 - t0).days, "kisa": (t1 - t0).days <= KISA_GUN,
                    "kayitli": any(abs((t1 - k).days) <= YAKIN_GUN for k in kt), "donem": donem(d1)})
    return out


def tani(cf):
    """Kısa + kayıtsız çiftlerde L/H bant sayımı ve önceden yazılı karar; dönem başına."""
    sonuc = {}
    for dn in ("once", "sonra"):
        x = [abs(c["r"] - 1) for c in cf if c["donem"] == dn and c["kisa"] and not c["kayitli"]]
        L = sum(1 for a in x if BANT_L[0] <= a <= BANT_L[1])
        H = sum(1 for a in x if BANT_H[0] < a <= BANT_H[1])
        dogru = L >= 20 and H <= 0.5 * L
        sonuc[dn] = {"n": len(x), "L": L, "H": H, "sinir_dogrulandi": dogru, "T": T_SINIR if dogru else T_YEDEK}
    return sonuc


def sicrama(c, T):
    """Kısa, kayıtsız ve |r−1| > T ise 'dusus'/'yukselis', değilse None."""
    if not c["kisa"] or c["kayitli"]:
        return None
    if c["r"] < 1 - T:
        return "dusus"
    if c["r"] > 1 + T:
        return "yukselis"
    return None


def buyuk_kayit(f, T):
    """Kayıtlı bölünme düzeltilmese eşiği aşar mıydı: 'dusus' (f ≥ 1/(1−T)), 'yukselis' (f ≤ 1/(1+T)) ya da None."""
    if f <= 0:
        return None
    if f >= 1 / (1 - T):
        return "dusus"
    if f <= 1 / (1 + T):
        return "yukselis"
    return None


def bantlar(cf):
    """Betimsel histogram (kısa + kayıtsız), dönem başına; işaretli yüzde bantları."""
    kenar = [-1, -0.30, -0.25, -0.21, -0.20, -0.19, 0.19, 0.20, 0.21, 0.25, 0.30, 1e9]
    ad = ["<-30", "-30..-25", "-25..-21", "-21..-20", "-20..-19", "orta", "19..20", "20..21", "21..25", "25..30", ">30"]
    out = {}
    for dn in ("once", "sonra"):
        cnt = Counter()
        for c in cf:
            if c["donem"] != dn or not c["kisa"] or c["kayitli"]:
                continue
            a = c["r"] - 1
            for i in range(len(ad)):
                if kenar[i] < a <= kenar[i + 1] or (i == 0 and a <= kenar[1]):
                    cnt[ad[i]] += 1; break
        out[dn] = {k: cnt[k] for k in ad}
    return out


def bantlar_mutlak(cf):
    """12 Ara eki (eleştiri 2026-12-11 küçük 2b): tani() ile AYNI mutlak değer aralıkları (kısa + kayıtsız), dönem başına.
    Bantlar: [0, %19), [%19, %20] (= L), (%20, %21], (%21, %25] (= H), (%25, %30], > %30. Toplam = n."""
    ad = ["<19", "19..20", "20..21", "21..25", "25..30", ">30"]
    out = {}
    for dn in ("once", "sonra"):
        cnt = Counter()
        for c in cf:
            if c["donem"] != dn or not c["kisa"] or c["kayitli"]:
                continue
            a = abs(c["r"] - 1)
            k = ("<19" if a < 0.19 else "19..20" if a <= 0.20 else "20..21" if a <= 0.21 else
                 "21..25" if a <= 0.25 else "25..30" if a <= 0.30 else ">30")
            cnt[k] += 1
        out[dn] = {k: cnt[k] for k in ad}
    return out


def main():
    os.makedirs(O, exist_ok=True)
    log = []

    def yaz(b, x):
        s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, default=str)[:4000]
        log.append(f"### {b}\n{s}\n"); print(b, s[:400], flush=True)

    oku = lambda ad: list(csv.DictReader(open(f"{G3}/{ad}", encoding="utf-8")))
    olaylar = oku("olaylar.csv")
    esl = {e["eski"]: e["yeni"] for e in oku("kod_esleme.csv") if e["karar"] == "kabul"}
    olaylar_f = [{**o, "kod": esl.get(o["kod"], o["kod"])} for o in olaylar]
    kodlar = sorted({o["kod"] for o in olaylar_f if o["kod"]})

    import requests
    S = requests.Session(); S.headers["User-Agent"] = "ekonomi-takip-arastirma/1.0"
    p1 = int(datetime(2010, 1, 1, tzinfo=timezone.utc).timestamp()); p2 = int(time.time())
    tum_cift, kayitlar, hata = [], [], Counter()
    per_kod = {}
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
        genis = [v4.pencere(o, 90) for o in olaylar_f if o["kod"] == kd and o["duyuru_tarihi"] and o["yururluk_bas"]]
        dis = lambda g: not any(a <= g <= b for a, b in genis)
        ktar = []
        for v in sp.values():
            g = time.strftime("%Y-%m-%d", time.gmtime(v["date"])); f = (v.get("numerator") or 0) / (v.get("denominator") or 1)
            ktar.append(g)
            if dis(g):
                kayitlar.append({"kod": kd, "tarih": g, "f": f, "donem": donem(g)})
        cf = ciftler(seri, ktar, dis)
        per_kod[kd] = cf
        tum_cift.extend({**c, "kod": kd} for c in cf)
        time.sleep(0.7)

    yaz("istek", {"kod": len(kodlar), "hata": dict(hata), "pencere_disi_cift": len(tum_cift),
                  "uzun_bosluk": sum(1 for c in tum_cift if not c["kisa"])})
    tn = tani(tum_cift)
    yaz("VERİ TANISI (önceden yazılı karar)", tn)
    yaz("betimsel bantlar (kısa + kayıtsız, pencere dışı)", bantlar(tum_cift))
    rows, ozet = [], {}
    for dn in ("once", "sonra"):
        T = tn[dn]["T"]
        sic = Counter();
        for c in tum_cift:
            if c["donem"] != dn:
                continue
            s = sicrama(c, T)
            if s:
                sic[s] += 1
                rows.append({"kod": c["kod"], "tarih": c["tarih"], "r": round(c["r"], 4), "gun": c["gun"], "yon": s, "donem": dn, "T": T})
        kb = Counter(buyuk_kayit(k["f"], T) for k in kayitlar if k["donem"] == dn)
        kod_sayisi = len({r["kod"] for r in rows if r["donem"] == dn})
        ozet[dn] = {"T": T, "kayitsiz_dusus": sic["dusus"], "kayitsiz_yukselis": sic["yukselis"],
                    "kayitli_buyuk_dusus_turu": kb["dusus"], "kayitli_buyuk_yukselis_turu": kb["yukselis"],
                    "kayit_kapsamasi_dusus": round(kb["dusus"] / (kb["dusus"] + sic["dusus"]), 3) if kb["dusus"] + sic["dusus"] else None,
                    "kayit_kapsamasi_yukselis": round(kb["yukselis"] / (kb["yukselis"] + sic["yukselis"]), 3) if kb["yukselis"] + sic["yukselis"] else None,
                    "kayitsiz_sicramali_kod": kod_sayisi}
    yaz("pencere dışı kayıtsız sıçrama ve kayıt kapsaması (kapsama alt sınır)", ozet)
    # v4 ölçütüyle aynı veride karşılaştırma (eski yöntem): kısa/uzun ayrımı olmadan < -%30, kayıtsız
    v4_say = sum(1 for c in tum_cift if c["r"] < 0.7 and not c["kayitli"])
    yaz("eski ölçüt (v4: < -%30, kayıtsız, boşluk ayrımı yok) aynı veride", {"kayitsiz_dusus": v4_say})
    v4.O = O
    v4.csvyaz("kayitsiz_sicrama.csv", rows)
    v4.csvyaz("tani.csv", [{"donem": k, **v} for k, v in tn.items()])
    open(f"{O}/ozet.txt", "w").write("\n".join(log))


if __name__ == "__main__":
    main()

"""B-ENDEKS-1 doğrulayıcı test — BIST 100'e alınan paylar, duyuru sonrası → yürürlük öncesi net artık getiri (12 Aralık 2026 otonom oturumu).

Ön kayıt: docs/on_kayit_bist_endeks_2026_12.md (bu betikle AYNI commit'te, sicil kaydı B-ENDEKS-1 ile birlikte, veri çekilmeden önce).
v3/v4/v5 DEĞİŞMEZ; bu betik v3 (olaylar, kod eşleme) ve v4 (kapsam_nedeni) çıktılarını ve v5 fonksiyonlarını kullanır. borsaistanbul.com'a istek yok.

ÖNCEDEN YAZILI TANIMLAR (ön kayıtla birebir):
- Evren: v4 kapsam_nedeni.csv, endeks "BIST 100", tür "alinacak" (yürürlük 2015-10-01 … 2026-10-01; 40 dönem, 303 olay).
- Dışlamalar (sırayla, her biri sayılır): birlesme; seri_yok (borsadan çıkmış, hayatta kalma dışlaması); yahoo_kesimi (sabit liste YK_OLAY);
  endeks_yok (XU100.IS kapanışı yok); pencere_yok (giriş ≥ çıkış); fiyat_eksik (payın giriş ya da çıkış gününde kapanışı yok);
  kayitsiz_sicrama ([duyuru −30 g, yürürlük +30 g] içinde v5 tanımıyla, T(t) = %21 (t ≥ 2015-11-30) / %30).
- Giriş E = duyuru_tarihi'nden SONRAKİ ilk XU100 işlem günü kapanışı; çıkış X = yururluk_bas'tan ÖNCEKİ son XU100 işlem günü kapanışı.
- AR = C_X/C_E − I_X/I_E (I = XU100.IS kapanışı; ikisi de fiyat endeksi/fiyat getirisi). net = AR − MALIYET (%0,30 gidiş-dönüş).
- Birincil istatistik m = dönem (yururluk_bas) ortalamalarının eşit ağırlıklı ortalaması. p = max(p_boot, p_t):
  p_boot = merkezlenmiş dönem bootstrap'ı (B = 1.000.000, tohum 20261212), tek yönlü; p_t = tek yönlü t (sd = dönem ortalamalarının, df = D−1).
  Karar (sicil.sonuclandir): m > 0 ise p, değilse p = 1. Uygulama kararında tutucu α bağlayıcı.
Çalıştırma: python scripts/tarihsel/bist_endeks_v6.py   Çıktı: sonuc/bist_endeks6/ (olay.csv, donem.csv, ozet.json, ozet.txt)"""
import csv, importlib.util, json, math, os, pathlib, time
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone

_d = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("v5", _d / "bist_endeks_v5.py"); v5 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v5)
v4 = v5.v4

G3 = os.environ.get("BIST_GIRDI3", "sonuc/bist_endeks3")
G4 = os.environ.get("BIST_GIRDI4", "sonuc/bist_endeks4")
O = os.environ.get("BIST_CIKTI6", "sonuc/bist_endeks6")
MALIYET, MALIYET2 = 0.003, 0.006
B_BOOT, TOHUM = 1_000_000, 20261212
GENIS = 30
YK_LISTE = ["ARTMS", "ASGYO", "AVPGY", "BINHO", "GRTHO", "INVES", "KLRHO", "KTLEV", "MOGAN", "ODINE", "PASEU", "REEDR", "RGYAS", "SKYMD"]
YK_OLAY = {("2022-07-01", "INVES"), ("2023-01-01", "KLRHO"), ("2024-01-01", "ASGYO"), ("2024-04-01", "REEDR")}
DONEM_11632 = "2019-10-01"
ALT_DONEM_SINIR = "2021-01-01"


def giris_cikis(takvim, duyuru, yururluk):
    """takvim: sıralı XU100 işlem günleri. E = duyuru'dan sonraki ilk gün, X = yururluk'tan önceki son gün. (E, X) ya da None."""
    E = next((g for g in takvim if g > duyuru), None)
    X = next((g for g in reversed(takvim) if g < yururluk), None)
    if E is None or X is None or E >= X:
        return None
    return E, X


def ar(cs, ci, E, X):
    """cs, ci: {tarih: kapanış} pay ve endeks. Döner AR ya da None (eksik)."""
    if not all(cs.get(g) and ci.get(g) for g in (E, X)):
        return None
    return cs[X] / cs[E] - ci[X] / ci[E]


def sicrama_var(seri, ktar, a, b, esik=None):
    """[a, b] içinde v5 tanımıyla kayıtsız sıçrama var mı. esik None: T(t) (v5 tani sonucu: %21 sonra / %30 önce), iki yön.
    esik = ('dusus', 0.10): yalnız tek günlük düşüş < −%10 (duyarlılık s3)."""
    cf = v5.ciftler(seri, ktar, lambda g: a <= g <= b)
    for c in cf:
        if esik is None:
            if v5.sicrama(c, 0.21 if c["donem"] == "sonra" else 0.30):
                return True
        elif c["kisa"] and not c["kayitli"] and c["r"] < 1 - esik[1]:
            return True
    return False


def uzun_bosluk(seri, a, b):
    cf = v5.ciftler(seri, [], lambda g: a <= g <= b)
    return sum(1 for c in cf if not c["kisa"])


def p_t_tek(x):
    n = len(x)
    if n < 3:
        return 1.0
    m = sum(x) / n; sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    if sd == 0:
        return 0.0 if m > 0 else 1.0
    from scipy import stats
    return float(stats.t.sf(m / (sd / math.sqrt(n)), n - 1))


def p_boot_tek(x, B=B_BOOT, tohum=TOHUM):
    import numpy as np
    x = np.asarray(x, float); n = len(x); m = x.mean(); c = x - m
    rng = np.random.default_rng(tohum); say = 0; kalan = B
    while kalan > 0:
        b = min(kalan, 50_000)
        say += int((c[rng.integers(0, n, size=(b, n))].mean(axis=1) >= m).sum()); kalan -= b
    return (1 + say) / (B + 1)


def donem_ort(olaylar, alan="net"):
    g = defaultdict(list)
    for o in olaylar:
        if o.get(alan) is not None:
            g[o["yururluk_bas"]].append(o[alan])
    return {k: sum(v) / len(v) for k, v in sorted(g.items())}


def istatistik(olaylar, alan="net", B=B_BOOT):
    d = donem_ort(olaylar, alan); x = list(d.values())
    if not x:
        return {"D": 0}
    m = sum(x) / len(x)
    pb = p_boot_tek(x, B) if B else None; pt = p_t_tek(x)
    p = max(pb if pb is not None else 0, pt) if m > 0 else 1.0
    return {"D": len(x), "n": sum(1 for o in olaylar if o.get(alan) is not None), "m": m, "p_boot": pb, "p_t": pt, "p": p,
            "olay_ort": sum(o[alan] for o in olaylar if o.get(alan) is not None) / max(1, sum(1 for o in olaylar if o.get(alan) is not None)),
            "pozitif_donem": sum(1 for v in x if v > 0)}


def yahoo(S, kod, p1, p2):
    r = S.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{kod}",
              params=dict(period1=p1, period2=p2, interval="1d", events="split,div"), timeout=40)
    if r.status_code != 200:
        return None, str(r.status_code)
    res = r.json()["chart"]["result"][0]
    ts = res.get("timestamp") or []; q = res["indicators"]["quote"][0]
    adj = ((res["indicators"].get("adjclose") or [{}])[0].get("adjclose")) or [None] * len(ts)
    gun = [time.strftime("%Y-%m-%d", time.gmtime(t)) for t in ts]
    kap = {g: c for g, c in zip(gun, q.get("close") or []) if c}
    acl = {g: c for g, c in zip(gun, q.get("open") or []) if c}
    adjd = {g: c for g, c in zip(gun, adj) if c}
    sp = [time.strftime("%Y-%m-%d", time.gmtime(v["date"])) for v in ((res.get("events") or {}).get("splits") or {}).values()]
    return {"kap": kap, "acilis": acl, "adj": adjd, "split": sp, "seri": sorted(kap.items())}, None


def main():
    os.makedirs(O, exist_ok=True)
    log = []; bas = datetime.now(timezone.utc).isoformat(timespec="seconds")

    def yaz(b, x):
        s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, default=str)[:6000]
        log.append(f"### {b}\n{s}\n"); print(b, s[:300], flush=True)

    yaz("çalıştırma (UTC)", {"baslangic": bas, "kod_commit": os.environ.get("GITHUB_SHA", "yerel")})
    ol3 = list(csv.DictReader(open(f"{G3}/olaylar.csv", encoding="utf-8")))
    duy = {}
    for o in ol3:
        duy.setdefault((o["duyuru_id"], o["endeks"], o["tur"], o["kod"]), o["duyuru_tarihi"][:10])
    kap = list(csv.DictReader(open(f"{G4}/kapsam_nedeni.csv", encoding="utf-8")))
    evren = [dict(r, duyuru_tarihi=duy.get((r["duyuru_id"], r["endeks"], r["tur"], r["kod"]), "")) for r in kap
             if r["endeks"] == "BIST 100" and r["tur"] in ("alinacak", "cikarilacak")]
    import requests
    S = requests.Session(); S.headers["User-Agent"] = "ekonomi-takip-arastirma/1.0"
    p1 = int(datetime(2014, 1, 1, tzinfo=timezone.utc).timestamp()); p2 = int(time.time())
    xu, h = yahoo(S, "XU100.IS", p1, p2)
    if xu is None:
        yaz("HATA", f"XU100.IS {h}"); open(f"{O}/ozet.txt", "w").write("\n".join(log)); return
    takvim = sorted(xu["kap"])
    # XU100 yeniden adlandırma/bölme kontrolü (|Δ| > %50)
    xs = xu["seri"]; kirik = [xs[j][0] for j in range(1, len(xs)) if abs(xs[j][1] / xs[j - 1][1] - 1) > 0.5]
    yaz("XU100.IS", {"ilk": takvim[0], "son": takvim[-1], "gun": len(takvim), "kirik_gun": kirik})
    fk = sorted({r["fiyat_kodu"] for r in evren if r["fiyat_kodu"] and r["eksik_nedeni"] not in ("birlesme", "seri_yok")})
    veri, hata = {}, Counter()
    for k in fk:
        try:
            v, h = yahoo(S, f"{k}.IS", p1, p2)
        except Exception as e:
            v, h = None, type(e).__name__
        if v is None: hata[h] += 1
        else: veri[k] = v
        time.sleep(0.7)
    yaz("istek", {"kod": len(fk), "hata": dict(hata)})
    satirlar = []; dis = Counter()
    for r in evren:
        o = {"tur": r["tur"], "yururluk_bas": r["yururluk_bas"][:10], "duyuru_tarihi": r["duyuru_tarihi"], "kod": r["kod"],
             "fiyat_kodu": r["fiyat_kodu"], "dislama": "", "net": None}
        if r["eksik_nedeni"] == "birlesme": o["dislama"] = "birlesme"
        elif r["eksik_nedeni"] == "seri_yok": o["dislama"] = "seri_yok"
        elif (o["yururluk_bas"], r["kod"]) in YK_OLAY or (o["yururluk_bas"], r["fiyat_kodu"]) in YK_OLAY: o["dislama"] = "yahoo_kesimi"
        if not o["dislama"]:
            ec = giris_cikis(takvim, o["duyuru_tarihi"], o["yururluk_bas"]) if o["duyuru_tarihi"] else None
            v = veri.get(r["fiyat_kodu"])
            if v is None:
                o["dislama"] = "seri_yok_istek"
            elif ec is None:
                o["dislama"] = "pencere_yok" if takvim[0] <= o["duyuru_tarihi"] else "endeks_yok"
            else:
                E, X = ec; o.update(E=E, X=X)
                if any(E < g <= X for g in kirik): o["dislama"] = "endeks_kirik"
                a = ar(v["kap"], xu["kap"], E, X)
                if a is None and not o["dislama"]: o["dislama"] = "fiyat_eksik"
                if not o["dislama"]:
                    wa, wb = v4.pencere(o, GENIS)
                    if sicrama_var(v["seri"], v["split"], wa, wb): o["dislama"] = "kayitsiz_sicrama"
                    o["ar"] = a; o["bolunmeli"] = int(any(wa <= s <= wb for s in v["split"]))
                    o["dusus10"] = int(sicrama_var(v["seri"], v["split"], wa, wb, ("dusus", 0.10)))
                    o["uzun_bosluk"] = uzun_bosluk(v["seri"], wa, wb)
                    aa = ar(v["adj"], xu["kap"], E, X); o["ar_adj"] = aa
                    ac = v["acilis"].get(E); xo = xu["acilis"].get(E)
                    o["ar_acilis"] = (v["kap"][X] / ac - xu["kap"][X] / xo) if ac and xo else None
                    # betimsel: yürürlükten sonraki 5. işlem günü kapanışına geri dönüş (X → X+5)
                    son = [g for g in takvim if g >= o["yururluk_bas"]][:5]
                    o["ar_sonra5"] = ar(v["kap"], xu["kap"], X, son[-1]) if len(son) == 5 else None
                    if not o["dislama"]:
                        o["net"] = a - MALIYET
        dis[(o["tur"], o["dislama"] or "dahil")] += 1
        satirlar.append(o)
    yaz("dışlama sayıları (tür, neden)", {f"{a}|{b}": c for (a, b), c in sorted(dis.items())})
    A = [o for o in satirlar if o["tur"] == "alinacak"]
    D = [o for o in A if o["net"] is not None]
    birincil = istatistik(D)
    yaz("BİRİNCİL (alınacak, net %0,30, dönem eşit ağırlık)", birincil)
    duy = {}
    for o in D: o["net2"] = o["ar"] - MALIYET2
    duy["s1_maliyet_0.6"] = istatistik(D, "net2", B=200_000)
    duy["s2_bolunmeli_haric"] = istatistik([o for o in D if not o["bolunmeli"]], B=200_000)
    duy["s3_dusus10_haric"] = istatistik([o for o in D if not o["dusus10"]], B=200_000)
    for o in D: o["net_adj"] = o["ar_adj"] - MALIYET if o.get("ar_adj") is not None else None
    duy["s4_adjclose"] = istatistik(D, "net_adj", B=200_000)
    for o in D: o["net_acilis"] = o["ar_acilis"] - MALIYET if o.get("ar_acilis") is not None else None
    duy["s5_giris_acilis"] = istatistik(D, "net_acilis", B=200_000)
    duy["s6_11632_haric"] = istatistik([o for o in D if o["yururluk_bas"] != DONEM_11632], B=200_000)
    duy["s8_alt_donem_1"] = istatistik([o for o in D if o["yururluk_bas"] < ALT_DONEM_SINIR], B=200_000)
    duy["s8_alt_donem_2"] = istatistik([o for o in D if o["yururluk_bas"] >= ALT_DONEM_SINIR], B=200_000)
    yaz("duyarlılıklar (karar değil)", duy)
    bet = {"alinacak_brut_ar": istatistik(D, "ar", B=0),
           "alinacak_sonra5_geri_donus": istatistik([o for o in A if o.get("ar_sonra5") is not None], "ar_sonra5", B=0),
           "cikarilacak_ar (dahil, maliyetsiz)": istatistik([o for o in satirlar if o["tur"] == "cikarilacak" and o["dislama"] == "" and o.get("ar") is not None], "ar", B=0),
           "uzun_bosluklu_olay": sum(1 for o in D if o.get("uzun_bosluk"))}
    yaz("betimsel (karar değil)", bet)
    # eleştiri 2026-12-11 küçük 2b: pencere dışı mutlak bantlar (tani ile aynı aralık), yalnız bu betiğin çektiği kodlarda
    tum = []
    for k, v in veri.items():
        gen = [v4.pencere(o, 90) for o in satirlar if o["fiyat_kodu"] == k and o["duyuru_tarihi"]]
        tum += v5.ciftler(v["seri"], v["split"], lambda g, gen=gen: not any(a <= g <= b for a, b in gen))
    yaz("pencere dışı mutlak bantlar (v5.bantlar_mutlak; yalnız v6 kodları)", v5.bantlar_mutlak(tum))
    v4.O = O
    v4.csvyaz("olay.csv", [{k: v for k, v in o.items()} for o in satirlar])
    v4.csvyaz("donem.csv", [{"yururluk_bas": k, "net_ort": v} for k, v in donem_ort(D).items()])
    json.dump({"birincil": birincil, "duyarlilik": duy, "betimsel": bet, "dislama": {f"{a}|{b}": c for (a, b), c in dis.items()}},
              open(f"{O}/ozet.json", "w"), ensure_ascii=False, indent=1, default=str)
    open(f"{O}/ozet.txt", "w").write("\n".join(log))


if __name__ == "__main__":
    main()

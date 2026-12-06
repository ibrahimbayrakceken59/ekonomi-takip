"""E-HIZ-3 — önceden konulmuş vadeli satış limit emri + spot koruma; OKX tüm USDT vadeli; 72 s sanal deney.
Ön kayıt: docs/on_kayit_hiz3_2026_12.md (kural değişmez). Yalnız herkese açık uç noktaları okur; emir vermez, anahtar kullanmaz.
Durum ve çıktı: data/hiz3/ (olaylar.csv, siralama.csv, durum.json, ozet.json, rapor.txt).
"""
import json, math, os, sys, time, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd

DIZIN = os.environ.get("HIZ3_DIZIN", "data/hiz3")
T0 = int(pd.Timestamp(os.environ.get("HIZ3_T0", "2026-12-06T04:00Z")).timestamp() * 1000)   # T0 yalnız duman testinde değişir
PEN_MS, N_PEN = 4 * 3600_000, int(os.environ.get("HIZ3_NPEN", 18))
DUMAN = os.environ.get("HIZ3_DUMAN") == "1"   # duman testi: yalnız işletim sayıları yazılır, getiri gösterilmez
GERI_MS = 4 * 3600_000          # sıralama/likidite için önceki 4 saat
IZLE_MS = 4 * 3600_000 + 5 * 60_000
TELAFI_MS = 20 * 3600_000        # 1 dk mumların 24 s erişimi içinde kal
TETALAR = (0.0075, 0.010, 0.015)
BIRINCIL = dict(theta=0.010, senaryo="temel", d=60)
GECIKMELER = (5, 60, 120, 300)
SENARYOLAR = {"temel": 1.0, "kotumser": 0.25}
CIKIS_PRIM, AZAMI_TUT_DK = 0.001, 230
UCRET = dict(perp_yapici=0.0002, perp_alici=0.0005, spot=0.0010)
SLOT, KAT, BASLANGIC = 20, 1.2, 1000.0
LIK_KAT, SIG_KAT = 20, 5
LIK_VERI = LIK_KAT * BASLANGIC / (SLOT * 1.2) * 0.8   # işlem geçmişi yalnız bu spot hacmini geçen korunabilir coinler için çekilir (kapsam notu 2)
ORAN = {"temel": 1.0, "kotumser": 0.25, "dokunma": 1.0}
BUTCE_SN = int(os.environ.get("HIZ3_BUTCE_SN", 38 * 60))
RUN_T0 = time.time()
UST_K = 40   # işlem geçmişi her θ için yalnız sıralamadaki ilk 40 korunabilir-likit coinde (kapsam notu 3)


class ButceAsildi(Exception):
    pass
B = "https://www.okx.com"


# ---------------- saf yardımcılar (testli) ----------------
def tick_yukari(x, tick):
    n = math.ceil(x / tick - 1e-9)
    dec = max(0, -int(math.floor(math.log10(tick)))) if tick < 1 else 0
    return round(n * tick, dec + 2)


def lot_asagi(x, lot):
    n = math.floor(x / lot + 1e-9)
    dec = max(0, -int(math.floor(math.log10(lot)))) if lot < 1 else 0
    return round(n * lot, dec + 2)


def gecen_hacim(islemler, L):
    """L'nin ÜZERİNDE (eşit değil) gerçekleşen işlemler: (hacim, ilk_ts, son_ts)."""
    s = [(ts, sz) for ts, px, sz in islemler if px > L]
    if not s: return 0.0, None, None
    return sum(z for _, z in s), min(t for t, _ in s), max(t for t, _ in s)


def adaylar(sw, ix, ws, we, theta, tick):
    """sw/ix: dakika_ts -> (o,h,l,c,hacim). Döner: [(t, L, dokundu, gecti_mum)] yalnız emir konabilen dakikalar."""
    out = []
    for t in range(ws, we, 60_000):
        if t not in sw or (t - 60_000) not in ix or (t - 60_000) not in sw: continue
        L = tick_yukari(ix[t - 60_000][3] * (1 + theta), tick)
        if sw[t - 60_000][3] >= L: continue          # yalnız-yapıcı: karşı tarafı alırdı, emir konmaz
        h = sw[t][1]
        if h >= L: out.append((t, L, True, h > L))
    return out


def epizod_say(dakikalar, ara=5):
    n, son = 0, None
    for t in sorted(dakikalar):
        if son is None or t - son > ara * 60_000: n += 1
        son = t
    return n


def islem_pnl(r, fq, sig):
    """r: olay satırı; fq: dolan kontrat. Döner (pnl $, tutar $)."""
    adet = fq * r["ctVal"]; N = adet * r["L"]
    perp = adet * (r["L"] - r["perp_cikis"])
    if r.get("korumasiz"):
        spot, spot_ucret = 0.0, 0.0
    else:
        hp = r["koruma_sig"] if sig else r["koruma"]
        spot = adet * (r["spot_cikis"] - hp)
        spot_ucret = adet * (hp + r["spot_cikis"]) * UCRET["spot"]
    ucret = N * UCRET["perp_yapici"] + adet * r["perp_cikis"] * UCRET["perp_alici"] + spot_ucret
    return perp + spot - ucret + r["fon"] * N, N


def simule(olay, sira, pencereler, theta, senaryo, d, sinirsiz=False, korumasiz=False, q_sabit=50.0):
    """Kronolojik portföy. Aynı sermaye eşzamanlı işlemlerde tekrar kullanılmaz (slot ayırması kapanışa kadar sürer)."""
    o = olay[(olay.theta == theta) & (olay.senaryo == senaryo) & (olay.d == d) & (olay.korumasiz == korumasiz)]
    s = sira[sira.theta == theta] if len(sira) else sira
    ozs, acik, islem, kapanan = BASLANGIC, [], [], []

    def kapat(an):
        nonlocal ozs
        for p in sorted([p for p in acik if p["cikis"] <= an], key=lambda p: p["cikis"]):
            ozs += p["pnl"]; acik.remove(p); kapanan.append((p["cikis"], ozs))
    son_cikis = {}
    for w in sorted(pencereler):
        kapat(w)
        if sinirsiz:
            q = q_sabit; atanan = None
        else:
            q = ozs / (SLOT * KAT)
            tasan = {p["coin"] for p in acik}
            sw = s[s.pencere == w].sort_values(["sayi", "maxprim"], ascending=False)
            uygun = [c for c, k, m in zip(sw.coin, sw.korunabilir, sw.spot_med) if k and m >= LIK_KAT * q and c not in tasan]
            atanan = tasan | set(uygun[:max(0, SLOT - len(tasan))])
        ow = o[o.pencere == w].sort_values("dolum_ts")
        for r in ow.to_dict("records"):
            if atanan is not None and r["coin"] not in atanan: continue
            kapat(r["dolum_ts"])
            if any(p["coin"] == r["coin"] for p in acik) or son_cikis.get(r["coin"], -1) >= r["t"]: continue
            Q = lot_asagi(q / r["L"] / r["ctVal"], r["lot"])
            fq = lot_asagi(min(Q, r["V"] * ORAN[senaryo]), r["lot"])
            if fq < r["minSz"] or fq <= 0: continue
            rez = q * KAT
            if not sinirsiz and sum(p["rez"] for p in acik) + rez > ozs + 1e-6: continue
            adet = fq * r["ctVal"]
            sig = (not korumasiz) and (r["spot_dk_hacim"] < SIG_KAT * adet * r["koruma"])
            pnl, N = islem_pnl(r, fq, sig)
            acik.append(dict(coin=r["coin"], cikis=r["cikis_ts"], pnl=pnl, rez=rez))
            son_cikis[r["coin"]] = r["cikis_ts"]
            islem.append(dict(pencere=w, coin=r["coin"], dolum_ts=r["dolum_ts"], cikis_ts=r["cikis_ts"], N=N, pnl=pnl,
                              getiri=pnl / N, sig=sig, kismi=fq < Q, neden=r["neden"]))
    kapat(float("inf"))
    tepe, dd = BASLANGIC, 0.0
    for _, e in sorted(kapanan):
        tepe = max(tepe, e); dd = min(dd, e / tepe - 1)
    g = np.array([x["getiri"] for x in islem]) if islem else np.array([])
    p = np.array([x["pnl"] for x in islem]) if islem else np.array([])
    return dict(n=len(islem), ort=float(g.mean()) if len(g) else None, isabet=float((g > 0).mean()) if len(g) else None,
                bas=BASLANGIC, son=ozs, net=ozs - BASLANGIC, en_kotu_pnl=float(p.min()) if len(p) else None,
                en_kotu_getiri=float(g.min()) if len(g) else None, dd=dd, sig=int(sum(x["sig"] for x in islem)),
                kismi=int(sum(x["kismi" ] for x in islem))), islem


# ---------------- veri ----------------
class Sinir:
    def __init__(self, hiz): self.ara, self.son, self.k = 1.0 / hiz, 0.0, threading.Lock()
    def bekle(self):
        with self.k:
            t = max(time.time(), self.son + self.ara); self.son = t
        time.sleep(max(0, t - time.time()))


SINIR = {"candles": Sinir(15), "index-candles": Sinir(8), "history-trades": Sinir(8), "diger": Sinir(5)}
CAGRI = {"n": 0, "hata": 0}


_YEREL = threading.local()


def al(yol, p):
    import requests
    if not hasattr(_YEREL, "s"): _YEREL.s = requests.Session()
    tur = next((k for k in SINIR if f"/{k}" in yol), "diger")
    for k in range(5):
        SINIR[tur].bekle(); CAGRI["n"] += 1
        try:
            r = _YEREL.s.get(B + yol, params=p, timeout=25)
            if r.status_code == 429: time.sleep(2 + 2 * k); continue
            j = r.json()
            if j.get("code") == "0": return j["data"]
            if j.get("code") in ("50011", "50061"): time.sleep(2 + 2 * k); continue
            return None
        except Exception:
            time.sleep(1 + k)
    CAGRI["hata"] += 1
    return None


def mumlar(inst, tur, bas, son):
    """[bas, son) dakika mumları; onaylanmamış mum atılır. tur: swap|spot|index."""
    yol = "/api/v5/market/index-candles" if tur == "index" else "/api/v5/market/candles"
    out, after = {}, son
    for _ in range(12):
        d = al(yol, {"instId": inst, "bar": "1m", "limit": 300, "after": after})
        if not d: break
        for x in d:
            t = int(x[0])
            if t < bas or t >= son or x[-1] != "1": continue
            hac = float(x[7]) if tur == "spot" else (float(x[5]) if tur == "swap" else 0.0)
            out[t] = (float(x[1]), float(x[2]), float(x[3]), float(x[4]), hac)
        mn = min(int(x[0]) for x in d)
        if mn <= bas: break
        after = mn
    return out


def islemler(inst, t0, t1, sayfa=30):
    """[t0, t1) işlemleri (ts, px, sz) ve kapsam başlangıcı: bu zamandan sonrası eksiksiz okundu (t0 ise tamamı)."""
    out, after, kapsam = [], t1, t1
    for _ in range(sayfa):
        d = al("/api/v5/market/history-trades", {"instId": inst, "type": 2, "after": after, "limit": 100})
        if d == []: kapsam = t0; break
        if not d: break
        for x in d:
            t = int(x["ts"])
            if t0 <= t < t1: out.append((t, float(x["px"]), float(x["sz"])))
        mn = min(int(x["ts"]) for x in d)
        if mn < t0: kapsam = t0; break
        if mn >= after: break
        after, kapsam = mn, mn + 1   # mn anındaki işlemlerin bir kısmı sonraki sayfada olabilir
    return out, kapsam


def araliklar(noktalar, uz):
    """[(a, a+uz)] aralıklarını birleştirir."""
    out = []
    for a in sorted(noktalar):
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], a + uz)
        else: out.append([a, a + uz])
    return out


FON = {}


def fonlama(inst, t0, t1):
    if inst not in FON:
        d = al("/api/v5/public/funding-rate-history", {"instId": inst, "limit": 100}) or []
        FON[inst] = [(int(x["fundingTime"]), float(x.get("realizedRate") or x["fundingRate"])) for x in d]
    return sum(r for t, r in FON[inst] if t0 < t <= t1)


# ---------------- pencere işleme ----------------
def koruma_fiyati(sp_islem, kapsam, sp_mum, h):
    if h < kapsam:                       # işlem geçmişi bu ana kadar okunamadı → mum yükseği (ihtiyatlı)
        m = sp_mum.get(h // 60_000 * 60_000)
        return m[1] if m else None
    ic = [px for t, px, _ in sp_islem if h <= t < h + 10_000]
    if ic: return max(ic)
    sonra = [(t, px) for t, px, _ in sp_islem if t >= h + 10_000]
    if sonra: return min(sonra)[1] * 1.001
    m = sp_mum.get(h // 60_000 * 60_000)
    return m[1] if m else None


def cikis_bul(sw, ix, sp, h, dolum_ts, korumasiz):
    m = h // 60_000 * 60_000 + 60_000
    sinir = dolum_ts // 60_000 * 60_000 + AZAMI_TUT_DK * 60_000
    son = max(sw) if sw else m
    neden = "sure"
    while m <= min(sinir, son):
        if m in sw and m in ix and sw[m][3] / ix[m][3] - 1 <= CIKIS_PRIM: neden = "prim"; break
        m += 60_000
    e = min(m, sinir) + 60_000
    while e <= son and (e not in sw or (not korumasiz and e not in sp)): e += 60_000
    if e > son: return None
    return e, sw[e][1], (None if korumasiz else sp[e][2]), neden


def pencere_isle(w, simdi, swaplar, spotlar, log):
    ws, we = w, w + PEN_MS
    bas, son = ws - GERI_MS, min(simdi // 60_000 * 60_000, we + IZLE_MS)
    coinler = list(swaplar.items())

    def getir(it):
        inst, m = it
        return inst, mumlar(inst, "swap", bas, son), mumlar(m["uly"], "index", bas, son), \
            (mumlar(m["uly"], "spot", bas, ws) if m["uly"] in spotlar else {})
    t_bas = time.time()
    with ThreadPoolExecutor(16) as ex:
        veri = {i: (a, b, c) for i, a, b, c in ex.map(getir, coinler)}
    log(f"  mumlar: {time.time() - t_bas:.0f} sn, çağrı {CAGRI['n']}")
    sira, olay, ozet = [], [], {"coin": len(coinler), "verili": 0}
    dokunma = {th: {"korunabilir": [], "spotsuz": []} for th in TETALAR}
    aday_dk, medyan, spotsuz_ad, gecen = {}, {}, {}, {}
    for inst, m in coinler:
        sw, ix, spg = veri[inst]
        if len(sw) < 200 or len(ix) < 200: continue
        ozet["verili"] += 1
        kor = m["uly"] in spotlar
        med = float(np.median([v[4] for v in spg.values()])) if spg else 0.0
        medyan[inst] = med
        for th in TETALAR:
            say, mx = 0, 0.0
            for t in range(bas + 60_000, ws, 60_000):
                if t in sw and (t - 60_000) in ix:
                    p = sw[t][1] / ix[t - 60_000][3] - 1; mx = max(mx, p); say += p > th / 2
            sira.append(dict(pencere=ws, theta=th, coin=inst, sayi=say, maxprim=mx, korunabilir=kor, spot_med=med))
            ad = adaylar(sw, ix, ws, we, th, m["tick"])
            dokunma[th]["korunabilir" if kor else "spotsuz"] += [(inst, t) for t, *_ in ad]
            if not kor:
                spotsuz_ad.setdefault(inst, []).extend((th, t, L) for t, L, *_ in ad)
            elif med >= LIK_VERI:
                gecen[(inst, th)] = [(t, L) for t, L, _, gecti in ad if gecti]
            else:
                ozet["likitsiz_dk"] = ozet.get("likitsiz_dk", 0) + sum(1 for a in ad if a[3])
    for th in TETALAR:   # ilk UST_K: sıralama ölçütü pencereden öncedir
        sr = sorted([r for r in sira if r["theta"] == th and r["korunabilir"] and r["spot_med"] >= LIK_VERI],
                    key=lambda r: (r["sayi"], r["maxprim"]), reverse=True)
        ust = {r["coin"] for r in sr[:UST_K]}
        for (inst, th2), liste in gecen.items():
            if th2 != th: continue
            if inst in ust:
                for t, L in liste: aday_dk.setdefault((inst, t), []).append((th, L))
            else:
                ozet["ust_k_disi_dk"] = ozet.get("ust_k_disi_dk", 0) + len(liste)
    log(f"  pencere {pd.Timestamp(ws, unit='ms')}: coin {ozet['verili']}/{ozet['coin']}, geçme dakikası {len(aday_dk)}")
    ozet["aday_dk"] = len(aday_dk)
    coin_dk = {}
    for (inst, t), liste in aday_dk.items(): coin_dk.setdefault(inst, {})[t] = liste

    # spotsuz coinler: işlem geçmişi çekilmez; dokunmada tam dolum (iyimser) + korumasız açığa satış, ayrı tablo
    son_cikis = {}
    for inst, liste in spotsuz_ad.items():
        m = swaplar[inst]; sw, ix, _ = veri[inst]
        for th, t, L in sorted(liste, key=lambda x: (x[0], x[1])):
            if son_cikis.get((inst, th), -1) >= t: continue
            c = cikis_bul(sw, ix, {}, t, t, True)
            if c is None: continue
            e, perp_c, _, neden = c; son_cikis[(inst, th)] = e
            olay.append(dict(pencere=ws, theta=th, coin=inst, t=t, L=L, ctVal=m["ctVal"], lot=m["lot"], minSz=m["minSz"], V=1e18,
                             senaryo="dokunma", dolum_ts=t, d=0, korumasiz=True, cikis_ts=e, perp_cikis=perp_c, spot_cikis=None,
                             fon=fonlama(inst, t, e) if th == BIRINCIL["theta"] else 0.0, neden=neden, koruma=None, koruma_sig=None,
                             spot_dk_hacim=None, spot_isl_tam=None))
    ozet["likitsiz_coin"] = sum(1 for i, mm in coinler if mm["uly"] in spotlar and medyan.get(i, 0) < LIK_VERI)

    def coin_isle(inst):
        if time.time() - RUN_T0 > BUTCE_SN: raise ButceAsildi()
        m = swaplar[inst]; sw, ix, _ = veri[inst]; kor = m["uly"] in spotlar; dk = coin_dk[inst]
        sw_isl, sp_isl, eksik, satirlar = [], [], 0, []
        for a, b in araliklar(dk, 60_000):
            x, k = islemler(inst, a, b, sayfa=min(100, 15 * (b - a) // 60_000)); sw_isl.append((a, b, x, k))
        sp = mumlar(m["uly"], "spot", ws, son) if kor else {}
        if kor:   # önce tüm aralık tek sayfada denenir; sığmazsa (sıvı coin) yalnız gecikme pencereleri hedefli çekilir
            for a, b in araliklar(dk, 60_000 + 320_000):
                x, k = islemler(m["uly"], a, b, sayfa=1); sp_isl.append((a, b, x, k))
        hedef = {}

        def spot_pencere(h):
            r = next((r for r in sp_isl if r[0] <= h < r[1]), None)
            if r and h >= r[3]: return r[2], r[3]
            if h not in hedef: hedef[h] = islemler(m["uly"], h, h + 10_000, sayfa=3)
            return hedef[h]
        for t in sorted(dk):
            a, b, x, k = next(r for r in sw_isl if r[0] <= t < r[1])
            isl = [z for z in x if t <= z[0] < t + 60_000]
            if k > t: eksik += 1; isl = [z for z in isl if z[0] >= k]
            for th, L in dk[t]:
                V, ilk, sonn = gecen_hacim(isl, L)
                if V <= 0: continue
                bir = th == BIRINCIL["theta"]
                for sen, f in ((("temel", ilk), ("kotumser", sonn)) if bir else (("temel", ilk),)):
                    for d in (GECIKMELER if bir else (60,)):
                        h = f + d * 1000
                        c = cikis_bul(sw, ix, sp, h, f, not kor)
                        if c is None: continue
                        e, perp_c, spot_c, neden = c
                        satir = dict(pencere=ws, theta=th, coin=inst, t=t, L=L, ctVal=m["ctVal"], lot=m["lot"], minSz=m["minSz"],
                                     V=V, senaryo=sen, dolum_ts=f, d=d, korumasiz=not kor, cikis_ts=e, perp_cikis=perp_c,
                                     spot_cikis=spot_c, fon=fonlama(inst, f, e), neden=neden,
                                     koruma=None, koruma_sig=None, spot_dk_hacim=None, spot_isl_tam=None)
                        if kor:
                            spi, spk = spot_pencere(h)
                            hp = koruma_fiyati(spi, spk, sp, h)
                            if hp is None: continue
                            hm = h // 60_000 * 60_000
                            sigp = max([hp] + [sp[k][1] for k in (hm, hm + 60_000, hm + 120_000) if k in sp])
                            satir.update(koruma=hp, koruma_sig=sigp, spot_dk_hacim=sp.get(hm, (0, 0, 0, 0, 0.0))[4],
                                         spot_isl_tam=bool(h >= spk))
                        satirlar.append(satir)
        return satirlar, eksik
    eksik_isl = 0
    with ThreadPoolExecutor(12) as ex:
        for st, ek in ex.map(coin_isle, list(coin_dk)):
            olay += st; eksik_isl += ek
    log(f"  olay satırı {len(olay)}, coin {len(coin_dk)}, çağrı {CAGRI['n']} (hata {CAGRI['hata']}), toplam {time.time() - t_bas:.0f} sn")
    ozet["islem_gecmisi_eksik_dk"] = eksik_isl
    for th in TETALAR:
        for g in ("korunabilir", "spotsuz"):
            per = {}
            for inst, t in dokunma[th][g]: per.setdefault(inst, []).append(t)
            ozet[f"teorik_{th}_{g}_dk"] = len(dokunma[th][g])
            ozet[f"teorik_{th}_{g}_epizod"] = sum(epizod_say(v) for v in per.values())
    return sira, olay, ozet


def evren():
    sw = al("/api/v5/public/instruments", {"instType": "SWAP"}) or []
    sp = al("/api/v5/public/instruments", {"instType": "SPOT"}) or []
    swaplar = {x["instId"]: dict(uly=x["uly"], ctVal=float(x["ctVal"]), lot=float(x["lotSz"]), minSz=float(x["minSz"]),
                                 tick=float(x["tickSz"]))
               for x in sw if x.get("settleCcy") == "USDT" and x.get("state") == "live" and x.get("ctType") == "linear"}
    spotlar = {x["instId"] for x in sp if x.get("quoteCcy") == "USDT" and x.get("state") == "live"}
    return swaplar, spotlar


# ---------------- rapor ----------------
def yuzde(x): return "—" if x is None else f"{x*100:+.2f}%"


def degerlendir(dz, log=print):
    yol = lambda a: os.path.join(dz, a)
    durum = json.load(open(yol("durum.json"))) if os.path.exists(yol("durum.json")) else {"pencereler": {}}
    olay = pd.read_csv(yol("olaylar.csv")) if os.path.exists(yol("olaylar.csv")) else pd.DataFrame(columns=["theta", "senaryo", "d", "korumasiz", "pencere"])
    sira = pd.read_csv(yol("siralama.csv")) if os.path.exists(yol("siralama.csv")) else pd.DataFrame(columns=["theta", "pencere"])
    if len(olay): olay["korumasiz"] = olay["korumasiz"].astype(bool)
    if len(sira): sira["korunabilir"] = sira["korunabilir"].astype(bool)
    islenen = sorted(int(k) for k, v in durum["pencereler"].items() if v.get("durum") == "islendi")
    eksik = sorted(int(k) for k, v in durum["pencereler"].items() if v.get("durum") == "eksik")
    kollar = {}
    for th in TETALAR:
        for sen in SENARYOLAR:
            for d in GECIKMELER:
                kollar[f"{th}|{sen}|{d}"], _ = simule(olay, sira, islenen, th, sen, d)
    b, bis = simule(olay, sira, islenen, BIRINCIL["theta"], BIRINCIL["senaryo"], BIRINCIL["d"])
    sinirsiz, _ = simule(olay, sira, islenen, BIRINCIL["theta"], "temel", 60, sinirsiz=True)
    spotsuz, _ = simule(olay, sira, islenen, BIRINCIL["theta"], "dokunma", 0, sinirsiz=True, korumasiz=True)
    kot = kollar[f"{BIRINCIL['theta']}|kotumser|{BIRINCIL['d']}"]
    gec = (b["n"] >= 20 and (b["ort"] or -1) >= 0.003 and (b["isabet"] or 0) >= 0.60 and (kot["ort"] or -1) > 0)
    teo = {k: sum(v.get(k, 0) for v in durum["pencereler"].values() if v.get("durum") == "islendi")
           for k in [f"teorik_{th}_{g}_epizod" for th in TETALAR for g in ("korunabilir", "spotsuz")]}
    tamam = len(islenen) + len(eksik) >= N_PEN
    gecersiz = len(eksik) > N_PEN // 4          # işletim notu 4: >%25 eksik → hüküm verilmez
    sat = [f"E-HIZ-3 {'SONUÇ (72 s)' if tamam else 'ara durum'} — işlenen pencere {len(islenen)}/{N_PEN}, eksik {len(eksik)}",
           f"Birincil (θ %1, temel dolum, 60 sn koruma, 20 slot, 1.000 $):",
           f"  uygulanabilir işlem {b['n']} | sermaye {b['bas']:.0f} $ → {b['son']:.2f} $ | net {b['net']:+.2f} $ ({b['net']/BASLANGIC*100:+.2f}%)",
           f"  işlem başına net ort {yuzde(b['ort'])} | isabet {('—' if b['isabet'] is None else f'%{b['isabet']*100:.0f}')} | "
           f"en kötü işlem {('—' if b['en_kotu_pnl'] is None else f'{b['en_kotu_pnl']:+.2f} $')} ({yuzde(b['en_kotu_getiri'])}) | en derin düşüş {b['dd']*100:.2f}%",
           f"  spot sığ {b['sig']}, kısmi dolum {b['kismi']}",
           f"Karşılaştırma (θ %1): teorik dokunma epizodu {teo.get('teorik_0.01_korunabilir_epizod', 0)} (korunabilir) + "
           f"{teo.get('teorik_0.01_spotsuz_epizod', 0)} (spotsuz) | ilk 40 sıradaki likit coinde kapasite sınırsız temel dolum {sinirsiz['n']} (ort {yuzde(sinirsiz['ort'])}) | "
           f"uygulanabilir {b['n']}",
           f"Kötümser kol (θ %1, 60 sn): n {kot['n']}, ort {yuzde(kot['ort'])}, net {kot['net']:+.2f} $",
           "Gecikme × senaryo (θ %1): " + "; ".join(
               f"{sen[:3]} {d}sn n{kollar[f'0.01|{sen}|{d}']['n']} {yuzde(kollar[f'0.01|{sen}|{d}']['ort'])}"
               for sen in SENARYOLAR for d in GECIKMELER),
           "θ duyarlılığı (temel, 60 sn): " + "; ".join(
               f"θ{th*100:g}% n{kollar[f'{th}|temel|60']['n']} {yuzde(kollar[f'{th}|temel|60']['ort'])} net {kollar[f'{th}|temel|60']['net']:+.1f}$"
               for th in TETALAR),
           f"Spotsuz coinler (dokunmada tam dolum varsayımı — iyimser; korumasız açığa satış; portföy dışı): n {spotsuz['n']}, ort {yuzde(spotsuz['ort'])}, en kötü {yuzde(spotsuz['en_kotu_getiri'])}",
           f"Ön eleme (≥20 işlem, ≥%0,3 ort, ≥%60 isabet, kötümser ort > 0): "
           + ("İŞLETİM NEDENİYLE GEÇERSİZ (>%25 eksik pencere; hüküm verilmez)" if gecersiz else
              'GEÇTİ — daha uzun sanal deney önerilir (kârlılık kanıtı değil)' if gec else 'GEÇMEDİ')
           + ("" if tamam else " [henüz 72 s dolmadı]")]
    if eksik: sat.append("Eksik pencereler (UTC): " + ", ".join(str(pd.Timestamp(e, unit='ms'))[5:16] for e in eksik))
    metin = "\n".join(sat)
    json.dump(dict(birincil=b, kotumser=kot, sinirsiz=sinirsiz, spotsuz=spotsuz, kollar=kollar, teorik=teo, gecti=gec, gecersiz=gecersiz,
                   tamam=tamam, islenen=len(islenen), eksik=len(eksik)), open(yol("ozet.json"), "w"), indent=1, default=float)
    open(yol("rapor.txt"), "w").write(metin + "\n")
    pd.DataFrame(bis).to_csv(yol("birincil_islemler.csv"), index=False)
    return metin, tamam, durum


def main():
    os.makedirs(DIZIN, exist_ok=True)
    yol = lambda a: os.path.join(DIZIN, a)
    durum = json.load(open(yol("durum.json"))) if os.path.exists(yol("durum.json")) else {"pencereler": {}}
    simdi = int(time.time() * 1000) if not os.environ.get("HIZ3_SIMDI") else int(pd.Timestamp(os.environ["HIZ3_SIMDI"]).timestamp() * 1000)
    vade = [T0 + k * PEN_MS for k in range(N_PEN) if T0 + k * PEN_MS + PEN_MS + IZLE_MS <= simdi
            and str(T0 + k * PEN_MS) not in durum["pencereler"]]
    print(f"E-HIZ-3: şimdi {pd.Timestamp(simdi, unit='ms')}, işlenecek pencere {len(vade)}")
    if vade:
        swaplar, spotlar = evren()
        print(f"  evren: {len(swaplar)} USDT vadeli, spot karşılığı olan {sum(m['uly'] in spotlar for m in swaplar.values())}")
        if len(swaplar) < 100: print("  evren alınamadı; çıkılıyor"); sys.exit(1)
        for w in vade:
            if w < simdi - TELAFI_MS:
                durum["pencereler"][str(w)] = {"durum": "eksik", "neden": "1 dk mum erişim süresi geçti"}; continue
            t1 = time.time()
            try:
                sira, olay, ozet = pencere_isle(w, simdi, swaplar, spotlar, print)
            except ButceAsildi:
                durum["pencereler"][str(w)] = {"durum": "eksik", "neden": f"süre bütçesi ({BUTCE_SN // 60} dk) aşıldı"}
                json.dump(durum, open(yol("durum.json"), "w"), indent=1); print("  süre bütçesi aşıldı; pencere eksik"); break
            for ad, df in (("siralama.csv", pd.DataFrame(sira)), ("olaylar.csv", pd.DataFrame(olay))):
                if len(df): df.to_csv(yol(ad), mode="a", header=not os.path.exists(yol(ad)), index=False)
            ozet.update(durum="islendi", sure_sn=round(time.time() - t1), cagri=CAGRI["n"], cagri_hata=CAGRI["hata"])
            durum["pencereler"][str(w)] = ozet
            json.dump(durum, open(yol("durum.json"), "w"), indent=1)
            print(f"  bitti: {ozet}")
    if DUMAN:
        o = pd.read_csv(yol("olaylar.csv")) if os.path.exists(yol("olaylar.csv")) else pd.DataFrame()
        print(f"DUMAN: olay satırı {len(o)}, sütunlar {list(o.columns)[:6]}..., boş koruma {int(o['koruma'].isna().sum()) if len(o) else 0}")
        degerlendir(DIZIN); print("DUMAN: değerlendirme hatasız çalıştı (sonuç gösterilmez)"); return
    metin, tamam, durum = degerlendir(DIZIN)
    print(metin)
    if tamam and not durum.get("rapor_gonderildi"):
        try:
            sys.path.insert(0, "src"); from firsat.telegram import gonder
            gonder("🧪 " + metin + "\n(Sanal deney; gerçek emir yok.)")
        except Exception as e: print("telegram hatası", e)
        durum["rapor_gonderildi"] = True
        json.dump(durum, open(yol("durum.json"), "w"), indent=1)


if __name__ == "__main__":
    main()

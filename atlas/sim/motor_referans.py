"""ATLAS simülasyonu — Python referans motoru = K-REJİM-1b `portfoy()` (scripts/kazanc/k_rejim_1b.py) mantığının parametreli birebir kopyası.
Amaç: tarayıcıdaki TypeScript motorunun (atlas/web/src/sim/motor.ts) aynı girdiyle aynı sonucu verdiğini test etmek.
Parametreler: risk (işlem başı), toplam risk, yön riski, nominal tavanı, maliyet çarpanı, fonlama dahil mi, eşik τ, strateji/coin süzgeci, tarih aralığı, başlangıç sermayesi.
Varsayılan parametreler 1b'nin kendisidir; 1b raporundaki sayıları (seçilen 1.000→1.754 $, filtresiz 623 $, ×1,5 1.143 $) yeniden üretmelidir."""
import heapq, numpy as np, pandas as pd

YON_MAL = 0.0008
VARSAYILAN = dict(bas=1000.0, risk=0.01, top=0.05, yon=0.03, nom=3.0, mal_kat=1.0, fon=True, tau=0.0, secim=True,
                  stratlar=None, semboller=None, t0=None, t1=None)


def aday(S, p):
    x = S
    if p.get("secim", True): x = x[x.tahmin > p.get("tau", 0.0)]
    if p.get("stratlar"): x = x[x.strat.isin(p["stratlar"])]
    if p.get("semboller"): x = x[x.sembol.isin(p["semboller"])]
    if p.get("t0") is not None: x = x[x.t_giris >= p["t0"]]
    if p.get("t1") is not None: x = x[x.t_giris < p["t1"]]
    return x


def portfoy(S, CL, p, saat0, saat1):
    p = {**VARSAYILAN, **p}
    x = aday(S, p).sort_values(["t_giris", "strat"], kind="mergesort")
    net = (x.brut + (x.fon if p["fon"] else 0.0) - x.mal * p["mal_kat"]).to_numpy()
    eq = p["bas"]; acik = []; an = ar = 0.0; yr = {1: 0.0, -1: 0.0}; sem = set(); seq = 0
    neden = {"alindi": 0, "sembol": 0, "toplam": 0, "yon": 0, "nominal": 0}
    al = []
    for j, (tg, tc, sp, s, d) in enumerate(zip(x.t_giris.to_numpy(), x.t_cikis.to_numpy(), x.stop_pct.to_numpy(), x.sembol.to_numpy(), x.yon.to_numpy())):
        while acik and acik[0][0] <= tg:
            c_, _, nom, rk, nt, ss, dd = heapq.heappop(acik); eq += nom * nt; an -= nom; ar -= rk; yr[dd] -= rk; sem.discard(ss)
        if s in sem: neden["sembol"] += 1; continue
        rk = p["risk"] * eq
        if ar + rk > p["top"] * eq + 1e-9: neden["toplam"] += 1; continue
        if yr[d] + rk > p["yon"] * eq + 1e-9: neden["yon"] += 1; continue
        nom = rk / sp
        if nom > p["nom"] * eq - an:
            nom = p["nom"] * eq - an; rk = nom * sp
            if nom <= 0.1 * rk / sp: neden["nominal"] += 1; continue
        seq += 1
        heapq.heappush(acik, (tc, seq, nom, rk, net[j], s, d)); an += nom; ar += rk; yr[d] += rk; sem.add(s)
        neden["alindi"] += 1; al.append((j, tg, tc, s, d, nom, eq, net[j]))
    while acik:
        c_, _, nom, rk, nt, ss, dd = heapq.heappop(acik); eq += nom * nt
    A = pd.DataFrame(al, columns=["j", "tg", "tc", "sembol", "yon", "nom", "eq0", "net"])
    SAAT = np.arange(saat0, saat1, 3600)
    gercek = np.zeros(len(SAAT)); acikd = np.zeros(len(SAAT))
    E = x.E.to_numpy()
    for r in A.itertuples():
        ti, cc = CL[r.sembol]
        gercek[np.searchsorted(SAAT, r.tc):] += r.nom * r.net
        a, b = np.searchsorted(ti, r.tg), np.searchsorted(ti, r.tc)
        if b > a:
            u = r.nom * (r.yon * (cc[a:b] / E[int(r.j)] - 1) - YON_MAL * p["mal_kat"])
            k = np.searchsorted(SAAT, ti[a:b] + 3600); m = k < len(SAAT)
            np.add.at(acikd, k[m], u[m])
    e = p["bas"] + gercek + acikd
    dd = float((e / np.maximum.accumulate(e) - 1).min())
    return dict(son=float(eq), n=int(len(A)), neden=neden, dd=dd, maliyet=float((A.nom * x.mal.to_numpy()[A.j.to_numpy()] * p["mal_kat"]).sum()) if len(A) else 0.0), A, e

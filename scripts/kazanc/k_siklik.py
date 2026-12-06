"""K-SIKLIK-1 (ön kayıt: docs/on_kayit_siklik_2026_12.md). İşlem sıklığı – net kazanç sınırı.
Girdi (veri önceden yerelde): SIKLIK_T3 (/tmp/trend3/islemler.parquet), SIKLIK_1B (/tmp/rejim1b/sinyaller.parquet),
SIKLIK_PERP (/tmp/tk/kripto/perp_1h.parquet,/tmp/ek/perp_1h.parquet). Çıktı: docs/siklik_rapor_2026_12.txt + /tmp/siklik/*.csv"""
import os, heapq, json, numpy as np, pandas as pd

T3 = os.environ.get("SIKLIK_T3", "/tmp/trend3/islemler.parquet")
B1 = os.environ.get("SIKLIK_1B", "/tmp/rejim1b/sinyaller.parquet")
PERP = os.environ.get("SIKLIK_PERP", "/tmp/tk/kripto/perp_1h.parquet,/tmp/ek/perp_1h.parquet").split(",")
OUT = "/tmp/siklik"; os.makedirs(OUT, exist_ok=True)
RAPOR = os.environ.get("SIKLIK_RAPOR", "docs/siklik_rapor_2026_12.txt")
ts = lambda s: int(pd.Timestamp(s).value // 10**9)
IS_BAS, IS_BAS_F1, OOS_BAS, OOSB_BAS, OOS_SON = ts("2022-01-01"), ts("2023-07-01"), ts("2025-01-01"), ts("2026-07-01"), ts("2026-12-01")
HEDEF = (30, 60, 100, 200, 500, 1000)
YON_MAL, STOP_EK = 0.0008, 0.0005
TREND4 = [f"{g}-4s-A-TR" for g in ("D20", "D55", "EMAX", "PB")]
ALTI = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]
SINIR0 = dict(risk=0.01, top=0.05, yon=0.03, nom=3.0)

# ---------------- veri ----------------
P = pd.concat([pd.read_parquet(p, columns=["acilis_zamani", "acilis", "kapanis", "hacim", "sembol"]) for p in PERP])
t = P.acilis_zamani.astype("int64").to_numpy(); P["t"] = np.where(t > 1e14, t // 10**6, t // 1000) // 3600 * 3600
P = P.drop_duplicates(["sembol", "t"]).sort_values(["sembol", "t"])
CL, OP, HV = {}, {}, {}
for s, g in P.groupby("sembol"):
    CL[s] = (g.t.to_numpy(), g.kapanis.astype(float).to_numpy())
    OP[s] = pd.Series(g.acilis.astype(float).to_numpy(), index=g.t.to_numpy())
    HV[s] = pd.Series((g.hacim.astype(float) * g.kapanis.astype(float)).to_numpy(), index=g.t.to_numpy())
bt, bc = CL["BTCUSDT"]; B = pd.Series(bc, index=bt)
r30 = B / B.shift(720) - 1
v30 = np.log(B).diff().rolling(720).std(); vmed = v30.rolling(24 * 365, min_periods=24 * 180).median()


def rejim(tg):
    k = (np.asarray(tg) // 3600 * 3600)
    r = r30.reindex(k).to_numpy(); v = v30.reindex(k).to_numpy(); m = vmed.reindex(k).to_numpy()
    tr = np.where(np.isnan(r), "?", np.where(r <= -0.10, "ayı", np.where(r >= 0.10, "boğa", "yatay")))
    oy = np.where(np.isnan(m), "?", np.where(v > m, "yüksek", "düşük"))
    return tr, oy


# trend3 → ortak biçim
T = pd.read_parquet(T3)
T["mal"] = 2 * YON_MAL + np.where(T.neden.isin([0, 1]), STOP_EK, 0.0)
T["bf"] = T.net + T.mal                       # brüt + fonlama
T["tf"] = np.where(T.strat.str.contains("-1s-"), 1, 4)
T = T[(T.t_giris >= IS_BAS) & (T.t_giris < OOS_SON)].copy()
T["E"] = np.nan
for s, g in T.groupby("sembol"):
    T.loc[g.index, "E"] = OP[s].reindex(g.t_giris.to_numpy() // 3600 * 3600).to_numpy()
T = T[T.E.notna() & (T.stop_pct > 0)]
# 1b → ortak biçim
S = pd.read_parquet(B1)
S = S[S.strat.isin(TREND4) & S.tahmin.notna()].copy()
S["bf"] = S.brut + S.fon
S = S[(S.t_giris >= IS_BAS_F1) & (S.t_giris < OOS_SON) & (S.stop_pct > 0)]
KOL = ["strat", "sembol", "t_giris", "t_cikis", "yon", "stop_pct", "E", "bf", "mal"]


# ---------------- portföy ----------------
def portfoy(x, t0, t1, bas=1000.0, k=1.0, sinir=SINIR0, mtm=True):
    """x: öncelik sırasına göre dizilmiş adaylar (t_giris, sonra 'oncelik'). Dönem [t0, t1)."""
    x = x[(x.t_giris >= t0) & (x.t_giris < t1)]
    if "oncelik" in x: x = x.sort_values(["t_giris", "oncelik"], kind="stable")
    else: x = x.sort_values(["t_giris", "strat"], kind="stable")
    net = (x.bf - x.mal * k).to_numpy()
    eq = bas; acik = []; an = ar = 0.0; yr = {1: 0.0, -1: 0.0}; sem = set(); red = {"sembol": 0, "toplam": 0, "yon": 0, "nominal": 0}
    al = []
    for j, (tg, tc, sp, s, d) in enumerate(zip(x.t_giris.to_numpy(), x.t_cikis.to_numpy(), x.stop_pct.to_numpy(), x.sembol.to_numpy(), x.yon.to_numpy())):
        while acik and acik[0][0] <= tg:
            c_, nom, rk, nt, ss, dd = heapq.heappop(acik); eq += nom * nt; an -= nom; ar -= rk; yr[dd] -= rk; sem.discard(ss)
        if s in sem: red["sembol"] += 1; continue
        rk = sinir["risk"] * eq
        if ar + rk > sinir["top"] * eq + 1e-9: red["toplam"] += 1; continue
        if yr[d] + rk > sinir["yon"] * eq + 1e-9: red["yon"] += 1; continue
        nom = rk / sp
        if nom > sinir["nom"] * eq - an:
            nom = sinir["nom"] * eq - an; rk = nom * sp
            if nom <= 0.1 * sinir["risk"] * eq / sp: red["nominal"] += 1; continue
        heapq.heappush(acik, (tc, nom, rk, net[j], s, d)); an += nom; ar += rk; yr[d] += rk; sem.add(s)
        al.append((j, tg, tc, s, d, nom, eq))
    while acik:
        c_, nom, rk, nt, ss, dd = heapq.heappop(acik); eq += nom * nt
    A = pd.DataFrame(al, columns=["j", "tg", "tc", "sembol", "yon", "nom", "eq0"])
    xs = x.iloc[A.j.to_numpy()] if len(A) else x.iloc[[]]
    A["bf"] = xs.bf.to_numpy(); A["mal"] = xs.mal.to_numpy() * k; A["net"] = A.bf - A.mal; A["sp"] = xs.stop_pct.to_numpy()
    A["E"] = xs.E.to_numpy(); A["strat"] = xs.strat.to_numpy()
    A["pnl"] = A.nom * A.net; A["maliyet"] = A.nom * A.mal; A["R"] = A.net / A.sp
    r = dict(son=eq, aday=len(x), red=red, A=A)
    if mtm and len(A):
        saat = np.arange(t0 // 3600 * 3600, t1 + 86400 * 20, 3600)
        ger = np.zeros(len(saat)); acd = np.zeros(len(saat))
        for q in A.itertuples():
            ti, cc = CL[q.sembol]
            ger[np.searchsorted(saat, q.tc):] += q.pnl
            a, b = np.searchsorted(ti, q.tg), np.searchsorted(ti, q.tc)
            if b > a:
                u = q.nom * (q.yon * (cc[a:b] / q.E - 1) - YON_MAL * k)
                kk = np.searchsorted(saat, ti[a:b] + 3600); m = kk < len(saat)
                np.add.at(acd, kk[m], u[m])
        e = pd.Series(bas + ger + acd, index=saat)
        e = e[e.index < t1 + 86400 * 20]
        r["mtm"] = e; r["dd"] = float((e / e.cummax() - 1).min())
    else:
        r["dd"] = 0.0
    return r


def ay_say(t0, t1): return (t1 - t0) / 86400 / 30.44


def ozet(r, t0, t1, bas=1000.0):
    A = r["A"]; ay = ay_say(t0, t1); n = len(A)
    net_p = r["son"] / bas - 1
    aylik = (1 + net_p) ** (1 / ay) - 1 if net_p > -1 else -1
    return dict(n_ay=n / ay, aday_ay=r["aday"] / ay, red_pay=1 - n / max(r["aday"], 1),
                R_ort=float(A.R.mean()) if n else np.nan, net_ort=float(A.net.mean()) if n else np.nan,
                brut_ort=float(A.bf.mean()) if n else np.nan, mal_ort=float(A.mal.mean()) if n else np.nan,
                net=r["son"] - bas, net_p=net_p, aylik_p=aylik, maliyet=float(A.maliyet.sum()) if n else 0.0,
                dd=r["dd"], oran=(aylik / -r["dd"]) if r["dd"] < 0 else np.nan,
                **{f"red_{k_}": v for k_, v in r["red"].items()})


def tam_degerlendir(x, sinir=SINIR0, ad=""):
    """OOS: maliyet ×1/×1,5/×2, alt dönemler, rejim katkısı, 10k likidite; IS oranı."""
    o = {}
    r1 = portfoy(x, OOS_BAS, OOS_SON, sinir=sinir); o.update({f"oos_{k_}": v for k_, v in ozet(r1, OOS_BAS, OOS_SON).items()})
    for kat in (1.5, 2.0):
        rk = portfoy(x, OOS_BAS, OOS_SON, k=kat, sinir=sinir, mtm=False); o[f"oos_net_x{kat}"] = rk["son"] - 1000
    for a_, (u0, u1) in {"a": (OOS_BAS, OOSB_BAS), "b": (OOSB_BAS, OOS_SON)}.items():
        ra = portfoy(x, u0, u1, sinir=sinir); oz = ozet(ra, u0, u1); o[f"oos{a_}_net"] = oz["net"]; o[f"oos{a_}_dd"] = oz["dd"]
    A = r1["A"]
    if len(A):
        tr, oy = rejim(A.tg.to_numpy()); A = A.assign(tr=tr, oy=oy, f=A.pnl / A.eq0)
        for c in ("ayı", "yatay", "boğa"): o[f"rej_{c}"] = float(A.f[A.tr == c].sum()); o[f"rej_{c}_n"] = int((A.tr == c).sum())
        for c in ("yüksek", "düşük"): o[f"oyn_{c}"] = float(A.f[A.oy == c].sum()); o[f"oyn_{c}_n"] = int((A.oy == c).sum())
        hv = np.array([HV[s].reindex([tg // 3600 * 3600 - 3600]).iloc[0] for s, tg in zip(A.sembol, A.tg)])
        o["lik_10k_max"] = float(np.nanmax(10 * A.nom.to_numpy() / hv)); o["lik_10k_med"] = float(np.nanmedian(10 * A.nom.to_numpy() / hv))
    o["oos_net_10k"] = o["oos_net"] * 10; o["oos_maliyet_10k"] = o["oos_maliyet"] * 10
    t0 = IS_BAS_F1 if (x.t_giris.min() >= IS_BAS_F1 - 86400 * 40) else IS_BAS
    ri = portfoy(x, t0, OOS_BAS, sinir=sinir); oi = ozet(ri, t0, OOS_BAS)
    o.update(is_n_ay=oi["n_ay"], is_aylik_p=oi["aylik_p"], is_dd=oi["dd"], is_oran=oi["oran"], is_R=oi["R_ort"])
    o["ad"] = ad
    return o, r1


def is_say(x, t0, sinir=SINIR0):
    r = portfoy(x, t0, OOS_BAS, sinir=sinir, mtm=False); return len(r["A"]) / ay_say(t0, OOS_BAS)


def merdiven(adaylar_fn, izgara, t0, sinir=SINIR0, aile=""):
    """izgara: parametre listesi; adaylar_fn(p) → aday DataFrame. IS sayısına göre hedefe en yakın p seçilir."""
    say = [(p, is_say(adaylar_fn(p), t0, sinir)) for p in izgara]
    print(aile, "IS sayıları:", [(p if not isinstance(p, float) else round(p, 3), round(c)) for p, c in say], flush=True)
    secim = {}
    for h in HEDEF:
        p, c = min(say, key=lambda z: abs(np.log(max(z[1], 0.1) / h)))
        if c < h / 1.6 and h > max(cc for _, cc in say): secim[h] = None   # ulaşılamaz
        else: secim[h] = (p, c)
    return secim, say


SATIR, PORT = [], {}


def kaydet(aile, hedef, p, x, sinir=SINIR0):
    ad = f"{aile}|{hedef}|{p}"
    o, r = tam_degerlendir(x, sinir, ad); o.update(aile=aile, hedef=hedef, param=str(p)); SATIR.append(o); PORT[ad] = r
    print(f"  {ad}: OOS n/ay {o['oos_n_ay']:.0f} net {o['oos_net']:+.0f}$ dd {o['oos_dd']*100:.0f}% oran {o['oos_oran']:.3f}", flush=True)


# ---------------- F1: model eşiği ----------------
def f1(tau, coins=None):
    x = S[S.tahmin > tau]
    if coins is not None: x = x[x.sembol.isin(coins)]
    return x[KOL]


qs = sorted(set([float(v) for v in np.quantile(S[S.t_giris < OOS_BAS].tahmin, [0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.98])] + [0.0]))
taus = [-9.0] + qs
sec1, say1 = merdiven(f1, taus, IS_BAS_F1, aile="F1")
kaydet("F1-temel", "P1", 0.0, f1(0.0))
for h, v in sec1.items():
    if v is None: SATIR.append(dict(aile="F1", hedef=h, param="ulaşılamaz", ad=f"F1|{h}|-")); continue
    kaydet("F1", h, round(v[0], 4), f1(v[0]))

# ---------------- F2/F3: strateji birleşimi ----------------
isT = T[T.t_giris < OOS_BAS]
st = isT.groupby("strat").agg(n=("R", "size"), R=("R", "mean"))
st = st[st.n >= 200].sort_values("R", ascending=False)
st["sira"] = np.arange(len(st))
tf_of = T.groupby("strat").tf.first()


def f2(k, tfs=(1, 4)):
    liste = [s for s in st.index if tf_of[s] in tfs][:k]
    x = T[T.strat.isin(liste)][KOL].copy(); x["oncelik"] = x.strat.map(st.sira); return x


for aile, tfs in (("F2", (1, 4)), ("F3-4s", (4,)), ("F3-1s", (1,))):
    nmax = sum(tf_of[s] in tfs for s in st.index)
    izg = sorted(set([k for k in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64, 96, 128) if k <= nmax] + [nmax]))
    sec, _ = merdiven(lambda k: f2(k, tfs), izg, IS_BAS, aile=aile)
    for h, v in sec.items():
        if v is None: SATIR.append(dict(aile=aile, hedef=h, param="ulaşılamaz", ad=f"{aile}|{h}|-")); continue
        kaydet(aile, h, v[0], f2(v[0], tfs))
    if aile == "F2": sec2 = sec

# ---------------- F4: coin evreni ----------------
hacim_is = {s: HV[s][(HV[s].index >= IS_BAS_F1) & (HV[s].index < OOS_BAS)].mean() for s in HV}
on = sorted(hacim_is, key=hacim_is.get, reverse=True)[:10]
for ad, coins in (("6", ALTI), ("10", on), ("20", None)):
    kaydet("F4", ad + " coin", 0.0, f1(0.0, coins))

# ---------------- F5: pozisyon sınırı ----------------
k200 = sec2[200][0] if sec2.get(200) else st.shape[0]
for ad, sn in (("risk1-top10", dict(risk=0.01, top=0.10, yon=0.06, nom=3.0)), ("risk1-top20", dict(risk=0.01, top=0.20, yon=0.12, nom=6.0)),
               ("risk0.5-top5", dict(risk=0.005, top=0.05, yon=0.03, nom=3.0)), ("risk0.5-top10", dict(risk=0.005, top=0.10, yon=0.06, nom=3.0))):
    kaydet("F5", ad, k200, f2(k200), sinir=sn)

# ---------------- karar ----------------
D = pd.DataFrame(SATIR)
D.to_csv(f"{OUT}/basamaklar.csv", index=False)
temel = D[D.aile == "F1-temel"].iloc[0]
def guclu(r):
    if r["aile"] == "F1-temel" or r.get("param") == "ulaşılamaz" or pd.isna(r.get("oos_net")): return False
    c1 = r["oos_net_x1.5"] > 0; c2 = r["oosa_net"] > 0 and r["oosb_net"] > 0; c3 = r["oos_dd"] >= -0.35
    if temel["oos_net"] > 0: c4 = r["oos_oran"] >= 1.25 * temel["oos_oran"]
    else: c4 = (r["oos_oran"] > 0) and (r["oos_aylik_p"] > temel["oos_aylik_p"])
    c5 = r["is_oran"] > temel["is_oran"]
    return bool(c1 and c2 and c3 and c4 and c5)
D["guclu"] = D.apply(guclu, axis=1)
secilen = D[D.guclu].sort_values("is_oran", ascending=False).head(1)

# ---------------- ayrıştırma (F2 ve F1 merdiveni) ----------------
def ayristir(aile):
    d = D[(D.aile == aile) & (D.param != "ulaşılamaz")].sort_values("oos_n_ay")
    sat = []
    onceki = None
    for r in d.to_dict("records"):
        A = PORT[r["ad"]]["A"]
        if onceki is not None:
            A0 = PORT[onceki]["A"]
            k0 = set(zip(A0.sembol, A0.tg, A0.strat)); k1 = set(zip(A.sembol, A.tg, A.strat))
            yeni = A[[z not in k0 for z in zip(A.sembol, A.tg, A.strat)]]; cikan = A0[[z not in k1 for z in zip(A0.sembol, A0.tg, A0.strat)]]
            ortak0 = A0[[z in k1 for z in zip(A0.sembol, A0.tg, A0.strat)]]; ortak1 = A[[z in k0 for z in zip(A.sembol, A.tg, A.strat)]]
            d_top = A.pnl.sum() - A0.pnl.sum()
            sat.append(f"  {onceki.split('|')[1]}→{r['ad'].split('|')[1]}: Δnet {d_top:+.0f}$ = eklenen {len(yeni)} işlem {yeni.pnl.sum():+.0f}$ "
                       f"(brüt ort {yeni.bf.mean()*100:+.3f}%, net {yeni.net.mean()*100:+.3f}%) − yerinden edilen {len(cikan)} işlem {cikan.pnl.sum():+.0f}$ "
                       f"(brüt {cikan.bf.mean()*100 if len(cikan) else float('nan'):+.3f}%) + ortak {len(ortak1)} işlemde boyut/yol farkı {ortak1.pnl.sum() - ortak0.pnl.sum():+.0f}$ "
                       f"| maliyet $ {A.maliyet.sum() - A0.maliyet.sum():+.0f}")
        onceki = r["ad"]
    return sat


def f(x, y="%"): return "—" if pd.isna(x) else (f"{x*100:+.2f}%" if y == "%" else f"{x:+.0f}$")
sat = ["K-SIKLIK-1 — işlem sıklığı ile net kazanç (OOS 2025-01 – 2026-11, 23 ay; 1.000 $ başlangıç, MTM saatlik)", ""]
sat.append(f"Temel çizgi = F1 τ=0 (P1'in seçim kuralı, 4 trend × 4 s, 20 coin). Veri önceden yerelde. Maliyet yön başına %0,08 + stop %0,05 + gerçek fonlama.")
sat.append("")
sat.append("aile | hedef | param | ay/işlem | işlem başı net (% / R) | brüt | maliyet | 1k net $ | 10k net $ | toplam maliyet 1k $ | MTM düşüş | aylık%/düşüş | ×1,5 net | ×2 net | OOS-a / OOS-b | IS ay/işlem, IS oran | güçlü")
for r in D.to_dict("records"):
    if r["param"] == "ulaşılamaz": sat.append(f"{r['aile']} | {r['hedef']} | ulaşılamaz (aday arzı/sınırlar)"); continue
    sat.append(f"{r['aile']} | {r['hedef']} | {r['param']} | {r['oos_n_ay']:.0f} (aday {r['oos_aday_ay']:.0f}, red %{r['oos_red_pay']*100:.0f}) | {f(r['oos_net_ort'])} / {r['oos_R_ort']:+.3f} | "
               f"{f(r['oos_brut_ort'])} | {f(r['oos_mal_ort'])} | {r['oos_net']:+.0f} | {r['oos_net_10k']:+.0f} | {r['oos_maliyet']:.0f} | {r['oos_dd']*100:.1f}% | "
               f"{r['oos_oran']:+.3f} | {r['oos_net_x1.5']:+.0f} | {r['oos_net_x2.0']:+.0f} | {r['oosa_net']:+.0f} / {r['oosb_net']:+.0f} | "
               f"{r['is_n_ay']:.0f}, {r['is_oran']:+.3f} | {'EVET' if r['guclu'] else '-'}")
sat.append("")
sat.append("Rejim katkısı (OOS, özsermayeye göre toplam getiri katkısı; ayı/yatay/boğa | oynaklık yüksek/düşük):")
for q in D[D.param != "ulaşılamaz"].to_dict("records"):
    sat.append(f"  {q['ad']}: ayı {q.get('rej_ayı', 0)*100:+.1f}% (n {q.get('rej_ayı_n', 0):.0f}), yatay {q.get('rej_yatay', 0)*100:+.1f}% (n {q.get('rej_yatay_n', 0):.0f}), "
               f"boğa {q.get('rej_boğa', 0)*100:+.1f}% (n {q.get('rej_boğa_n', 0):.0f}) | yüksek oyn {q.get('oyn_yüksek', 0)*100:+.1f}%, düşük {q.get('oyn_düşük', 0)*100:+.1f}% | "
               f"10k likidite: en büyük nominal / saatlik hacim %{q.get('lik_10k_max', np.nan)*100:.2f}")
sat.append("")
sat.append("Red nedenleri (OOS, aday başına; sembol = aynı coinde açık pozisyon / toplam = toplam risk sınırı / yon = yön riski / nominal):")
for q in D[D.param != "ulaşılamaz"].to_dict("records"):
    tot = max(q["oos_aday_ay"] * ay_say(OOS_BAS, OOS_SON), 1)
    sat.append(f"  {q['ad']}: alınan %{(1-q['oos_red_pay'])*100:.1f} | sembol %{q['oos_red_sembol']/tot*100:.1f} | toplam %{q['oos_red_toplam']/tot*100:.1f} | "
               f"yön %{q['oos_red_yon']/tot*100:.1f} | nominal %{q['oos_red_nominal']/tot*100:.1f}")
sat.append("")
sat.append("Ayrıştırma (F2 merdiveni, sıklık arttıkça eklenen ve yerinden edilen işlemler, OOS):"); sat += ayristir("F2")
sat.append("Ayrıştırma (F1 merdiveni):"); sat += ayristir("F1")
sat.append("")
sat.append("Karar: " + (f"GÜÇLÜ ALTERNATİF VAR → {secilen.iloc[0].ad} (IS oranı en yüksek güçlü basamak); E-SIKLIK-1 ayrı ön kayıtla başlatılır."
                        if len(secilen) else "Güçlü alternatif yok → sıklık artırılmaz; mevcut düzen kalır."))
open(RAPOR, "w").write("\n".join(sat) + "\n"); print("\n".join(sat))
json.dump({"secilen": None if not len(secilen) else secilen.iloc[0].ad}, open(f"{OUT}/karar.json", "w"))

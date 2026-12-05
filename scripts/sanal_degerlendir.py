"""E-SANAL-1 değerlendirme (ön kayıt: docs/on_kayit_sanal_2026_12.md). Kapanan işlem sayısı 30 / 100 / 300 eşiğini ilk geçtiğinde çalışır
(ya da SANAL_DEGERLENDIR_ZORLA=1). Ölçer: sinyal eşliği (Binance perp arşivi ↔ canlı v3 tetikleri), yürütme eşliği (aynı işlemin Binance perp
arşivinde backtest çıkışı), işlem maliyeti (model %0,16 + stopta %0,05), net performans ve belirsizliği (haftaya kümeli), MTM düşüş, karar."""
import io, json, os, sys, zipfile, datetime as dt, numpy as np, pandas as pd, requests
from scipy.stats import norm
from sanal import motor as M
try:
    from ekotakip import bildirim
except Exception:
    bildirim = None
KL = os.environ.get("SANAL_DIZIN", "data/sanal_islem"); DEF, DUR, ANL = f"{KL}/defter.csv", f"{KL}/durum.json", f"{KL}/anlik.csv"
V3 = os.environ.get("V3_DEFTER", "/tmp/kuv/data/kripto_uyari/v3_defter.csv")
MU_BT, SE_BT_N = 0.087, 1.61           # backtest (1b motoru, cüzdan boyutu, 4 trend, alınan 1.267 işlem): ort net R, işlem sd
MU0, TAU = 0.5 * MU_BT, MU_BT          # şüpheci önsel: backtestin yarısı, sd = backtest
MODEL_MAL_BP = 16.0                    # işlem başı (iki taraf) model maliyeti; stop çıkışında +5
TREND = ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"]
S = requests.Session(); ONB = {}


def arsiv_4s(sem, t0, t1):
    """Binance USDⓈ-M perp 4 s arşivi (data.binance.vision günlük dosyalar) [t0, t1) → DataFrame(t,o,h,l,c)"""
    par = []
    for g in pd.date_range(pd.to_datetime(t0, unit="s").floor("D"), pd.to_datetime(t1, unit="s").floor("D")):
        k = (sem, g)
        if k not in ONB:
            d = g.strftime("%Y-%m-%d"); ONB[k] = None
            try:
                r = S.get(f"https://data.binance.vision/data/futures/um/daily/klines/{sem}USDT/4h/{sem}USDT-4h-{d}.zip", timeout=30)
                if r.status_code == 200:
                    z = zipfile.ZipFile(io.BytesIO(r.content)); x = pd.read_csv(z.open(z.namelist()[0]), header=None)
                    if not str(x.iloc[0, 0]).isdigit(): x = x.iloc[1:]
                    x = x.iloc[:, :5].astype(float); x.columns = ["t", "o", "h", "l", "c"]; x["t"] = (x.t // 1000).astype(int); ONB[k] = x
            except Exception:
                pass
        if ONB[k] is not None: par.append(ONB[k])
    if not par: return None
    x = pd.concat(par).drop_duplicates("t").sort_values("t")
    return x[(x.t >= t0) & (x.t < t1)].reset_index(drop=True)


def kume_se(R, t):
    w = pd.to_datetime(t, unit="s").dt.to_period("W"); ws = R.groupby(w.values).sum()
    return float(np.sqrt(ws.var(ddof=1) * len(ws)) / len(R)) if len(ws) > 1 else np.nan


D = pd.read_csv(DEF) if os.path.exists(DEF) else pd.DataFrame()
durum = json.load(open(DUR)) if os.path.exists(DUR) else {}
if not len(D) or "durum" not in D: sys.exit(0)
Kp = D[D.durum == "kapandi"].copy(); n = len(Kp)
esikler = [e for e in (30, 100, 300) if n >= e and e not in durum.get("raporlanan", [])]
if not esikler and os.environ.get("SANAL_DEGERLENDIR_ZORLA") != "1": sys.exit(0)
esik = max(esikler) if esikler else n
out = [f"E-SANAL-1 değerlendirme — {n} kapanan işlem (eşik {esik}), {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC"]

# 1) sinyal eşliği: değerlendirme penceresindeki her 4 s mumda Binance perp arşivi tetikleri ↔ v3 trend adayları (model öncesi)
V = pd.read_csv(V3); V = V[V.aday.isin(TREND)]
t_bas = int(durum.get("baslangic_ts", D.sinyal_ts.min())) // 14400 * 14400 + 14400; t_bit = int(pd.Timestamp.now(tz="UTC").timestamp()) // 86400 * 86400 - 86400
arsiv = set(); eksik = 0
for sem in sorted(set(V.sembol)):
    g = arsiv_4s(sem, t_bas - 14400 * 140, t_bit)
    if g is None or len(g) < 150: eksik += 1; continue
    for i in range(140, len(g)):
        tsig = int(g.t.iloc[i]) + 14400
        if tsig < t_bas or tsig > t_bit: continue
        for ad, d_ in M.isaret(g.c.iloc[:i + 1].to_numpy(), g.h.iloc[:i + 1].to_numpy(), g.l.iloc[:i + 1].to_numpy()).items():
            if d_ != 0: arsiv.add((sem, f"{ad}-4s-A-TR", tsig, d_))
canli = {(r.sembol, r.aday, int(r.sinyal_ts), int(r.yon)) for r in V.itertuples() if t_bas <= r.sinyal_ts <= t_bit}
ort = arsiv & canli
esl = len(ort) / max(1, len(arsiv | canli))
out.append(f"1) Sinyal eşliği (tetik, model öncesi; spot canlı ↔ perp arşiv): ortak {len(ort)}, yalnız arşiv {len(arsiv-canli)}, yalnız canlı {len(canli-arsiv)}, "
           f"Jaccard %{esl*100:.0f} (eksik arşivli sembol {eksik})")

# 2) yürütme eşliği ve maliyet
sat = []
for r in Kp.itertuples():
    g = arsiv_4s(r.sembol, int(r.sinyal_ts) - 14400 * 140, int(r.cikis_ts) + 14400 * 2)
    bt = None; E_bt = np.nan
    if g is not None and (g.t == int(r.sinyal_ts)).any():
        i0 = int(np.where(g.t == int(r.sinyal_ts))[0][0]); atr = M.atr_seri(g.o, g.h, g.l, g.c)
        E_bt = float(g.o.iloc[i0]); st0 = E_bt - r.yon * 2 * atr[i0 - 1]
        mum = list(g.iloc[i0:].itertuples(index=False, name=None)); z = M.backtest_cikis(int(r.yon), E_bt, st0, mum, atr[i0:])
        if z: bt = (r.yon * (z[1] / E_bt - 1) - 2 * 0.0008 - 0.0005) / (2 * atr[i0 - 1] / E_bt)
    cikis_kayma = abs(r.cikis / r.cikis_temel - 1) * 1e4
    sat.append(dict(R=r.R, R_bt=bt, giris_gecikme_bp=r.yon * (r.giris / E_bt - 1) * 1e4 if np.isfinite(E_bt) else np.nan,
                    maliyet_bp=10 + r.giris_etki_bp + cikis_kayma, model_bp=MODEL_MAL_BP + (5 if r.cikis_tip in ("stop", "bosluk") else 0), t=r.giris_ts))
X = pd.DataFrame(sat)
mal_oran = X.maliyet_bp.mean() / X.model_bp.mean()
uy = X.dropna(subset=["R_bt"])
out.append(f"2) Yürütme: ölçülen maliyet ort {X.maliyet_bp.mean():.1f} bp (ücret 10 + giriş defter etkisi {(X.maliyet_bp-10).mean():.1f}), model {X.model_bp.mean():.1f} bp → oran {mal_oran:.2f}; "
           f"gecikme+mekan farkı (OKX dolum − Binance perp mum açılışı, aleyhe +) medyan {X.giris_gecikme_bp.median():.1f} bp")
out.append(f"   aynı işlemlerin Binance perp arşivinde backtest çıkışı: {len(uy)} işlem, sanal ort R {uy.R.mean():+.3f}, backtest ort R {uy.R_bt.mean():+.3f}, "
           f"fark ort {(uy.R-uy.R_bt).mean():+.3f} R (sd {(uy.R-uy.R_bt).std():.2f}), işaret uyumu %{(np.sign(uy.R)==np.sign(uy.R_bt)).mean()*100:.0f}")

# 3) performans ve belirsizlik
R = Kp.R.astype(float); se = kume_se(R, Kp.giris_ts); se = se if np.isfinite(se) else R.std() / np.sqrt(n)
m, sd, p_pos = M.posterior(R.mean(), se, MU0, TAU)
z_zarar = (R.mean() - MU_BT) / se; p_zarar = float(norm.cdf(z_zarar))
A = pd.read_csv(ANL) if os.path.exists(ANL) else None
dd = float((A.mtm / A.mtm.cummax() - 1).min()) if A is not None and len(A) else np.nan
dd_uc = float((A.mtm_uc / A.mtm.cummax() - 1).min()) if A is not None and len(A) else np.nan
cuz = durum.get("cuzdan", np.nan)
out.append(f"3) Net performans: ort R {R.mean():+.3f} (%90 GA {R.mean()-1.645*se:+.3f} … {R.mean()+1.645*se:+.3f}, haftaya kümeli se {se:.3f}), isabet %{(R>0).mean()*100:.0f}; "
           f"cüzdan 1.000 → {cuz:,.0f} $; MTM düşüş %{dd*100:.0f} (fitil %{dd_uc*100:.0f})")
out.append(f"   backtestten kötü mü (tek yönlü, H0: μ = {MU_BT}): p = {p_zarar:.3f}; şüpheci önselle sonsal ort {m:+.3f} R, sd {sd:.3f}, P(μ > 0) = %{p_pos*100:.0f}")

# 4) ön kayıtlı karar
if esik < 100:
    ok = esl >= 0.90 and mal_oran <= 1.5 and (not np.isfinite(dd) or dd > -0.35)
    karar = "DEVAM (operasyonel denetim geçti)" if ok else "DÜZELT: yürütme/eşlik sorunu — strateji değiştirilmez, motor/otomasyon incelenir"
else:
    if p_zarar <= 0.05 or p_pos < 0.5 or mal_oran > 1.75 or (np.isfinite(dd) and dd <= -0.35): karar = "DURDUR: canlı sonuç backtestle uyumsuz ya da maliyet/düşüş sınırı aşıldı"
    elif mal_oran <= 1.25 and esl >= 0.90 and p_zarar > 0.10 and p_pos >= 0.75: karar = "PİLOT ÖNERİLİR (1.000 $, 0,5×) — kullanıcı onayı gerekir"
    else: karar = "SANAL DEVAM (300 işleme kadar); pilot için kanıt yetersiz"
out.append(f"4) KARAR ({esik} işlem kuralı): {karar}")
metin = "\n".join(out); print(metin)
os.makedirs(f"{KL}/raporlar", exist_ok=True); open(f"{KL}/raporlar/degerlendirme_{n}.txt", "w").write(metin)
if esikler:
    durum.setdefault("raporlanan", []).extend(esikler); json.dump(durum, open(DUR, "w"))
    if bildirim: bildirim.gonder("🧪 " + metin[:3500])

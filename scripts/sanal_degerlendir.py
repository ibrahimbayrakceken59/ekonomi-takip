"""E-SANAL-1 değerlendirme (s1.1: P1 karar portföyü + P2 oynaklık hedefli izleme portföyü; CR1 kümeli se; önsel duyarlılığı; çıkış maliyeti TAHMİN etiketli) (ön kayıt: docs/on_kayit_sanal_2026_12.md). Kapanan işlem sayısı 30 / 100 / 300 eşiğini ilk geçtiğinde çalışır
(ya da SANAL_DEGERLENDIR_ZORLA=1). Ölçer: sinyal eşliği (Binance perp arşivi ↔ canlı v3 tetikleri), yürütme eşliği (aynı işlemin Binance perp
arşivinde backtest çıkışı), işlem maliyeti (model %0,16 + stopta %0,05), net performans ve belirsizliği (haftaya kümeli), MTM düşüş, karar."""
import io, json, os, sys, time, zipfile, datetime as dt, numpy as np, pandas as pd, requests
from scipy.stats import norm
from sanal import motor as M
try:
    from ekotakip import bildirim
except Exception:
    bildirim = None
KOK = os.environ.get("SANAL_DIZIN", "data/sanal_islem")
V3 = os.environ.get("V3_DEFTER", "/tmp/kuv/data/kripto_uyari/v3_defter.csv")
MU_BT, SE_BT_N = 0.087, 1.61           # backtest (1b motoru, cüzdan boyutu, 4 trend, alınan 1.267 işlem): ort net R, işlem sd
MU0, TAU = 0.5 * MU_BT, MU_BT          # şüpheci önsel: backtestin yarısı, sd = backtest
MODEL_MAL_BP = 16.0; BEKLE_SN = 10 * 86400  # eşik değerlendirmesi veri için en fazla 10 gün bekler (s1.3)                    # işlem başı (iki taraf) model maliyeti; stop çıkışında +5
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


def degerlendir(P_AD, P_DIZIN):
    KL = P_DIZIN; DEF, DUR, ANL = f"{KL}/defter.csv", f"{KL}/durum.json", f"{KL}/anlik.csv"
    D = pd.read_csv(DEF) if os.path.exists(DEF) and os.path.getsize(DEF) > 0 else pd.DataFrame()
    durum = json.load(open(DUR)) if os.path.exists(DUR) else {}
    if not len(D) or "durum" not in D: return
    Kp = D[D.durum == "kapandi"].copy(); n = len(Kp)
    if n == 0: print(f"{P_AD}: kapanan işlem yok"); return
    def hesapla(Kp, n, esik):
        out = [f"E-SANAL-1 {P_AD} değerlendirme — {n} kapanan işlem (eşik {esik}), {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC"]

        # 1) sinyal eşliği: değerlendirme penceresindeki her 4 s mumda Binance perp arşivi tetikleri ↔ v3 trend adayları (model öncesi)
        V = pd.read_csv(V3) if os.path.exists(V3) else pd.DataFrame(columns=["aday", "sembol", "sinyal_ts", "yon"]); V = V[V.aday.isin(TREND)]
        t_bas = int(durum.get("baslangic_ts", D.sinyal_ts.min())) // 14400 * 14400 + 14400; t_bit_arsiv = int(pd.Timestamp.now(tz="UTC").timestamp()) // 86400 * 86400 - 86400; t_son = int(Kp.cikis_ts.max()); t_bit = min(t_bit_arsiv, t_son)
        arsiv = set(); eksik = 0
        for sem in sorted(set(V.sembol)):
            g = arsiv_4s(sem, t_bas - 14400 * 140, t_bit)
            if g is None or len(g) < 141: eksik += 1; continue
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
            cikis_bp = float(getattr(r, "cikis_etki_bp", abs(r.cikis / r.cikis_temel - 1) * 1e4))
            st_k = r.yon * (r.stop_son - r.cikis_temel) / r.stop_son * 1e4 if hasattr(r, "stop_son") and r.stop_son == r.stop_son else np.nan
            sat.append(dict(R=r.R, R_bt=bt, giris_gecikme_bp=r.yon * (r.giris / E_bt - 1) * 1e4 if np.isfinite(E_bt) else np.nan, giris_bp=r.giris_etki_bp, cikis_bp=cikis_bp,
                            stop_kayma_bp=st_k, maliyet_bp=10 + r.giris_etki_bp + cikis_bp + (st_k if np.isfinite(st_k) else 0.0), model_bp=MODEL_MAL_BP + 5, t=r.giris_ts))
        X = pd.DataFrame(sat)
        mal_oran = X.maliyet_bp.mean() / X.model_bp.mean()
        uy = X.dropna(subset=["R_bt"])
        fb = int((Kp.get("fon_durum", pd.Series(dtype=object)) == "bekliyor").sum())
        out.append(f"   veri: 4 s yedekle denetlenen işlem {int((Kp.get('veri', pd.Series(dtype=object)) == '4s_yedek').sum())}, fonlaması bekleyen {fb}, kısmi dolum {int(Kp.get('kismi', pd.Series(dtype=object)).astype(str).isin(['True', '1', '1.0']).sum())}")
        out.append(f"2) Toplam yürütme farkı ort {X.maliyet_bp.mean():.1f} bp = ücret 10 + giriş defter etkisi (ÖLÇÜLDÜ) {X.giris_bp.mean():.1f} + "
                   f"stop kayması (dolum temeli − stop, aleyhe +; boşluklar dahil, 1 dk ile ÖLÇÜLDÜ) {X.stop_kayma_bp.mean():.1f} + çıkış defter etkisi (TAHMİN) {X.cikis_bp.mean():.1f}; "
                   f"model (ücret+makas+kayma 16 + stop 5) {X.model_bp.mean():.1f} bp → oran {mal_oran:.2f}")
        out.append(f"   gecikme+mekân farkı (OKX dolum − Binance perp mum açılışı, aleyhe +) medyan {X.giris_gecikme_bp.median():.1f} bp")
        out.append(f"   aynı işlemlerin Binance perp arşivinde backtest çıkışı: {len(uy)} işlem, sanal ort R {uy.R.mean():+.3f}, backtest ort R {uy.R_bt.mean():+.3f}, "
                   f"fark ort {(uy.R-uy.R_bt).mean():+.3f} R (sd {(uy.R-uy.R_bt).std():.2f}), işaret uyumu %{(np.sign(uy.R)==np.sign(uy.R_bt)).mean()*100:.0f}")

        # 3) performans ve belirsizlik
        R = Kp.R.astype(float); hafta = pd.to_datetime(Kp.giris_ts, unit="s").dt.to_period("W").astype(str).values
        se = M.kume_se(R, hafta); se = se if np.isfinite(se) and se > 0 else max(R.std() / np.sqrt(n), 1e-6)
        Rk = Kp.R_kotumser.astype(float) if "R_kotumser" in Kp else R
        m, sd, p_pos = M.posterior(R.mean(), se, MU0, TAU)
        z_zarar = (R.mean() - MU_BT) / se; p_zarar = float(norm.cdf(z_zarar))
        A = pd.read_csv(ANL) if os.path.exists(ANL) else None
        dd = float((A.mtm / A.mtm.cummax() - 1).min()) if A is not None and len(A) else np.nan
        dd_uc = float((A.mtm_uc / A.mtm.cummax() - 1).min()) if A is not None and len(A) else np.nan
        cuz = durum.get("cuzdan", np.nan)
        out.append(f"3) Net performans: ort R {R.mean():+.3f} (%90 GA {R.mean()-1.645*se:+.3f} … {R.mean()+1.645*se:+.3f}, haftaya kümeli se {se:.3f}), isabet %{(R>0).mean()*100:.0f}; "
                   f"cüzdan 1.000 → {cuz:,.0f} $; MTM düşüş %{dd*100:.0f} (fitil %{dd_uc*100:.0f})")
        out.append(f"   kötümser çıkış (tetik dakikasının aleyhe ucu) ile ort R {Rk.mean():+.3f}; toplam maliyet {Kp.get('maliyet_usd', pd.Series(dtype=float)).sum():,.0f} $, toplam risk {Kp.get('risk_usd', Kp.get('risk', pd.Series(dtype=float))).sum():,.0f} $")
        dz = M.onsel_duyarlilik(R.mean(), se); p_duz = dz[("duz", None)]
        out.append("   önsel duyarlılığı P(μ>0): düz %{:.0f} | ".format(p_duz * 100) + " | ".join(f"ort {m0:+.3f}, sd {t0:.3f}: %{v*100:.0f}" for (m0, t0), v in dz.items() if m0 != "duz"))
        out.append(f"   backtestten kötü mü (tek yönlü, H0: μ = {MU_BT}): p = {p_zarar:.3f}; şüpheci önselle sonsal ort {m:+.3f} R, sd {sd:.3f}, P(μ > 0) = %{p_pos*100:.0f}")

        # 4) veri tamlığı (s1.2): eksikse pilot önerisi ÜRETİLMEZ
        eksikler = []
        if fb > 0: eksikler.append(f"fonlaması bekleyen {fb} işlem")
        if not np.isfinite(durum.get("cuzdan", np.nan)): eksikler.append("cüzdan değeri yok")
        if A is None or not len(A) or not np.isfinite(A.mtm.iloc[-1]): eksikler.append("son MTM özkaynağı yok")
        elif A[A.ts >= A.ts.max() - 7 * 86400].mtm.isna().any(): eksikler.append(f"son 7 günde {int(A[A.ts >= A.ts.max() - 7 * 86400].mtm.isna().sum())} eksik MTM özkaynağı")
        if eksik > 0: eksikler.append(f"Binance perp arşivi eksik sembol {eksik}")
        if len(uy) < n: eksikler.append(f"arşivde yürütme eşliği hesaplanamayan işlem {n - len(uy)}")
        if not len(arsiv | canli): eksikler.append("sinyal eşliği penceresi boş")
        if t_son > t_bit_arsiv: eksikler.append("son işlemlerin Binance arşivi henüz yayımlanmadı")
        if X.stop_kayma_bp.isna().any(): eksikler.append(f"stop kayması ölçülemeyen işlem {int(X.stop_kayma_bp.isna().sum())}")
        out.append("   veri tamlığı: " + ("TAM" if not eksikler else "EKSİK — " + "; ".join(eksikler)))
        # 5) ön kayıtlı karar
        if esik < 100:
            ok = esl >= 0.90 and mal_oran <= 1.5 and (not np.isfinite(dd) or dd > -0.35) and not eksikler
            karar = "DEVAM (operasyonel denetim geçti); performans için KANIT YETERSİZ — 30 işlem karar için çok az" if ok else "DÜZELT: yürütme/eşlik/veri sorunu — strateji değiştirilmez, motor/otomasyon incelenir"
        else:
            if p_zarar <= 0.05 or p_pos < 0.5 or mal_oran > 1.75 or (np.isfinite(dd) and dd <= -0.35): karar = "DURDUR: canlı sonuç backtestle uyumsuz ya da maliyet/düşüş sınırı aşıldı"
            elif eksikler: karar = "VERİ EKSİK — pilot önerisi üretilmedi; KANIT YETERSİZ, gerçek işlem yapılmamalı (eksikler yukarıda)"
            elif mal_oran <= 1.25 and esl >= 0.90 and p_zarar > 0.10 and p_pos >= 0.75 and p_duz >= 0.60:
                karar = "PİLOT ÖNERİLİR (1.000 $, 0,5×) — kanıt pilot için yeterli; gerçek sermaye için DEĞİL. Kullanıcı onayı gerekir"
            else: karar = "KANIT YETERSİZ — gerçek işlem yapılmamalı; sanal aşama sürüyor (300 işleme kadar)"
        if P_AD != "P1": karar = "İZLEME portföyü — karar P1'e göre verilir; bu sonuç yalnız boyut kuralı karşılaştırması içindir"
        out.append(f"5) KARAR ({esik} işlem kuralı): {karar}")
        return "\n".join(out), eksikler

    def kaydet(metin, esik):
        os.makedirs(f"{KL}/raporlar", exist_ok=True); open(f"{KL}/raporlar/degerlendirme_{esik}.txt", "w").write(metin)

    if os.environ.get("SANAL_DEGERLENDIR_ZORLA") == "1":
        metin, _ = hesapla(Kp, n, n); print(metin); kaydet(metin, n); return
    raporlanan = durum.setdefault("raporlanan", []); bekleyen = durum.setdefault("bekleyen", {})
    hedef = sorted({e for e in (30, 100, 300) if n >= e and e not in raporlanan} | {int(k) for k in bekleyen})
    simdi = time.time(); degisti = False
    for esik in hedef:
        Ks = Kp.sort_values("cikis_ts").iloc[:esik]          # eşik değerlendirmesi her zaman İLK `esik` kapanan işlemle
        metin, eksikler = hesapla(Ks, esik, esik)
        ilk = bekleyen.get(str(esik))
        if eksikler and (ilk is None or simdi - ilk < BEKLE_SN):
            if ilk is None:
                bekleyen[str(esik)] = simdi; degisti = True
                if bildirim: bildirim.gonder(f"⏳ E-SANAL-1 {P_AD}: {esik} işlem değerlendirmesi veri bekliyor ({'; '.join(eksikler)}). "
                                             f"Veri gelince otomatik tekrarlanacak (en fazla {BEKLE_SN // 86400} gün). Bu arada karar yok; gerçek işlem yapılmamalı.")
            print(f"{P_AD} eşik {esik}: veri bekleniyor — " + "; ".join(eksikler)); continue
        if eksikler: metin += f"\n(Veri {BEKLE_SN // 86400} gün beklendi, tamamlanamadı; değerlendirme VERİ EKSİK olarak kesinleşti.)"
        print(metin); kaydet(metin, esik)
        raporlanan.append(esik); bekleyen.pop(str(esik), None); degisti = True
        if bildirim: bildirim.gonder("🧪 " + metin[:3800])
    if degisti: json.dump(durum, open(DUR, "w"))



for _ad, _d in (("P1", KOK), ("P2-OYN30", f"{KOK}/oyn30")):
    degerlendir(_ad, _d)

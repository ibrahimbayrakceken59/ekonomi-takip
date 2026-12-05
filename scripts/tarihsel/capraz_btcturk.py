"""K-CAPRAZ-1 (ön kayıt: docs/on_kayit_kisa_2026_12.md §K-CAPRAZ-1). Keşif: 2024-01-01 – 2026-06-30 (bekletme 2026-07 – 11 ÇEKİLMEZ).
Soru: BtcTurk ↔ Binance aynı TRY paritesinde (BTCTRY birincil, USDTTRY ikincil), iki borsada envanter tutan biri (transfer beklemeden)
sapma açıldığında ucuzdan alıp pahalıya satarak, sapma kapanınca ters işlemle kapatarak 4 taker bacak ücreti sonrası kazanır mı?
Kaynaklar: BtcTurk graph-api klines (1 dk), Binance data.binance.vision aylık 1 dk mumlar. Gerçek işlem yok; anahtar gerekmez.
Çıktı: sonuc/capraz/{log.txt, ozet.txt, olay_<sembol>.parquet, mum_<borsa>_<sembol>.parquet}
Analiz kuralları ön kayıtta; bu dosya ön kayıtla birlikte veri çekilmeden commit edildi, sonradan değiştirilmez (değişirse yeni sürüm + gerekçe).
SÜRÜM 1.1 (5 Aralık 2026, eleştiri 2026-12-05 kritik 1 ve küçük 1; v1.0 sonucu OKUNMADAN): (a) BtcTurk ucuzken (s < 0) kötümser net işareti
düzeltildi — ön kayıt tanımına dönüş ("alınan bacak tepeden, satılan dipten"); (b) m_t ön kayıttaki gibi önceki 1440 DAKİKA (zamana dayalı
pencere), satır sayısı değil. Veri yeniden çekilmez: CAPRAZ_YEREL=<klasör> ile daldaki mum_*.parquet dosyalarından yeniden hesaplanır.
"""
import io, os, time, zipfile, datetime as dt
import requests, numpy as np, pandas as pd

BAS, SON = "2024-01-01", "2026-06-30"
SEMBOLLER = ["BTCTRY", "USDTTRY"]
AYLAR = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13) if f"{y}-{m:02d}" <= SON[:7]]
E_IZGARA = [0.006, 0.008, 0.012]          # açılış eşiği: |d − m| (log)
KAPAT = 0.001                              # kapanış: |d − m_açılış| ≤ %0,1
AZAMI_SURE = 1440                          # dk
C_BIRINCIL = 2 * (0.0010 + 0.0020)         # 4 taker bacak: Binance %0,10 + BtcTurk %0,20 (varsayım, ön kayıt)
C_DUSUK = 2 * (0.00075 + 0.0010)           # duyarlılık
KATILIM = 0.10
O = "sonuc/capraz"; os.makedirs(O, exist_ok=True)
log = []; S = requests.Session(); S.headers["User-Agent"] = "ekonomi-takip-arastirma"


def yaz_log(s):
    log.append(s); print(s, flush=True)
    open(f"{O}/log.txt", "w").write("\n".join(log))


def binance(sembol):
    p = []
    for a in AYLAR:
        yol = f"https://data.binance.vision/data/spot/monthly/klines/{sembol}/1m/{sembol}-1m-{a}.zip"
        for deneme in range(3):
            try:
                r = S.get(yol, timeout=120)
                if r.status_code == 404: yaz_log(f"binance yok {sembol} {a}"); break
                r.raise_for_status()
                z = zipfile.ZipFile(io.BytesIO(r.content))
                d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 2, 3, 4, 5, 7])
                if not str(d.iloc[0, 0]).isdigit(): d = d.iloc[1:]
                d = d.astype(float); d.columns = ["t", "o", "h", "l", "c", "v", "qv"]
                t = d["t"].astype("int64").to_numpy(); d["t"] = np.where(t > 1e14, t // 1_000_000, t // 1000) // 60 * 60
                p.append(d); break
            except Exception as e:
                if deneme == 2: yaz_log(f"binance hata {sembol} {a}: {str(e)[:120]}")
                time.sleep(3)
    if not p: return None
    d = pd.concat(p).drop_duplicates("t").set_index("t").sort_index()
    yaz_log(f"binance {sembol}: {len(d)} dk, {len(p)} ay")
    return d


def btcturk(sembol, cozunurluk=1):
    """graph-api klines/history; 1 günlük pencerelerle, eksik dönerse son zamandan devam."""
    U = "https://graph-api.btcturk.com/v1/klines/history"
    t0 = int(pd.Timestamp(BAS, tz="UTC").timestamp()); t1 = int(pd.Timestamp(SON, tz="UTC").timestamp()) + 86400 - 60
    adim = 86400 * max(1, cozunurluk)
    p = []; t = t0; hata = 0
    while t <= t1:
        son = min(t + adim - 60, t1)
        try:
            r = S.get(U, params={"symbol": sembol, "resolution": cozunurluk, "from": t, "to": son}, timeout=60)
            if r.status_code in (429, 503): time.sleep(10); continue
            r.raise_for_status(); j = r.json()
            if j.get("s") == "ok" and j.get("t"):
                d = pd.DataFrame({k: j[k] for k in ("t", "o", "h", "l", "c", "v")}).astype(float)
                d = d[(d.t >= t) & (d.t <= son)]
                p.append(d)
                if len(d) and d.t.max() < son - 60 * cozunurluk and len(d) >= 500:   # sayfa sınırı olasılığı
                    t = int(d.t.max()) + 60 * cozunurluk; continue
            hata = 0
        except Exception as e:
            hata += 1
            if hata in (1, 5, 20): yaz_log(f"btcturk hata {sembol} {dt.datetime.utcfromtimestamp(t):%F}: {str(e)[:120]}")
            if hata > 40: yaz_log("btcturk: çok hata, durdu"); break
            time.sleep(min(30, 2 * hata)); continue
        t = son + 60
        time.sleep(0.25)
    if not p: yaz_log(f"btcturk {sembol}: veri yok"); return None
    d = pd.concat(p); d["t"] = (d["t"].astype("int64") // 60) * 60
    d = d.drop_duplicates("t").set_index("t").sort_index(); d["qv"] = d["v"] * (d["o"] + d["h"] + d["l"] + d["c"]) / 4
    ay = pd.to_datetime(d.index, unit="s").strftime("%Y-%m").value_counts().sort_index()
    yaz_log(f"btcturk {sembol} çözünürlük {cozunurluk}: {len(d)} mum; ay başı mum: " + ", ".join(f"{k}:{v}" for k, v in ay.items()))
    return d


def kotumser(s, lb_a, hb_a, ln_a, hn_a, lb_k, hb_k, ln_k, hn_k):
    """Kötümser brüt (log): alınan bacak dakikanın tepesi, satılan dibi. s>0 BtcTurk pahalı, s<0 BtcTurk ucuz. (v1.1)"""
    if s > 0:   # aç: BtcTurk sat (l_b), Binance al (h_n); kapa: BtcTurk al (h_b), Binance sat (l_n)
        return (np.log(lb_a) - np.log(hn_a)) + (np.log(ln_k) - np.log(hb_k))
    # aç: BtcTurk al (h_b), Binance sat (l_n); kapa: BtcTurk sat (l_b), Binance al (h_n)
    return (np.log(ln_a) - np.log(hb_a)) + (np.log(lb_k) - np.log(hn_k))


def analiz(sembol, B, N):
    """B: BtcTurk, N: Binance (1 dk). Kurallar ön kayıtta."""
    j = B.join(N, lsuffix="_b", rsuffix="_n", how="inner")
    j = j[(j.v_b > 0) & (j.v_n > 0)]
    d = np.log(j.c_b) - np.log(j.c_n)
    dz = pd.Series(d.to_numpy(), index=pd.to_datetime(d.index, unit="s"))
    m = pd.Series(dz.rolling("1440min", min_periods=720, closed="left").median().to_numpy(), index=d.index)  # v1.1: önceki 1440 dakika, t hariç
    z = d - m
    sat = [f"## {sembol}: ortak işlemli dakika {len(j)}; d ort {d.mean():.5f} medyan {d.median():.5f}; |z| p50 {z.abs().median():.5f} "
           f"p99 {z.abs().quantile(.99):.5f} p999 {z.abs().quantile(.999):.5f}"]
    T = j.index.to_numpy(); konum = {t: i for i, t in enumerate(T)}
    orta_b = ((j.o_b + j.h_b + j.l_b + j.c_b) / 4).to_numpy(); orta_n = ((j.o_n + j.h_n + j.l_n + j.c_n) / 4).to_numpy()
    hb, lb, hn, ln_ = j.h_b.to_numpy(), j.l_b.to_numpy(), j.h_n.to_numpy(), j.l_n.to_numpy()
    kap_try = np.minimum(j.qv_b.to_numpy(), j.qv_n.to_numpy()) * KATILIM
    dd, zz, mm = d.to_numpy(), z.to_numpy(), m.to_numpy()

    def uygula(i):  # t+1..t+5 dakikada ilk ortak işlemli dakika
        for k in range(1, 6):
            hedef = T[i] + 60 * k
            if hedef in konum: return konum[hedef]
        return None

    olay_tum = []
    for e in E_IZGARA:
        i = 0; n = len(T); olay = []
        while i < n:
            if not np.isfinite(zz[i]) or abs(zz[i]) <= e: i += 1; continue
            s = np.sign(zz[i]); a = uygula(i)
            if a is None: i += 1; continue
            m0 = mm[i]; kap_i = None
            for q in range(a + 1, n):
                if T[q] - T[a] >= AZAMI_SURE * 60 or abs(dd[q] - m0) <= KAPAT: kap_i = q; break
            if kap_i is None: break
            k = uygula(kap_i)
            if k is None: i = kap_i + 1; continue
            dx_a = np.log(orta_b[a]) - np.log(orta_n[a]); dx_k = np.log(orta_b[k]) - np.log(orta_n[k])
            brut = s * (dx_a - dx_k)
            # kötümser: açılış ve kapanışta alınan bacak dakikanın tepesinden, satılan dibinden
            kot = kotumser(s, lb[a], hb[a], ln_[a], hn[a], lb[k], hb[k], ln_[k], hn[k])
            tek = s * dx_a - C_BIRINCIL / 2
            olay.append({"e": e, "t_tespit": T[i], "t_ac": T[a], "t_kapa": T[k], "yon": s, "z": zz[i], "brut": brut,
                         "net": brut - C_BIRINCIL, "net_dusuk": brut - C_DUSUK, "net_kotumser": kot - C_BIRINCIL,
                         "tek_yon_ust_sinir": tek, "sure_dk": (T[k] - T[a]) / 60,
                         "kap_try": min(kap_try[a], kap_try[k])})
            i = k + 1
        O_ = pd.DataFrame(olay)
        if O_.empty: sat.append(f"e {e}: olay 0"); continue
        O_["gun"] = pd.to_datetime(O_.t_ac, unit="s").dt.date; O_["ay"] = pd.to_datetime(O_.t_ac, unit="s").dt.strftime("%Y-%m")
        g = O_.groupby("gun").net.mean(); tg = g.mean() / (g.std(ddof=1) / np.sqrt(len(g))) if len(g) > 1 else np.nan
        ay = O_.groupby("ay").net.mean()
        tl = (O_.net.clip(lower=-1) * O_.kap_try).sum(); yil = (pd.Timestamp(SON) - pd.Timestamp(BAS)).days / 365.25
        aday = bool(tg > 3 and O_.net_kotumser.mean() > 0 and len(g) >= 30 and (ay > 0).mean() >= 0.6)
        sat.append(f"e {e}: olay {len(O_)}, gün {len(g)}, net ort {O_.net.mean():.5f} medyan {O_.net.median():.5f} pozitif {(O_.net > 0).mean():.3f}, "
                   f"gün-t {tg:.2f}; net_dusuk ort {O_.net_dusuk.mean():.5f}; kötümser ort {O_.net_kotumser.mean():.5f}; "
                   f"tek yön üst sınır ort {O_.tek_yon_ust_sinir.mean():.5f}; süre medyan {O_.sure_dk.median():.0f} dk; "
                   f"BtcTurk pahalı payı {(O_.yon > 0).mean():.2f}; kapasite-ağırlıklı TRY toplam {tl:,.0f} (yıllık {tl / yil:,.0f}); "
                   f"pozitif ay {(ay > 0).sum()}/{len(ay)}; ADAY {aday}")
        sat.append("   aylar: " + ", ".join(f"{k} {v:+.4f}" for k, v in ay.items()))
        olay_tum.append(O_)
    if olay_tum: pd.concat(olay_tum).to_parquet(f"{O}/olay_{sembol}.parquet", index=False)
    return sat


if os.environ.get("CAPRAZ_YEREL"):  # v1.1: veri çekmeden daldaki mumlarla yeniden hesap
    YK = os.environ["CAPRAZ_YEREL"]; ozet = [f"K-CAPRAZ-1 v1.1 (yerel yeniden hesap) {dt.datetime.utcnow():%FT%H:%MZ}"]
    for s_ in SEMBOLLER:
        B = pd.read_parquet(f"{YK}/mum_btcturk_{s_}.parquet"); N = pd.read_parquet(f"{YK}/mum_binance_{s_}.parquet")
        ayb = pd.to_datetime(B.index, unit="s").strftime("%Y-%m").value_counts()
        tam = (ayb >= 0.8 * 43200).reindex(AYLAR, fill_value=False)  # ön kayıt: kapsamı ≥ %80 olan aylar (v1.0 ile aynı kural)
        ozet.append(f"{s_}: BtcTurk 1 dk kapsamı ≥%80 olan ay {int(tam.sum())}/{len(AYLAR)}")
        keep = pd.to_datetime(B.index, unit="s").strftime("%Y-%m").isin(tam[tam].index)
        ozet += analiz(s_, B[keep], N)
    open(f"{O}/ozet_v1_1.txt", "w").write("\n".join(ozet)); print("\n".join(ozet)); raise SystemExit
ozet = [f"K-CAPRAZ-1 {dt.datetime.utcnow():%FT%H:%MZ}; keşif {BAS} – {SON}; C birincil {C_BIRINCIL}, düşük {C_DUSUK}"]
for s in SEMBOLLER:
    N = binance(s)
    B = btcturk(s, 1)
    if B is not None and N is not None:
        B.to_parquet(f"{O}/mum_btcturk_{s}.parquet"); N[["o", "h", "l", "c", "v", "qv"]].to_parquet(f"{O}/mum_binance_{s}.parquet")
        ayb = pd.to_datetime(B.index, unit="s").strftime("%Y-%m").value_counts()
        tam = (ayb >= 0.8 * 43200).reindex(AYLAR, fill_value=False)
        ozet.append(f"{s}: BtcTurk 1 dk kapsamı ≥%80 olan ay {int(tam.sum())}/{len(AYLAR)}")
        if tam.sum() >= 6:
            keep = pd.to_datetime(B.index, unit="s").strftime("%Y-%m").isin(tam[tam].index)
            ozet += analiz(s, B[keep], N)
        else:
            ozet.append(f"{s}: yedek kural — 1 dk kapsamı 6 aydan az; 60 dk çözünürlük yalnız betimleme için çekildi (ön kayıt)")
            B60 = btcturk(s, 60)
            if B60 is not None:
                N60 = N.copy(); N60.index = (N60.index // 3600) * 3600
                N60 = N60.groupby(level=0).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum"), qv=("qv", "sum"))
                j = B60.join(N60, lsuffix="_b", rsuffix="_n", how="inner"); dd = np.log(j.c_b) - np.log(j.c_n)
                ozet.append(f"{s} 60 dk betimleme: saat {len(j)}, d ort {dd.mean():.5f}, |d| p50 {dd.abs().median():.5f} p99 {dd.abs().quantile(.99):.5f}")
    else:
        ozet.append(f"{s}: veri eksik (BtcTurk {'var' if B is not None else 'yok'}, Binance {'var' if N is not None else 'yok'})")
    open(f"{O}/ozet.txt", "w").write("\n".join(ozet))
print("\n".join(ozet))

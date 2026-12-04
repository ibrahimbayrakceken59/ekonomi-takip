"""K-KISA-1 / T1 + L1 (ön kayıt: docs/on_kayit_kisa_2026_12.md). Keşif: 2024-01 – 2026-06. Kaynak: data.binance.vision 1 dk mumlar.
T1: BTCTRY ↔ BTCUSDT × USDTTRY üçgen sapması; tespit dakikası t kapanışlarıyla, uygulama t+1 dakikasının VWAP'larıyla.
L1: BTCUSDT vadeli 1 dk |r| ≥ %0,5 sonrası 10 altcoin spot'ta yetişme; giriş t+1 VWAP, çıkış t+1+k VWAP (k=1..5).
Çıktı: sonuc/kisa/{t1_olay,l1_olay}.parquet, ozet.txt"""
import io, os, time, zipfile, requests, numpy as np, pandas as pd

AYLAR = [f"{y}-{m:02d}" for y in (2024, 2025, 2026) for m in range(1, 13) if f"{y}-{m:02d}" <= "2026-06"]
K = "https://data.binance.vision/data"
ALT = ["ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT", "LTCUSDT", "DOTUSDT", "BCHUSDT"]
os.makedirs("sonuc/kisa", exist_ok=True)
log = []; S = requests.Session()


def mum(yol):
    for deneme in range(3):
        try:
            r = S.get(f"{K}/{yol}", timeout=120)
            if r.status_code == 404: log.append(f"yok {yol}"); return None
            r.raise_for_status()
            z = zipfile.ZipFile(io.BytesIO(r.content))
            d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 4, 5, 7])
            if not str(d.iloc[0, 0]).isdigit(): d = d.iloc[1:]
            d = d.astype(float); d.columns = ["t", "o", "c", "v", "qv"]
            t = d["t"].astype("int64").to_numpy(); d["t"] = np.where(t > 1e14, t // 1_000_000, t // 1000) // 60 * 60
            return d
        except Exception as e:
            if deneme == 2: log.append(f"hata {yol}: {str(e)[:100]}")
            time.sleep(3)
    return None


def seri(pazar, sembol):
    p = [mum(f"{pazar}/monthly/klines/{sembol}/1m/{sembol}-1m-{a}.zip") for a in AYLAR]
    p = [x for x in p if x is not None]
    if not p: return None
    d = pd.concat(p).drop_duplicates("t").set_index("t").sort_index()
    d["vwap"] = np.where(d["v"] > 0, d["qv"] / d["v"].where(d["v"] > 0), np.nan)
    log.append(f"{pazar} {sembol}: {len(d)} dk, {len(p)} ay"); print(log[-1], flush=True)
    return d


# ---------- T1 ----------
a, b, c = seri("spot", "BTCTRY"), seri("spot", "BTCUSDT"), seri("spot", "USDTTRY")
ozet = []
if a is not None and b is not None and c is not None:
    j = a.join(b, rsuffix="_b", how="inner").join(c, rsuffix="_c", how="inner")
    j.columns = [x if x.endswith(("_b", "_c")) else x + "_a" for x in j.columns]
    d = np.log(j["c_a"]) - np.log(j["c_b"]) - np.log(j["c_c"])
    ileri = j.reindex(j.index + 60); ileri.index = j.index  # t+1 dakikası
    dv = np.log(ileri["vwap_a"]) - np.log(ileri["vwap_b"]) - np.log(ileri["vwap_c"])
    MAL = 0.003 + 0.0006
    ozet.append(f"T1: {len(j)} ortak dakika; d medyan {d.median():.5f}, |d| p50 {d.abs().median():.5f} p99 {d.abs().quantile(.99):.5f} p999 {d.abs().quantile(.999):.5f}")
    for esik in (0.0036, 0.005, 0.01):
        o = (d.abs() > esik) & dv.notna()
        kar = np.sign(d[o]) * dv[o] - MAL
        kap = pd.concat([ileri["qv_a"][o], ileri["qv_b"][o] * ileri["c_c"][o], ileri["qv_c"][o]], axis=1).min(axis=1) * 0.1  # TRY, %10 katılım
        ozet.append(f"T1 eşik {esik}: olay {o.sum()}, gün {pd.Series(pd.to_datetime(d[o].index, unit='s').date).nunique()}, "
                    f"t+1 VWAP kâr ort {kar.mean():.5f} medyan {kar.median():.5f} pozitif oranı {(kar > 0).mean():.3f}, "
                    f"toplam kapasite-ağırlıklı kâr TRY {(kar.clip(lower=-1) * kap).sum():,.0f}")
        if esik == 0.0036:
            pd.DataFrame({"t": d[o].index, "d": d[o].values, "dv1": dv[o].values, "kar": kar.values, "kap_try": kap.values}).to_parquet("sonuc/kisa/t1_olay.parquet", index=False)
    # sapma kalıcılığı: d_t ile d_{t+1}, d_{t+5} korelasyonu
    for k in (1, 5, 30):
        ozet.append(f"T1 d özkorelasyon lag {k} dk: {d.autocorr(k):.3f}")

# ---------- L1 ----------
p = seri("futures/um", "BTCUSDT")
if p is not None:
    r = np.log(p["c"]).diff()
    olay = r[(r.abs() >= 0.005)].dropna()
    ozet.append(f"L1: BTC vadeli |r|≥%0,5 dakika sayısı {len(olay)}")
    L = []
    for s in ALT:
        x = seri("spot", s)
        if x is None: continue
        vw = x["vwap"]
        for k in range(1, 6):
            giris = vw.reindex(olay.index + 60); cikis = vw.reindex(olay.index + 60 * (1 + k))
            g = np.log(cikis.values / giris.values) * np.sign(olay.values)
            L.append(pd.DataFrame({"t": olay.index, "sembol": s, "k": k, "r_btc": olay.values, "getiri": g}))
        # aynı dakikada alt ne kadar hareket etmiş (yayılımın ne kadarı zaten olmuş)
        ayni = np.log(x["c"]).diff().reindex(olay.index) * np.sign(olay.values)
        ozet.append(f"L1 {s}: olay dakikasında aynı yön hareket ort {ayni.mean():.5f}")
    if L:
        L = pd.concat(L).dropna(); L["net"] = L["getiri"] - 0.0024
        L.to_parquet("sonuc/kisa/l1_olay.parquet", index=False)
        for k, g in L.groupby("k"):
            ol = g.groupby("t")["getiri"].mean()
            ozet.append(f"L1 k={k}: brüt ort {g['getiri'].mean():.5f}, net ort {g['net'].mean():.5f}, olay-kümeli t {ol.mean() / (ol.std() / np.sqrt(len(ol))):.2f}, n olay {len(ol)}")

open("sonuc/kisa/ozet.txt", "w").write("\n".join(ozet + ["", "LOG"] + log))
print("\n".join(ozet))

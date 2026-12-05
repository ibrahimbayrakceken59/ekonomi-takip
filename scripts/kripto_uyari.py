"""DENEYSEL kripto piyasa uyarısı (5 Aralık 2026). DOĞRULANMIŞ İŞLEM SİNYALİ DEĞİLDİR; AL/SAT tavsiyesi değildir.
Amaç: canlı izleme olmadığı için büyük hareketleri tamamen kaçırmamak ve K-REJİM-1 koşul modelini ileri dönemde kayıt altına almak.
Veri: data-api.binance.vision (Binance herkese açık spot piyasa verisi). Model: config/rejim_model.json (perp verisiyle eğitildi;
canlıda spot vekilleriyle çalışır → ek belirsizlik). Fonlama canlı alınamazsa eğitim ortalaması kullanılır.
Her 4 saatte bir, son TAMAMLANMIŞ 4 s mumuna bakar. Defter: data/kripto_uyari/defter.csv (tespit anı fiyatı; sonuç sonra ölçülür)."""
import json, os, time, datetime as dt, numpy as np, pandas as pd, requests
from ekotakip import bildirim

SEMBOL = ["BTC", "ETH", "BNB", "SOL", "XRP", "DOGE", "ADA", "AVAX", "LINK", "LTC", "DOT", "TRX", "BCH", "NEAR", "APT", "ARB", "OP", "SUI", "FIL", "ATOM"]
BN = "https://data-api.binance.vision/api/v3"
KL = "data/kripto_uyari"; os.makedirs(KL, exist_ok=True)
M = json.load(open("config/rejim_model.json"))
S = requests.Session()


def mum(sembol, aralik, limit):
    for d in range(3):
        try:
            r = S.get(f"{BN}/klines", params={"symbol": sembol + "USDT", "interval": aralik, "limit": limit}, timeout=20)
            if r.status_code == 200:
                x = pd.DataFrame(r.json()).iloc[:, :11].astype(float)
                x.columns = ["t", "o", "h", "l", "c", "v", "tc", "qv", "n", "bv", "bqv"]
                x["t"] = (x.t // 1000).astype(int)
                return x[x.tc / 1000 < time.time()].set_index("t")  # yalnız tamamlanmış mumlar
        except Exception:
            pass
        time.sleep(2)
    return None


def fonlama(sembol):
    try:
        r = S.get("https://fapi.binance.com/fapi/v1/fundingRate", params={"symbol": sembol + "USDT", "limit": 9}, timeout=10)
        if r.status_code == 200 and r.json(): return float(np.mean([float(x["fundingRate"]) for x in r.json()]))
    except Exception:
        pass
    return None


def ema(x, n): return x.ewm(span=n, adjust=False).mean()


def atr(g, n=14):
    pc = g.c.shift(1); tr = np.maximum(g.h - g.l, np.maximum((g.h - pc).abs(), (g.l - pc).abs()))
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def isaret(g4):
    c, h, l = g4.c, g4.h, g4.l; s = {}
    for N, ad in ((20, "D20"), (55, "D55")):
        s[ad] = 1 if c.iloc[-1] > h.iloc[-N - 1:-1].max() else (-1 if c.iloc[-1] < l.iloc[-N - 1:-1].min() else 0)
    a, b = ema(c, 12), ema(c, 48)
    s["EMAX"] = 1 if (a.iloc[-1] > b.iloc[-1] and a.iloc[-2] <= b.iloc[-2]) else (-1 if (a.iloc[-1] < b.iloc[-1] and a.iloc[-2] >= b.iloc[-2]) else 0)
    e20, e50 = ema(c, 20), ema(c, 50)
    if e20.iloc[-1] > e50.iloc[-1] and c.iloc[-1] > e50.iloc[-1] and l.iloc[-1] <= e20.iloc[-1] and c.iloc[-1] > e20.iloc[-1]: s["PB"] = 1
    elif e20.iloc[-1] < e50.iloc[-1] and c.iloc[-1] < e50.iloc[-1] and h.iloc[-1] >= e20.iloc[-1] and c.iloc[-1] < e20.iloc[-1]: s["PB"] = -1
    else: s["PB"] = 0
    return s


btc1 = mum("BTC", "1h", 1000)
btc30 = btc1.c.iloc[-1] / btc1.c.iloc[-721] - 1 if btc1 is not None and len(btc1) > 721 else np.nan
kayit, mesaj = [], []
for s in SEMBOL:
    g1, g4 = mum(s, "1h", 1000), mum(s, "4h", 1000)
    if g1 is None or g4 is None or len(g1) < 730 or len(g4) < 120: continue
    lr = np.log(g1.c).diff(); lr4 = np.log(g4.c).diff()
    v30 = lr.iloc[-720:].std(); v7 = lr.iloc[-168:].std()
    v30_4 = lr4.rolling(180).std()  # 30 g ≈ 180 adet 4 s
    oz_ortak = {
        "oyn_yuzdelik": float((v30_4.dropna() <= v30_4.iloc[-1]).mean()),  # ~166 günlük pencere (canlı vekil; eğitimde 1 yıl)
        "oyn_degisim": float(v7 / v30),
        "trend_verim": float(abs(np.log(g1.c.iloc[-1] / g1.c.iloc[-721])) / lr.iloc[-720:].abs().sum()),
        "hacim24": float(g1.v.iloc[-24:].sum() / (g1.v.iloc[-720:].sum() / 30)),
        "likidite": float(((lr.abs() / g1.qv.replace(0, np.nan)).rolling(24).mean().iloc[-1]) /
                          (lr.abs() / g1.qv.replace(0, np.nan)).rolling(24).mean().median()),  # ~41 günlük medyana oran (eğitimde 90 g)
    }
    alici = float(g1.bv.iloc[-24:].sum() / g1.v.iloc[-24:].sum() - 0.5); r24 = float(g1.c.iloc[-1] / g1.c.iloc[-25] - 1)
    fon = fonlama(s)
    fiyat = float(g1.c.iloc[-1]); t4 = int(g4.index[-1] + 4 * 3600)
    sig = isaret(g4)
    a4 = float(atr(g4).iloc[-1]); r4 = float(g4.c.iloc[-1] / g4.o.iloc[-1] - 1)
    adaylar = [(f"{k}-4s-A-TR", d) for k, d in sig.items() if d != 0]
    if abs(r24) >= 0.05: adaylar.append(("TEPKI-24s", -int(np.sign(r24))))
    for ad, yon in adaylar:
        m = M["aday"][ad]
        x = {**oz_ortak, "btc30_y": btc30 * yon, "fon3g_y": (fon * yon) if fon is not None else None, "alici24_y": alici * yon, "r24_y": r24 * yon}
        z = [0.0 if x[k] is None or not np.isfinite(x[k]) else (x[k] - mu) / sd for k, mu, sd in zip(M["ozellikler"], m["mu"], m["sd"])]
        skor = float(m["b"][0] + np.dot(m["b"][1:], z))
        kayit.append({"zaman_utc": dt.datetime.fromtimestamp(t4, dt.timezone.utc).strftime("%Y-%m-%d %H:%M"), "sembol": s, "aday": ad,
                      "yon": yon, "fiyat": fiyat, "stop_atr2": fiyat - yon * 2 * a4, "skor": round(skor, 4), "r24": round(r24, 4),
                      "fonlama_canli": fon is not None, "gonderildi": False})
    # büyük hareket bilgisi (yalnız BTC/ETH, yönsüz)
    if s in ("BTC", "ETH") and (abs(r24) >= 0.05 or abs(r4) >= 2.5 * a4 / g4.c.iloc[-1]):
        mesaj.append(f"• {s}: son 24 s %{r24*100:+.1f}, son 4 s %{r4*100:+.1f} (fiyat {fiyat:,.0f}); hacim 24 s/ort {oz_ortak['hacim24']:.1f}×")

D = pd.DataFrame(kayit)
yol = f"{KL}/defter.csv"
eski = pd.read_csv(yol) if os.path.exists(yol) else pd.DataFrame()
if len(D):
    if len(eski):  # aynı 4 s mumu tekrar işlenmesin
        anahtar = set(zip(eski.zaman_utc, eski.sembol, eski.aday))
        D = D[[(a, b, c) not in anahtar for a, b, c in zip(D.zaman_utc, D.sembol, D.aday)]]
    olumlu = D[D.skor > 0]
    for _, r in olumlu.iterrows():
        g = M["aday"][r.aday]["gecmis"]
        mesaj.append(f"• {r.sembol} {r.aday} {'LONG' if r.yon > 0 else 'SHORT'} yönlü koşul: fiyat {r.fiyat:,.4g}, oynaklık stopu {r.stop_atr2:,.4g}, "
                     f"model skoru {r.skor:+.2f} R. Geçmişte (2023-07–2026-11, yarı örneklem dışı) model olumlu dediğinde ort. {g['secilen_R']:+.2f} R, "
                     f"isabet %{g['secilen_isabet']*100:.0f}; olumsuz dediğinde {g['atlanan_R']:+.2f} R.")
    D.loc[D.skor > 0, "gonderildi"] = bool(mesaj)
    pd.concat([eski, D], ignore_index=True).to_csv(yol, index=False)
if mesaj and not os.environ.get("KRIPTO_UYARI_V1_SESSIZ"):  # 5 Ara: v2 devreye girdi; v1 defteri aynen sürer, yalnız mesajı kapalı
    bildirim.gonder("🧪 DENEYSEL piyasa uyarısı — doğrulanmış işlem sinyali DEĞİL, AL/SAT tavsiyesi değil.\n"
                    "Model ileri dönemde sınanıyor (K-REJİM-1); geçmiş sonuçlar yarı örneklem dışıdır.\n\n" + "\n".join(mesaj[:15]))
print(f"{len(D)} yeni kayıt, {len(mesaj)} mesaj satırı")

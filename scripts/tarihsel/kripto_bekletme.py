"""Kripto keşif verisi (4 Aralık 2026). BEKLETME DÖNEMİ 2026-07 – 2026-11 (yalnız ön kayıt + sicil commit edildikten sonra çalıştırılır).
2026-07 sonrası (bekletme/doğrulama dönemi) bu betikle ÇEKİLMEZ (D-veri-korlugu): ön kayıt + sicil commit'inden sonra ayrı betikle.
Kaynak: data.binance.vision (Binance herkese açık toplu arşiv; ücretsiz, anahtarsız).
Çıktı: sonuc/kripto_bekletme/{funding,perp_1h,spot_1h}.parquet, log.txt
Semboller önceden sabit (uzun geçmişli 20 USDT-M vadeli sözleşme); eksik olan loglanır, yerine başka sembol konmaz."""
import io, os, zipfile, time, requests, pandas as pd

SEMBOL = ["BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT", "LTCUSDT",
          "DOTUSDT", "TRXUSDT", "BCHUSDT", "NEARUSDT", "APTUSDT", "ARBUSDT", "OPUSDT", "SUIUSDT", "FILUSDT", "ATOMUSDT"]
AYLAR = [f"{y}-{m:02d}" for y in range(2022, 2027) for m in range(1, 13) if "2026-07" <= f"{y}-{m:02d}" <= "2026-11"]
K = "https://data.binance.vision/data"
KL = ["acilis_zamani", "acilis", "yuksek", "dusuk", "kapanis", "hacim", "kapanis_zamani", "quote_hacim", "islem_sayisi",
      "alici_hacim", "alici_quote_hacim", "yoksay"]
os.makedirs("sonuc/kripto_bekletme", exist_ok=True)
log = []
S = requests.Session()


def zip_csv(url, kolon=None):
    for deneme in range(3):
        try:
            r = S.get(url, timeout=60)
            if r.status_code == 404: return None
            r.raise_for_status()
            z = zipfile.ZipFile(io.BytesIO(r.content)); ham = z.read(z.namelist()[0]).decode()
            ilk = ham.split("\n", 1)[0]
            bas = 0 if (kolon is None or not ilk[:1].isdigit()) else None
            return pd.read_csv(io.StringIO(ham), header=bas, names=None if bas == 0 else kolon)
        except Exception as e:
            if deneme == 2: log.append(f"hata {url}: {str(e)[:100]}")
            time.sleep(2)
    return None


fund, perp, spot = [], [], []
for s in SEMBOL:
    nf = np_ = ns = 0
    for a in AYLAR:
        f = zip_csv(f"{K}/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{a}.zip")
        if f is not None: f["sembol"] = s; fund.append(f); nf += 1
        p = zip_csv(f"{K}/futures/um/monthly/klines/{s}/1h/{s}-1h-{a}.zip", KL)
        if p is not None: p.columns = KL[:len(p.columns)]; p["sembol"] = s; perp.append(p); np_ += 1
        q = zip_csv(f"{K}/spot/monthly/klines/{s}/1h/{s}-1h-{a}.zip", KL)
        if q is not None: q.columns = KL[:len(q.columns)]; q["sembol"] = s; spot.append(q); ns += 1
    log.append(f"{s}: funding {nf} ay, perp {np_} ay, spot {ns} ay")
    print(log[-1], flush=True)


def kaydet(L, ad):
    if not L: log.append(f"{ad}: veri yok"); return
    d = pd.concat(L, ignore_index=True)
    if "yoksay" in d: d = d.drop(columns=["yoksay"])
    d.to_parquet(f"sonuc/kripto_bekletme/{ad}.parquet", index=False); log.append(f"{ad}: {len(d)} satır")


kaydet(fund, "funding"); kaydet(perp, "perp_1h"); kaydet(spot, "spot_1h")
open("sonuc/kripto_bekletme/log.txt", "w").write("\n".join(log))
print("\n".join(log[-5:]))

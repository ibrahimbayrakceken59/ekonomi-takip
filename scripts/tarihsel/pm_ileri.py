"""K-KISA-1 P-İLERİ: gerçekleştirilebilirlik kaydı (ileri dönem, canlı). ~45 dk boyunca her ~2 sn:
Polymarket CLOB defteri (en iyi alış/satış + miktar, Up ve Down) ve Binance spot fiyatı (data-api.binance.vision).
Pencere başında K (Binance 1 sn açılışı) ve σ (son 60 dk 1 dk getirilerinden saniyeye ölçekli). Sonunda gamma'dan çözüm.
Gerçek işlem YOK; yalnız okuma. Çıktı: sonuc/pmi/<başlangıç>/{defter.parquet,pazar.parquet,log.txt}"""
import json, os, time, datetime as dt, numpy as np, pandas as pd, requests

SURE = int(os.environ.get("PMI_SURE", 2700))
PAZAR = [("btc", "5m", 300), ("btc", "15m", 900), ("eth", "15m", 900), ("sol", "15m", 900), ("xrp", "15m", 900)]
SEM = {"btc": "BTCUSDT", "eth": "ETHUSDT", "sol": "SOLUSDT", "xrp": "XRPUSDT"}
BN = "https://data-api.binance.vision/api/v3"
basla = int(time.time())
KL = f"sonuc/pmi/{dt.datetime.fromtimestamp(basla, dt.timezone.utc):%Y%m%dT%H%M}"
os.makedirs(KL, exist_ok=True)
S = requests.Session(); S.headers["User-Agent"] = "ekonomi-takip-arastirma/1.0"
log, kayit, pazarlar = [], [], {}


def get(url, **p):
    try:
        r = S.get(url, params=p, timeout=10)
        if r.status_code != 200: log.append(f"{r.status_code} {url} {str(p)[:80]}"); return None
        return r.json()
    except Exception as e:
        log.append(f"hata {url}: {str(e)[:80]}"); return None


def pazar_bilgi(v, h, W, T0):
    a = (v, h, T0)
    if a in pazarlar: return pazarlar[a]
    ev = get("https://gamma-api.polymarket.com/events", slug=f"{v}-updown-{h}-{T0}")
    if not ev: return None
    m = ev[0]["markets"][0]; tok = json.loads(m["clobTokenIds"])
    k = get(f"{BN}/klines", symbol=SEM[v], interval="1s", startTime=T0 * 1000, limit=1)
    km = get(f"{BN}/klines", symbol=SEM[v], interval="1m", endTime=T0 * 1000 - 1, limit=60)
    if not k or not km: return None
    c = np.array([float(x[4]) for x in km]); sig = np.std(np.diff(np.log(c))) / np.sqrt(60)
    fs = m.get("feeSchedule") or {}
    b = {"v": v, "h": h, "W": W, "T0": T0, "cid": m["conditionId"], "tok": tok, "K": float(k[0][1]), "sigma": sig,
         "rate": fs.get("rate"), "us": fs.get("exponent"), "slug": f"{v}-updown-{h}-{T0}"}
    pazarlar[a] = b; return b


def en_iyi(book):
    if not book: return (np.nan,) * 4
    a = sorted(((float(x["price"]), float(x["size"])) for x in book.get("asks", [])))
    b = sorted(((float(x["price"]), float(x["size"])) for x in book.get("bids", [])), reverse=True)
    return (a[0][0] if a else np.nan, a[0][1] if a else np.nan, b[0][0] if b else np.nan, b[0][1] if b else np.nan)


while time.time() - basla < SURE:
    t = time.time(); now = int(t)
    fiyat = get(f"{BN}/ticker/price", symbols=json.dumps(list(SEM.values()), separators=(",", ":")))
    if not fiyat: time.sleep(2); continue
    spot = {x["symbol"]: float(x["price"]) for x in fiyat}; t_spot = time.time()
    for v, h, W in PAZAR:
        T0 = now // W * W
        if now - T0 < 2: continue
        b = pazar_bilgi(v, h, W, T0)
        if not b: continue
        r = []
        for i in (0, 1):
            r += en_iyi(get("https://clob.polymarket.com/book", token_id=b["tok"][i]))
        kayit.append((t_spot, time.time(), v, h, T0, spot[SEM[v]], *r))
    time.sleep(max(0, 2 - (time.time() - t)))

# çözüm: son pencerelerin bitmesini bekle
son_bitis = max(b["T0"] + b["W"] for b in pazarlar.values())
time.sleep(max(0, min(600, son_bitis + 120 - time.time())))
P = []
for b in pazarlar.values():
    ev = get("https://gamma-api.polymarket.com/events", slug=b["slug"])
    op = json.loads(ev[0]["markets"][0].get("outcomePrices") or "[]") if ev else []
    P.append({k: b[k] for k in ["v", "h", "W", "T0", "K", "sigma", "rate", "us", "slug"]} |
             {"up_kazandi": int(op[0] == "1") if sorted(op) == ["0", "1"] else -1})
pd.DataFrame(P).to_parquet(f"{KL}/pazar.parquet", index=False)
pd.DataFrame(kayit, columns=["t_spot", "t_defter", "v", "h", "T0", "S", "up_ask", "up_ask_n", "up_bid", "up_bid_n",
                             "dn_ask", "dn_ask_n", "dn_bid", "dn_bid_n"]).to_parquet(f"{KL}/defter.parquet", index=False)
log.insert(0, f"anlık görüntü {len(kayit)}, pazar {len(P)}, çözülen {sum(p['up_kazandi'] >= 0 for p in P)}")
open(f"{KL}/log.txt", "w").write("\n".join(log[:500]))
print(log[0])

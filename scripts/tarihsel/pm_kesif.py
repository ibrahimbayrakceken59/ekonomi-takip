"""K-KISA-1 / P: Polymarket kısa vadeli kripto Up/Down pazarları + Binance 1 sn spot — KEŞİF verisi (≤ 2026-06).
Ön kayıt: docs/on_kayit_kisa_2026_12.md. Gün kuralı sabit: Şubat–Haziran 2026, her ayın 10'u ve 24'ü.
Çıktı: sonuc/pm/islem_<varlik>_<vade>.parquet (taker işlemleri + işlem anındaki spot özellikleri), pazar.parquet, log.txt
Bekletme dönemi (2026-07+) bu betikle ÇEKİLMEZ."""
import io, json, os, time, zipfile, datetime as dt, threading
from concurrent.futures import ThreadPoolExecutor
import numpy as np, pandas as pd, requests

GUNLER = [dt.date(2026, a, g) for a in range(2, 7) for g in (10, 24)]
assert max(GUNLER) <= dt.date(2026, 6, 30)
if os.environ.get("PM_GUNLER"):  # yalnız bekletme betiği (pm_bekletme_*.py) ayarlar; ön kayıt P1-H commit'inden sonra
    GUNLER = [dt.date.fromisoformat(x) for x in os.environ["PM_GUNLER"].split(",")]
CIKTI = os.environ.get("PM_CIKTI", "sonuc/pm")
PAZAR = [("btc", "15m", 900), ("eth", "15m", 900), ("sol", "15m", 900), ("xrp", "15m", 900), ("btc", "5m", 300)]
SEMBOL = {"btc": "BTCUSDT", "eth": "ETHUSDT", "sol": "SOLUSDT", "xrp": "XRPUSDT"}
os.makedirs(CIKTI, exist_ok=True)
log = []
yerel = threading.local()


def oturum():
    if not hasattr(yerel, "s"):
        yerel.s = requests.Session(); yerel.s.headers["User-Agent"] = "ekonomi-takip-arastirma/1.0"
    return yerel.s


def getj(url, params):
    for deneme in range(6):
        try:
            r = oturum().get(url, params=params, timeout=30)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 ** deneme); continue
            r.raise_for_status(); return r.json()
        except Exception as e:
            if deneme == 5: log.append(f"hata {url} {params}: {str(e)[:120]}")
            time.sleep(1 + deneme)
    return None


def pazar_isle(arg):
    v, h, T0 = arg
    slug = f"{v}-updown-{h}-{T0}"
    ev = getj("https://gamma-api.polymarket.com/events", {"slug": slug})
    if not ev: return None, []
    try:
        m = ev[0]["markets"][0]
        op = json.loads(m.get("outcomePrices") or "[]")
        if len(op) != 2 or sorted(op) != ["0", "1"]: return {"slug": slug, "durum": "cozulmemis"}, []
        fs = m.get("feeSchedule") or {}
        bilgi = {"slug": slug, "varlik": v, "vade": h, "T0": T0, "up_kazandi": int(op[0] == "1"), "cid": m["conditionId"],
                 "ucret_rate": fs.get("rate"), "ucret_us": fs.get("exponent"), "ucret_acik": m.get("feesEnabled"),
                 "hacim": m.get("volumeNum") or m.get("volume"), "durum": "ok"}
    except Exception as e:
        return {"slug": slug, "durum": f"ayrisma {str(e)[:60]}"}, []
    satir, cur, sayfa = [], None, 0
    while sayfa < 60:
        p = {"condition": bilgi["cid"], "limit": 1000}
        if cur: p["cursor"] = cur
        j = getj("https://data-api.polymarket.com/v2/trades", p)
        if not j: break
        for t in j.get("data", []):
            satir.append((T0, int(t["timestamp"]), t["side"][0], int(t["outcome_index"]), float(t["price"]), float(t["size"])))
        cur = (j.get("pagination") or {}).get("next_cursor"); sayfa += 1
        if not cur or not j.get("data"): break
    bilgi["islem_sayisi"] = len(satir); bilgi["sayfa"] = sayfa
    return bilgi, satir


def binance_1s(sembol, gun):
    u = f"https://data.binance.vision/data/spot/daily/klines/{sembol}/1s/{sembol}-1s-{gun}.zip"
    for deneme in range(3):
        try:
            r = requests.get(u, timeout=120)
            if r.status_code == 404: log.append(f"yok {u}"); return None
            r.raise_for_status()
            z = zipfile.ZipFile(io.BytesIO(r.content))
            d = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 1, 4])
            if not str(d.iloc[0, 0]).isdigit(): d = d.iloc[1:].astype(float)
            d.columns = ["t", "o", "c"]
            t = d["t"].astype("int64").to_numpy()
            t = np.where(t > 1e14, t // 1_000_000, t // 1000)
            return pd.DataFrame({"s": t, "o": d["o"].astype(float).to_numpy(), "c": d["c"].astype(float).to_numpy()})
        except Exception as e:
            if deneme == 2: log.append(f"hata {u}: {str(e)[:100]}")
            time.sleep(3)
    return None


pazar_kayit = []
for v in SEMBOL:
    for gun in GUNLER:
        gun_s = int(dt.datetime(gun.year, gun.month, gun.day, tzinfo=dt.timezone.utc).timestamp())
        parca = [binance_1s(SEMBOL[v], gun - dt.timedelta(days=1)), binance_1s(SEMBOL[v], gun)]
        parca = [p for p in parca if p is not None]
        if not parca: continue
        b = pd.concat(parca).drop_duplicates("s").set_index("s").sort_index()
        taban = gun_s - 86400
        tam = b.reindex(np.arange(taban, gun_s + 86400)).ffill()
        C = tam["c"].to_numpy(); O = tam["o"].to_numpy()
        lr = np.diff(np.log(C), prepend=np.nan)
        for (vv, h, W) in PAZAR:
            if vv != v: continue
            isler = [(v, h, gun_s + k * W) for k in range(86400 // W)]
            with ThreadPoolExecutor(12) as ex:
                sonuc = list(ex.map(pazar_isle, isler))
            kayit = []
            for bilgi, satir in sonuc:
                if bilgi is None: continue
                pazar_kayit.append(bilgi)
                if bilgi.get("durum") != "ok" or not satir: continue
                T0 = bilgi["T0"]; i0 = T0 - taban
                K = O[i0]
                sig = np.nanstd(lr[max(1, i0 - 3600):i0])
                S_son = C[i0 + W - 1] if i0 + W - 1 < len(C) else np.nan
                for (T0_, ts, sd, oi, pr, sz) in satir:
                    i = ts - taban
                    if i - 2 < 0 or i >= len(C): continue
                    kayit.append((T0, ts, sd, oi, pr, sz, bilgi["up_kazandi"], K, C[i - 2], C[i - 1], sig,
                                  int(S_son >= K) if S_son == S_son else -1, bilgi["ucret_rate"], bilgi["ucret_us"]))
            if kayit:
                d = pd.DataFrame(kayit, columns=["T0", "ts", "taraf", "oi", "fiyat", "pay", "up_kazandi", "K", "S1", "S0",
                                                 "sigma", "binance_up", "ucret_rate", "ucret_us"])
                d["gun"] = str(gun)
                yol = f"{CIKTI}/islem_{v}_{h}_{gun}.parquet"
                d.to_parquet(yol, index=False, compression="zstd")
            n_ok = sum(1 for b_, _ in sonuc if b_ and b_.get("durum") == "ok")
            log.append(f"{v} {h} {gun}: pazar {n_ok}/{len(isler)}, işlem {len(kayit)}")
            print(log[-1], flush=True)

pd.DataFrame(pazar_kayit).to_parquet(f"{CIKTI}/pazar.parquet", index=False)
open(f"{CIKTI}/log.txt", "w").write("\n".join(log))
print("\n".join(log[-10:]))

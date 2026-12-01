"""Test A ve B (ön kayıt: docs/on_kayit_tarihsel_2026_12.md). Ölçütler ön kayıttakiyle birebir; değiştirilmez."""
import io, os, zipfile, json, time, pathlib, datetime as dt
import numpy as np, pandas as pd, requests
from lxml import etree

S = pathlib.Path("sonuc"); S.mkdir(exist_ok=True)
H = {"User-Agent": "EkonomiTakip/1.0 (arastirma)"}
YILLAR = range(2014, 2026)
RNG = np.random.default_rng(20261201)
BOOT, BLOK = 2000, 8
log = []

def get(u, **kw):
    for k in range(4):
        try:
            r = requests.get(u, headers=H, timeout=300, **kw)
            if r.ok: return r
        except requests.RequestException: pass
        time.sleep(10 * (k + 1))
    raise RuntimeError(f"indirilemedi: {u}")

# ---------------- Veri ----------------
def fr_gunluk():
    f = S / "fr_gazole_gunluk.csv"
    if f.exists(): return pd.read_csv(f, parse_dates=["tarih"]).set_index("tarih")["fiyat"]
    son = {}  # istasyon -> son fiyat (yıllar arası taşınır)
    kayit = []
    for y in YILLAR:
        z = zipfile.ZipFile(io.BytesIO(get(f"https://donnees.roulez-eco.fr/opendata/annee/{y}").content))
        gun = {}  # (istasyon, tarih) -> fiyat (günün son güncellemesi)
        with z.open(z.infolist()[0]) as fh:
            pdv = None
            for ev, el in etree.iterparse(fh, events=("start", "end"), tag=("pdv", "prix")):
                if el.tag == "pdv":
                    if ev == "start": pdv = el.get("id")
                    else: el.clear()
                elif ev == "end":
                    if el.get("nom") == "Gazole" and el.get("maj") and el.get("valeur"):
                        try:
                            v = float(el.get("valeur"))
                            if v > 10: v /= 1000.0  # eski yıllarda milli-euro
                            if 0.5 < v < 3.5: gun[(pdv, el.get("maj")[:10])] = v
                        except ValueError: pass
                    el.clear()
        df = pd.DataFrame([(k[0], k[1], v) for k, v in gun.items()], columns=["ist", "tarih", "fiyat"])
        df["tarih"] = pd.to_datetime(df["tarih"], errors="coerce"); df = df.dropna()
        df = df[df["tarih"].dt.year == y]
        piv = df.pivot_table(index="tarih", columns="ist", values="fiyat", aggfunc="last")
        idx = pd.date_range(f"{y}-01-01", f"{y}-12-31")
        piv = piv.reindex(idx)
        for ist, v in son.items():
            if ist in piv.columns and pd.isna(piv.iloc[0][ist]): piv.loc[idx[0], ist] = v
        piv = piv.ffill(limit=10)
        for ist in piv.columns:
            s = piv[ist].dropna()
            if len(s): son[ist] = s.iloc[-1]
        med = piv.median(axis=1); n = piv.notna().sum(axis=1)
        kayit.append(pd.DataFrame({"tarih": idx, "fiyat": med.values, "istasyon": n.values}))
        log.append(f"FR {y}: {len(df):,} gün-istasyon kaydı, ort. {n.mean():.0f} istasyon/gün")
    out = pd.concat(kayit); out.to_csv(f, index=False)
    return out.set_index("tarih")["fiyat"]

def wa_gunluk():
    f = S / "wa_ulp_gunluk.csv"
    if f.exists(): return pd.read_csv(f, parse_dates=["tarih"]).set_index("tarih")["fiyat"]
    parcalar = []
    for y in YILLAR:
        for m in range(1, 13):
            r = get(f"https://warsydprdstafuelwatch.blob.core.windows.net/historical-reports/FuelWatchRetail-{m:02d}-{y}.csv")
            d = pd.read_csv(io.BytesIO(r.content), usecols=["PUBLISH_DATE", "PRODUCT_DESCRIPTION", "PRODUCT_PRICE", "REGION_DESCRIPTION"])
            d = d[(d["PRODUCT_DESCRIPTION"] == "ULP") & (d["REGION_DESCRIPTION"] == "Metro")]
            d["tarih"] = pd.to_datetime(d["PUBLISH_DATE"], format="%d/%m/%Y", errors="coerce")
            parcalar.append(d.groupby("tarih")["PRODUCT_PRICE"].agg(["median", "count"]).reset_index())
        log.append(f"WA {y}: tamam")
    out = pd.concat(parcalar).rename(columns={"median": "fiyat", "count": "istasyon"})
    out["fiyat"] = out["fiyat"] / 100.0  # sent -> AUD
    out.to_csv(f, index=False)
    return out.set_index("tarih")["fiyat"]

def fred(seri):
    r = get("https://api.stlouisfed.org/fred/series/observations",
            params={"series_id": seri, "api_key": os.environ["FRED_API_KEY"], "file_type": "json", "observation_start": "2013-10-01"})
    o = pd.DataFrame(r.json()["observations"])
    o["value"] = pd.to_numeric(o["value"], errors="coerce")
    return o.set_index(pd.to_datetime(o["date"]))["value"].dropna()

brent = fred("DCOILBRENTEU"); usd_eur = fred("DEXUSEU"); usd_aud = fred("DEXUSAL")  # USD per EUR, USD per AUD
LITRE = 158.987
maliyet = {
    "FR": (brent / usd_eur.reindex(brent.index).ffill() / LITRE).dropna(),
    "WA": (brent / usd_aud.reindex(brent.index).ffill() / LITRE).dropna(),
}
pompa = {"FR": fr_gunluk(), "WA": wa_gunluk()}

def haftalik(s):
    return s.resample("W-THU").mean().dropna()

# ---------------- Test A ----------------
def dagitik_gecikme(dp, dcp, dcn, K=8):
    X = {}
    for k in range(K + 1):
        X[f"p{k}"] = dcp.shift(k); X[f"n{k}"] = dcn.shift(k)
    X = pd.DataFrame(X); d = pd.concat([dp.rename("y"), X], axis=1).dropna()
    A = np.column_stack([np.ones(len(d)), d.drop(columns="y").values])
    b, *_ = np.linalg.lstsq(A, d["y"].values, rcond=None)
    cols = list(d.drop(columns="y").columns); coef = dict(zip(cols, b[1:]))
    cpp = np.cumsum([coef[f"p{k}"] for k in range(K + 1)]); cpn = np.cumsum([coef[f"n{k}"] for k in range(K + 1)])
    return cpp, cpn, d

def a1a2(p, c):
    dp = np.log(p).diff(); dc = np.log(c).diff()
    dcp, dcn = dc.clip(lower=0), dc.clip(upper=0)
    cpp, cpn, d = dagitik_gecikme(dp, dcp, dcn)
    a1 = cpp[0] / cpp[-1] if cpp[-1] != 0 else np.nan
    a2 = cpp[1] - cpn[1]
    # blok bootstrap (satır blokları; gecikmeler satırda hazır)
    n = len(d); A_all = np.column_stack([np.ones(n), d.drop(columns="y").values]); y_all = d["y"].values
    K = 9; bs1, bs2 = [], []
    for _ in range(BOOT):
        idx = np.concatenate([np.arange(s, s + BLOK) for s in RNG.integers(0, n - BLOK, n // BLOK + 1)])[:n]
        b, *_ = np.linalg.lstsq(A_all[idx], y_all[idx], rcond=None)
        bp = np.cumsum(b[1::2][:K]); bn = np.cumsum(b[2::2][:K])
        bs1.append(bp[0] / bp[-1] if bp[-1] != 0 else np.nan); bs2.append(bp[1] - bn[1])
    q = lambda a: [float(np.nanpercentile(a, 2.5)), float(np.nanpercentile(a, 97.5))]
    return {"n_hafta": n, "kum_gecis_artis": [round(x, 3) for x in cpp], "kum_gecis_dusus": [round(x, 3) for x in cpn],
            "A1_ilk_hafta_payi": round(float(a1), 3), "A1_ga": q(bs1), "A1_gecti": bool(a1 < 0.5),
            "A2_fark_2hafta": round(float(a2), 4), "A2_ga": q(bs2), "A2_gecti": bool(a2 > 0 and q(bs2)[0] > 0)}

def a3(p, c):
    df = pd.DataFrame({"p": p, "c": c}).dropna()
    df["c2"] = df["c"] / df["c"].shift(2) - 1; df["p2"] = df["p"] / df["p"].shift(2) - 1
    df["ileri"] = df["p"].shift(-2) / df["p"] - 1
    df = df.dropna()
    ham = (df["c2"] >= 0.05) & (df["p2"] <= 0.01)
    bag = np.zeros(len(df), bool); son = -99
    for i, v in enumerate(ham.values):
        if v and i - son >= 4: bag[i] = True; son = i
    df["sinyal"] = bag
    def stat(d):
        s = d.loc[d["sinyal"], "ileri"]
        return (s.mean() - d["ileri"].mean()) if len(s) else np.nan
    est = stat(df); n = len(df); bs = []
    arr = df[["ileri", "sinyal"]].reset_index(drop=True)
    for _ in range(BOOT):
        idx = np.concatenate([np.arange(s, s + BLOK) for s in RNG.integers(0, n - BLOK, n // BLOK + 1)])[:n]
        bs.append(stat(arr.iloc[idx]))
    ga = [float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))]
    h = n // 2; y1, y2 = stat(df.iloc[:h]), stat(df.iloc[h:])
    k = int(df["sinyal"].sum())
    gecti = bool(est * 100 >= 1.0 and ga[0] > 0 and y1 > 0 and y2 > 0 and k >= 15)
    olaylar = df.loc[df["sinyal"], ["c2", "p2", "ileri"]].round(4)
    olaylar.to_csv(S / f"a3_sinyaller_{p.name}.csv")
    return {"sinyal_sayisi": k, "sinyal_ort_ileri_%": round(float(df.loc[df['sinyal'], 'ileri'].mean() * 100), 3),
            "taban_ort_ileri_%": round(float(df["ileri"].mean() * 100), 3), "fark_puan": round(float(est * 100), 3),
            "fark_ga_puan": [round(x * 100, 3) for x in ga], "ilk_yari_puan": round(float(y1 * 100), 3),
            "ikinci_yari_puan": round(float(y2 * 100), 3), "A3_gecti": gecti}

sonuc = {"on_kayit": "docs/on_kayit_tarihsel_2026_12.md", "calisma": dt.datetime.utcnow().isoformat(timespec="minutes")}
for u in ["FR", "WA"]:
    p = haftalik(pompa[u]); p.name = u; c = haftalik(maliyet[u]).reindex(p.index).ffill()
    p = p[(p.index >= "2014-01-01") & (p.index <= "2025-12-31")]; c = c.reindex(p.index)
    r = {"donem": [str(p.index[0].date()), str(p.index[-1].date())]}
    r.update(a1a2(p, c))
    h = len(p) // 2
    r["A1A2_yarilar"] = {"ilk": {k: v for k, v in a1a2(p.iloc[:h], c.iloc[:h]).items() if k.startswith("A")},
                         "ikinci": {k: v for k, v in a1a2(p.iloc[h:], c.iloc[h:]).items() if k.startswith("A")}}
    r["A3"] = a3(p, c)
    sonuc[u] = r

# ---------------- Test B (tanımlayıcı) ----------------
w = pompa["WA"]; w = w[(w.index >= "2014-01-01") & (w.index <= "2025-12-31")]
hf = w.groupby(pd.Grouper(freq="W-SUN")).agg(["min", "mean", "count"])
hf = hf[hf["count"] == 7]
hf["fark_%"] = (1 - hf["min"] / hf["mean"]) * 100
sonuc["B_WA_yillik_ort_fark_%"] = hf.groupby(hf.index.year)["fark_%"].mean().round(2).to_dict()
sonuc["B_WA_en_ucuz_gun_dagilimi"] = w.groupby(w.index.to_period("W"))  .apply(lambda s: s.idxmin().day_name() if len(s) == 7 else None).value_counts().to_dict()
sonuc["log"] = log
(S / "akaryakit_sonuc.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps(sonuc, ensure_ascii=False, indent=1, default=str))

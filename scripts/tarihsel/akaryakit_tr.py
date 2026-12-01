"""Test A-TR (ek ön kayıt: docs/on_kayit_tarihsel_2026_12.md, commit ae72880). Fonksiyonlar akaryakit.py ile birebir aynıdır."""
import os, time, json, pathlib, importlib.util, datetime as dt
import numpy as np, pandas as pd, requests

S = pathlib.Path("sonuc"); S.mkdir(exist_ok=True)
RNG = np.random.default_rng(20261201)
BOOT, BLOK = 2000, 8
spec = importlib.util.spec_from_file_location("evds", "src/ekotakip/connectors/evds.py")
evds = importlib.util.module_from_spec(spec); spec.loader.exec_module(evds)
H = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Origin": "https://www.opet.com.tr", "Referer": "https://www.opet.com.tr/"}

def opet(ilce="034002"):
    f = S / "tr_opet_gunluk.csv"
    if f.exists(): return pd.read_csv(f, parse_dates=["tarih"])
    satir = []
    for y in range(2010, 2026):
        for k in range(4):
            try:
                r = requests.get("https://api.opet.com.tr/api/fuelprices/prices/archive", headers=H, timeout=120,
                                 params={"DistrictCode": ilce, "StartDate": f"{y}-01-01", "EndDate": f"{y}-12-31"})
                if r.ok: break
            except requests.RequestException: pass
            time.sleep(10 * (k + 1))
        r.raise_for_status()
        for gun in r.json():
            for p in gun["prices"]:
                if p["amount"] and p["amount"] > 0:
                    satir.append((gun["day"][:10], p["productCode"], p["productName"], p["amount"]))
        time.sleep(1)
    d = pd.DataFrame(satir, columns=["tarih", "kod", "urun", "fiyat"]); d["tarih"] = pd.to_datetime(d["tarih"])
    d.to_csv(f, index=False); return d

def gunluk_seri(d, kod):
    s = d[d["kod"] == kod].groupby("tarih")["fiyat"].last().sort_index()
    return s.reindex(pd.date_range(s.index[0], "2025-12-31")).ffill()

def fred(seri):
    r = requests.get("https://api.stlouisfed.org/fred/series/observations",
                     params={"series_id": seri, "api_key": os.environ["FRED_API_KEY"], "file_type": "json", "observation_start": "2009-10-01"}, timeout=120)
    o = pd.DataFrame(r.json()["observations"]); o["value"] = pd.to_numeric(o["value"], errors="coerce")
    return o.set_index(pd.to_datetime(o["date"]))["value"].dropna()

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


d = opet()
brent = fred("DCOILBRENTEU")
usdtry = evds.evds_cek("TP.DK.USD.A.YTL", "2009-10-01", gunluk=True)
usdtry.index = pd.to_datetime(usdtry.index)
maliyet = (brent * usdtry.reindex(brent.index).ffill() / 158.987).dropna()
sonuc = {"on_kayit": "docs/on_kayit_tarihsel_2026_12.md (Ek ön kayıt, ae72880)", "calisma": dt.datetime.utcnow().isoformat(timespec="minutes"),
         "urunler": d.groupby(["kod", "urun"]).size().to_dict().__repr__()}
for kod, ad in [("A121", "TR_motorin"), ("A100", "TR_benzin95")]:
    pd_ = gunluk_seri(d, kod)
    p = haftalik(pd_); p.name = ad; c = haftalik(maliyet).reindex(p.index).ffill()
    p = p[(p.index >= "2010-01-01") & (p.index <= "2025-12-31")]; c = c.reindex(p.index)
    m = p.notna() & c.notna(); p, c = p[m], c[m]
    r = {"donem": [str(p.index[0].date()), str(p.index[-1].date())], "fiyat_degisen_gun": int(d[d["kod"] == kod]["tarih"].nunique())}
    r.update(a1a2(p, c)); h = len(p) // 2
    r["A1A2_yarilar"] = {"ilk": {k: v for k, v in a1a2(p.iloc[:h], c.iloc[:h]).items() if k.startswith("A")},
                         "ikinci": {k: v for k, v in a1a2(p.iloc[h:], c.iloc[h:]).items() if k.startswith("A")}}
    r["A3"] = a3(p, c)
    ex = (p.index < "2018-05-16") | (p.index > "2019-12-31")
    r["KESIF_esel_mobil_haric_A3"] = a3(p[ex].rename(ad + "_esel_haric"), c[ex])
    sonuc[ad] = r
(S / "akaryakit_tr_sonuc.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
print(json.dumps(sonuc, ensure_ascii=False, indent=1, default=str))

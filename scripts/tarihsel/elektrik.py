"""Test E (ön kayıt: docs/on_kayit_tarihsel_2026_12.md). Elektrik tüketimi -> sanayi üretimi, Türkiye.
Bilgi zamanlaması: ay t bitince tüketim hazır; TÜİK'in son yayımladığı ay t-2."""
import os, time, json, pathlib, importlib.util, datetime as dt
import numpy as np, pandas as pd, requests
from scipy import stats

S = pathlib.Path("sonuc"); S.mkdir(exist_ok=True)
spec = importlib.util.spec_from_file_location("evds", "src/ekotakip/connectors/evds.py")
evds = importlib.util.module_from_spec(spec); spec.loader.exec_module(evds)

# ---------------- EPİAŞ: saatlik tüketim -> günlük ----------------
def tgt():
    r = requests.post("https://giris.epias.com.tr/cas/v1/tickets",
                      data={"username": os.environ["EPIAS_KULLANICI"], "password": os.environ["EPIAS_SIFRE"]},
                      headers={"Accept": "text/plain"}, timeout=60)
    r.raise_for_status(); return r.text.strip()

f = S / "epias_tuketim_gunluk.csv"
if f.exists():
    gunluk = pd.read_csv(f, parse_dates=["tarih"]).set_index("tarih")["mwh"]
else:
    T = tgt(); t0 = time.time(); parca = []
    bas = pd.Timestamp("2016-01-01"); son = pd.Timestamp.today().normalize().replace(day=1) - pd.Timedelta(days=1)
    while bas <= son:
        if time.time() - t0 > 3000: T = tgt(); t0 = time.time()
        bit = min(bas + pd.DateOffset(years=1) - pd.Timedelta(days=1), son)
        body = {"startDate": bas.strftime("%Y-%m-%dT00:00:00+03:00"), "endDate": bit.strftime("%Y-%m-%dT00:00:00+03:00")}
        js = None
        for k in range(6):
            try:
                q = requests.post("https://seffaflik.epias.com.tr/electricity-service/v1/consumption/data/realtime-consumption",
                                  json=body, headers={"TGT": T}, timeout=180)
                if q.ok: js = q.json(); break
                if q.status_code == 401: T = tgt(); t0 = time.time()
            except requests.RequestException:
                pass
            time.sleep(15 * (k + 1))
        if js is None: raise RuntimeError(f"EPİAŞ alınamadı: {body}")
        it = pd.DataFrame(js.get("items", []))
        if len(it):
            it["tarih"] = pd.to_datetime(it["date"].astype(str).str[:10])
            kol = "consumption" if "consumption" in it else [c for c in it.columns if c not in ("date", "time", "tarih")][0]
            parca.append(pd.to_numeric(it[kol], errors="coerce").groupby(it["tarih"]).sum())
        bas = bit + pd.Timedelta(days=1); time.sleep(0.3)
    gunluk = pd.concat(parca).rename("mwh"); gunluk.index.name = "tarih"
    gunluk.to_csv(f)

aylik_elek = gunluk.resample("MS").sum()
gun_sayisi = gunluk.resample("MS").count()
aylik_elek = aylik_elek[gun_sayisi >= 28]  # eksik ayları at

ip = evds.evds_cek("TP.TSANAYMT2021.BCD", "2015-01-01", gunluk=False)
ip.index = pd.to_datetime(ip.index).to_period("M").to_timestamp()

df = pd.DataFrame({"elek": aylik_elek, "ip": ip}).dropna()
df["elek_yy"] = np.log(df["elek"]) - np.log(df["elek"].shift(12))
df["ip_yy"] = np.log(df["ip"]) - np.log(df["ip"].shift(12))
df["ip_yy_l2"] = df["ip_yy"].shift(2)
df = df.dropna()
df.to_csv(S / "elektrik_ip_aylik.csv")

# ---------------- Genişleyen pencere, örneklem dışı ----------------
tahmin = []
for t in df.index[df.index >= "2019-01-01"]:
    egit = df[df.index <= t - pd.DateOffset(months=2)]  # t anında IP en son t-2 biliniyor
    A = np.column_stack([np.ones(len(egit)), egit["elek_yy"], egit["ip_yy_l2"]])
    b, *_ = np.linalg.lstsq(A, egit["ip_yy"].values, rcond=None)
    x = df.loc[t]
    m = b[0] + b[1] * x["elek_yy"] + b[2] * x["ip_yy_l2"]
    tahmin.append((t, x["ip_yy"], m, x["ip_yy_l2"]))
tp = pd.DataFrame(tahmin, columns=["ay", "gercek", "model", "taban"]).set_index("ay")
tp.to_csv(S / "elektrik_tahminler.csv")

def degerlendir(d):
    em, et = d["gercek"] - d["model"], d["gercek"] - d["taban"]
    rm, rt = np.sqrt((em ** 2).mean()), np.sqrt((et ** 2).mean())
    dl = (et ** 2 - em ** 2).values  # pozitif = model daha iyi
    n = len(dl); h = max(1, int(n ** (1 / 3)))
    g = [np.cov(dl[k:], dl[:-k])[0, 1] if k else dl.var() for k in range(h + 1)]
    lrv = g[0] + 2 * sum((1 - k / (h + 1)) * g[k] for k in range(1, h + 1))
    dm = dl.mean() / np.sqrt(max(lrv, 1e-12) / n)
    p = 1 - stats.norm.cdf(dm)
    return {"n": int(n), "rmse_model": round(float(rm), 5), "rmse_taban": round(float(rt), 5),
            "oran": round(float(rm / rt), 3), "dm_istatistik": round(float(dm), 3), "dm_p_tek_yon": round(float(p), 4)}

ana = degerlendir(tp)
sonuc = {"on_kayit": "docs/on_kayit_tarihsel_2026_12.md", "calisma": dt.datetime.utcnow().isoformat(timespec="minutes"),
         "veri_donemi": [str(df.index[0].date()), str(df.index[-1].date())],
         "ornek_disi": [str(tp.index[0].date()), str(tp.index[-1].date())],
         "ana": ana, "E_gecti": bool(ana["oran"] < 0.90 and ana["dm_p_tek_yon"] < 0.10),
         "ek_rapor_olcut_degil": {
             "2019_2020": degerlendir(tp[tp.index < "2021-01-01"]),
             "2021_sonrasi": degerlendir(tp[tp.index >= "2021-01-01"]),
             "tum_orneklem_korelasyon_elek_ip_yy": round(float(df["elek_yy"].corr(df["ip_yy"])), 3),
             "korelasyon_2016_2020": round(float(df[df.index < "2021-01-01"]["elek_yy"].corr(df[df.index < "2021-01-01"]["ip_yy"])), 3),
             "korelasyon_2021_sonrasi": round(float(df[df.index >= "2021-01-01"]["elek_yy"].corr(df[df.index >= "2021-01-01"]["ip_yy"])), 3)}}
h = len(tp) // 2
sonuc["kararlilik_yarilar"] = {"ilk": degerlendir(tp.iloc[:h]), "ikinci": degerlendir(tp.iloc[h:])}
(S / "elektrik_sonuc.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(sonuc, ensure_ascii=False, indent=1))

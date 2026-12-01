"""Canlı akaryakıt zam penceresi uyarısı (1 Aralık 2026).
Kural, Fransa/Batı Avustralya/Türkiye'de ön kayıtla sınanıp geçen A3 kuralının AYNISIDIR (parametre aranmadı):
  son 2 haftada Brent'in TL karşılığı >= %5 arttıysa VE İstanbul Anadolu Opet pompa fiyatı aynı sürede <= %1 arttıysa -> pencere.
Tarihsel sonuç (2010–2025, motorin): sinyalden sonraki 2 haftada pompa ort. %1,85 arttı (normal eğilim %0,78).
Haftalık frekansta (perşembe) değerlendirilir; aynı 4 hafta içinde ikinci uyarı gönderilmez.
Her uyarının 2 hafta sonraki gerçekleşmesi data/pencere/defter.csv'ye işlenir."""
import os, json, time, pathlib, importlib.util, datetime as dt
import pandas as pd, requests

OUT = pathlib.Path("data/pencere"); OUT.mkdir(parents=True, exist_ok=True)
spec = importlib.util.spec_from_file_location("evds", "src/ekotakip/connectors/evds.py")
evds = importlib.util.module_from_spec(spec); spec.loader.exec_module(evds)
H = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Origin": "https://www.opet.com.tr", "Referer": "https://www.opet.com.tr/"}
bugun = pd.Timestamp.today().normalize(); bas = bugun - pd.Timedelta(days=60)

r = requests.get("https://api.opet.com.tr/api/fuelprices/prices/archive", headers=H, timeout=120,
                 params={"DistrictCode": "034002", "StartDate": bas.strftime("%Y-%m-%d"), "EndDate": bugun.strftime("%Y-%m-%d")})
r.raise_for_status()
sat = [(g["day"][:10], p["productCode"], p["amount"]) for g in r.json() for p in g["prices"] if p["amount"]]
d = pd.DataFrame(sat, columns=["tarih", "kod", "fiyat"]); d["tarih"] = pd.to_datetime(d["tarih"])
gun = pd.date_range(bas, bugun)
pompa = {k: d[d["kod"] == k].groupby("tarih")["fiyat"].last().reindex(gun).ffill() for k in ("A121", "A100")}

# Canlıda FRED Brent'i birkaç gün gecikmeli; önce Yahoo Brent vadeli (BZ=F), olmazsa FRED
try:
    y = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/BZ=F", params={"range": "3mo", "interval": "1d"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=60).json()["chart"]["result"][0]
    brent = pd.Series(y["indicators"]["quote"][0]["close"], index=pd.to_datetime(y["timestamp"], unit="s").normalize()).dropna()
    brent_kaynak = "Yahoo BZ=F"
except Exception:
    fr = requests.get("https://api.stlouisfed.org/fred/series/observations", timeout=120, params={
        "series_id": "DCOILBRENTEU", "api_key": os.environ["FRED_API_KEY"], "file_type": "json", "observation_start": bas.strftime("%Y-%m-%d")}).json()
    brent = pd.Series({pd.Timestamp(o["date"]): float(o["value"]) for o in fr["observations"] if o["value"] != "."})
    brent_kaynak = "FRED DCOILBRENTEU"
usd = evds.evds_cek("TP.DK.USD.A.YTL", bas.strftime("%Y-%m-%d"), gunluk=True); usd.index = pd.to_datetime(usd.index)
maliyet = (brent * usd.reindex(brent.index).ffill() / 158.987).dropna().reindex(gun).ffill()

def hafta(s):
    w = s.resample("W-THU").mean().dropna()
    return w[w.index <= bugun]          # yalnız tamamlanmış haftalar (tarihsel testle aynı)
c = hafta(maliyet); kayit = {"guncelleme": dt.datetime.now().isoformat(timespec="minutes"), "brent_kaynak": brent_kaynak, "urunler": {}}
defter_f = OUT / "defter.csv"
defter = pd.read_csv(defter_f, parse_dates=["tarih"]) if defter_f.exists() else pd.DataFrame(
    columns=["tarih", "urun", "maliyet_2h_%", "pompa_2h_%", "giris_fiyat", "cikis_tarih", "cikis_fiyat", "gerceklesen_%"])
yeni_uyari = []
for kod, ad in (("A121", "Motorin"), ("A100", "Benzin 95")):
    p = hafta(pompa[kod]); x = pd.DataFrame({"p": p, "c": c}).dropna()
    if len(x) < 3: continue
    t = x.index[-1]; c2 = x["c"].iloc[-1] / x["c"].iloc[-3] - 1; p2 = x["p"].iloc[-1] / x["p"].iloc[-3] - 1
    sinyal = bool(c2 >= 0.05 and p2 <= 0.01)
    kayit["urunler"][ad] = {"hafta": str(t.date()), "maliyet_2hafta_%": round(c2 * 100, 2), "pompa_2hafta_%": round(p2 * 100, 2),
                            "pompa_son": float(pompa[kod].dropna().iloc[-1]), "pencere": sinyal}
    onceki = defter[(defter["urun"] == ad)]
    son = onceki["tarih"].max() if len(onceki) else None
    if sinyal and (son is None or (t - son).days >= 28):
        defter.loc[len(defter)] = [t, ad, round(c2 * 100, 2), round(p2 * 100, 2), float(pompa[kod].dropna().iloc[-1]), None, None, None]
        yeni_uyari.append((ad, c2, p2, float(pompa[kod].dropna().iloc[-1])))
# 2 hafta dolan kayıtların sonucunu işle
for i, rw in defter.iterrows():
    if pd.isna(rw["cikis_fiyat"]) and (bugun - pd.Timestamp(rw["tarih"])).days >= 14:
        kod = "A121" if rw["urun"] == "Motorin" else "A100"
        ct = pd.Timestamp(rw["tarih"]) + pd.Timedelta(days=14); s = pompa[kod].dropna()
        if ct <= s.index[-1]:
            cf = float(s[:ct].iloc[-1])
            defter.loc[i, ["cikis_tarih", "cikis_fiyat", "gerceklesen_%"]] = [ct.date(), cf, round((cf / rw["giris_fiyat"] - 1) * 100, 2)]
defter.to_csv(defter_f, index=False)
(OUT / "durum.json").write_text(json.dumps(kayit, ensure_ascii=False, indent=1), encoding="utf-8")
if yeni_uyari:
    from ekotakip.bildirim import gonder
    gonder("⛽ Akaryakıt zam penceresi (İstanbul Anadolu, Opet)\n" + "\n".join(
        f"• {a}: Brent'in TL karşılığı 2 haftada %{c2*100:+.1f}, pompa %{p2*100:+.1f} (şu an {pf:.2f} TL)" for a, c2, p2, pf in yeni_uyari)
        + "\nGeçmişte (2010–2025) bu durumdan sonraki 2 haftada pompa ortalama %1,85 arttı; normal eğilim %0,78. "
          "Her seferinde değil: sinyallerin yaklaşık %72'sinde zam geldi. Depoyu şimdi doldurmak küçük bir avantaj sağlayabilir. İşlem önerisi değildir.")
print(json.dumps(kayit, ensure_ascii=False, indent=1)); print(defter.tail())

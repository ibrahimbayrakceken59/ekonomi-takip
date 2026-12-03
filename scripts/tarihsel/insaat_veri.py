"""F24-INSAAT veri çekimi (ön kayıt: docs/on_kayit_kazanc_2026_12.md "F24", sicil F24-INSAAT; ikisi bu betikten ÖNCE commit edildi).
Yalnız ön kayıtta adı geçen dört seri çekilir; yedek seri yok (biri alınamazsa test ertelenir, başka seri denenmez).
  P  : EVDS TP.TUFE1YI.T74  Yİ-ÜFE 3.15.1 Ana demir-çelik ve ferro alaşımlar (aylık)
  H  : FRED WPU1012         ABD ÜFE demir-çelik hurdası (aylık, NSA)
  K  : EVDS TP.DK.USD.A.YTL USD/TRY günlük alış → aylık ortalama
  MT : EVDS TP.TRY.MT01     TL mevduat faizi (yıllık %) → aylık ortalama
Ayrıca literatür yenilik kontrolü için OpenAlex başlık+özet araması (iki sorgu; N-otonom-erisim notu gereği WebFetch yerine burada).
Çıktı: sonuc/insaat/veri_aylik.csv, sonuc/insaat/openalex.json, sonuc/insaat/veri_ozet.json. Betik test yapmaz."""
import os, json, importlib.util, requests, pandas as pd

O = "sonuc/insaat"; os.makedirs(O, exist_ok=True)
spec = importlib.util.spec_from_file_location("evds", "src/ekotakip/connectors/evds.py")
evds = importlib.util.module_from_spec(spec); spec.loader.exec_module(evds)
oz = {"hata": {}}
seriler = {}


def aylik(s):
    s = s.copy(); s.index = pd.to_datetime(s.index); return s.resample("MS").mean()


for ad, kod, gunluk in (("P", "TP.TUFE1YI.T74", False), ("K", "TP.DK.USD.A.YTL", True), ("MT", "TP.TRY.MT01", True)):
    try:
        seriler[ad] = aylik(evds.evds_cek(kod, "2002-01-01", gunluk=gunluk))
    except Exception as e:
        oz["hata"][ad] = str(e)[:300]
try:
    r = requests.get("https://api.stlouisfed.org/fred/series/observations", timeout=120,
                     params={"series_id": "WPU1012", "api_key": os.environ["FRED_API_KEY"], "file_type": "json", "observation_start": "2002-01-01"})
    o = pd.DataFrame(r.json()["observations"]); o["value"] = pd.to_numeric(o["value"], errors="coerce")
    seriler["H"] = aylik(o.set_index("date")["value"].dropna())
except Exception as e:
    oz["hata"]["H"] = str(e)[:300]
d = pd.DataFrame(seriler); d.index.name = "ay"; d.to_csv(f"{O}/veri_aylik.csv")
oz["kapsam"] = {c: [str(d[c].first_valid_index())[:7], str(d[c].last_valid_index())[:7], int(d[c].notna().sum())] for c in d.columns}

# OpenAlex (yalnız başlık/yıl/atıf; ekonomi-ekonometri-finans alanı 20)
lit = {}
for q in ("scrap price pass-through steel", "steel price cost pass-through exchange rate"):
    try:
        r = requests.get("https://api.openalex.org/works", timeout=60,
                         params={"filter": f"title_and_abstract.search:{q},primary_topic.field.id:20", "per-page": 10,
                                 "select": "title,publication_year,cited_by_count,doi"})
        lit[q] = r.json().get("results", [])
    except Exception as e:
        lit[q] = {"hata": str(e)[:300]}
json.dump(lit, open(f"{O}/openalex.json", "w"), indent=1, ensure_ascii=False)
json.dump(oz, open(f"{O}/veri_ozet.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(oz, indent=1, ensure_ascii=False))

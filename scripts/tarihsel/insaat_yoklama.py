"""İnşaat malzemesi maliyet geçişi — YALNIZ veri yoklaması (oturum 2026-12-02, otonom; D-fiziksel-fiyat açık sorusu).
Seri DEĞERİ çekilmez; yalnız hangi serilerin var olduğu, kapsam tarihleri ve sıklığı listelenir. Değerler, ön kayıt ve sicil
kaydı commit edildikten sonra ayrı betikle alınacak (veriye bakmadan önce ön kayıt kuralı).
Çıktı: sonuc/insaat/evds_aday.csv, sonuc/insaat/fred_aday.csv, sonuc/insaat/ozet.json"""
import os, re, json, importlib.util, requests, pandas as pd

O = "sonuc/insaat"; os.makedirs(O, exist_ok=True)
oz = {}

# 1) EVDS metaveri (tüm gruplar → seri adlarında inşaat girdisi anahtar sözcükleri)
ANAHTAR = r"in[sş]aat|demir|[cç]elik|[cç]imento|hurda|beton|metal|kablo|bak[ıi]r|al[üu]minyum|tu[gğ]la|cam|kereste|yap[ıi]"
try:
    spec = importlib.util.spec_from_file_location("evds", "src/ekotakip/connectors/evds.py")
    evds = importlib.util.module_from_spec(spec); spec.loader.exec_module(evds)
    m = evds.metaveri_indir()
    oz["evds_toplam_seri"] = len(m); oz["evds_kolonlar"] = list(m.columns)
    ad = next((c for c in m.columns if "SERIE_NAME" in c.upper() and "ENG" not in c.upper()), None) or "SERIE_NAME"
    sec = m[m[ad].astype(str).str.contains(ANAHTAR, flags=re.I, regex=True)]
    sec.to_csv(f"{O}/evds_aday.csv", index=False)
    oz["evds_aday"] = len(sec)
    print(sec.head(200).to_string()[:20000])
except Exception as e:
    oz["evds_hata"] = str(e)[:300]

# 2) FRED arama (yalnız metaveri: kimlik, başlık, sıklık, kapsam)
satir = []
for q in ["iron and steel scrap", "steel mill products", "rebar", "concrete reinforcing bar", "cement", "copper wire", "construction materials"]:
    try:
        r = requests.get("https://api.stlouisfed.org/fred/series/search", timeout=120,
                         params={"search_text": q, "api_key": os.environ["FRED_API_KEY"], "file_type": "json", "limit": 40})
        for s in r.json().get("seriess", []):
            satir.append({"sorgu": q, **{k: s.get(k) for k in ("id", "title", "frequency_short", "units_short", "seasonal_adjustment_short",
                                                                 "observation_start", "observation_end", "popularity")}})
    except Exception as e:
        oz.setdefault("fred_hata", []).append(f"{q}: {str(e)[:200]}")
f = pd.DataFrame(satir).drop_duplicates("id") if satir else pd.DataFrame()
f.to_csv(f"{O}/fred_aday.csv", index=False); oz["fred_aday"] = len(f)
print(f.to_string()[:10000] if len(f) else "FRED boş")
json.dump(oz, open(f"{O}/ozet.json", "w"), indent=1, ensure_ascii=False); print(json.dumps(oz, indent=1, ensure_ascii=False))

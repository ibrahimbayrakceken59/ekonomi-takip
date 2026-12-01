"""Veri biçimi sondası: dosya yapısı, sütunlar, ilk satırlar. Analiz sonucu üretmez."""
import requests, zipfile, io, pathlib, os
o = []; S = pathlib.Path("sonuc"); S.mkdir(exist_ok=True)
H = {"User-Agent": "EkonomiTakip/1.0"}
r = requests.get("https://donnees.roulez-eco.fr/opendata/annee/2024", headers=H, timeout=120)
z = zipfile.ZipFile(io.BytesIO(r.content)); o.append(f"FR zip: {[(i.filename, i.file_size) for i in z.infolist()]}")
with z.open(z.infolist()[0]) as f: o.append("FR baş: " + f.read(1500).decode("latin-1", "replace"))
for ay in ["01-2014", "06-2018", "01-2024"]:
    r = requests.get(f"https://warsydprdstafuelwatch.blob.core.windows.net/historical-reports/FuelWatchRetail-{ay}.csv", headers=H, timeout=120)
    o.append(f"WA {ay}: {r.status_code} {len(r.content)}B | " + r.content[:700].decode("utf-8", "replace").replace("\n", " ⏎ "))
k = os.environ.get("FRED_API_KEY", "")
for s in ["DCOILBRENTEU", "DEXUSEU", "DEXUSAL"]:
    r = requests.get("https://api.stlouisfed.org/fred/series/observations", params={"series_id": s, "api_key": k, "file_type": "json", "observation_start": "2014-01-01", "limit": 3}, timeout=60)
    o.append(f"FRED {s}: {r.status_code} {r.text[:200]}")
(S / "yapi.txt").write_text("\n".join(o) + "\n", encoding="utf-8"); print("\n".join(o))

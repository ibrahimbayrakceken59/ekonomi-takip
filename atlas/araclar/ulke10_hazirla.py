"""ATLAS 2.0 yakın ölçek ülke geometrisi — Natural Earth 10m ülkeler (kamu malı) → atlas/web/public/geo/ulke10/<ADM0_A3>.json.
Dünya ölçeğinde 50m (ulkeler.json) kullanılır; ≥ z5 görünen ülkelerin 10m kıyı/sınır geometrisi istemcide ihtiyaç anında yüklenir.
Kimlik: ulkeler.json ile aynı `a3` (ADM0_A3) — etkileşim ve renk durumu iki kaynakta ortak tutulur.
Kullanım: MAPSHAPER=... python atlas/araclar/ulke10_hazirla.py /tmp/ne"""
import json, os, subprocess, sys, tempfile
NE = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ne"; MS = os.environ.get("MAPSHAPER", "mapshaper")
OUT = os.path.join(os.path.dirname(__file__), "..", "web", "public", "geo", "ulke10"); os.makedirs(OUT, exist_ok=True)
T = tempfile.mkdtemp()
subprocess.run([MS, "-i", f"{NE}/ne_10m_admin_0_countries.geojson", "-simplify", "35%", "keep-shapes", "-o", f"{T}/u.geojson", "format=geojson", "-quiet"], check=True)
def yuv(c): return [round(c[0], 4), round(c[1], 4)] if isinstance(c[0], (int, float)) else [yuv(x) for x in c]
gecerli = {f["properties"]["a3"] for f in json.load(open(os.path.join(OUT, "..", "ulkeler.json"), encoding="utf-8"))["features"]}
n = 0
for f in json.load(open(f"{T}/u.geojson", encoding="utf-8"))["features"]:
    a3 = f["properties"].get("ADM0_A3")
    if not f["geometry"] or a3 not in gecerli: continue
    f["geometry"]["coordinates"] = yuv(f["geometry"]["coordinates"])
    json.dump({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"a3": a3}, "geometry": f["geometry"]}]},
              open(f"{OUT}/{a3}.json", "w", encoding="utf-8"), separators=(",", ":")); n += 1
print(n, "ülke")

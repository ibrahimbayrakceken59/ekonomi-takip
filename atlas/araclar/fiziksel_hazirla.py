"""ATLAS 2.0 fiziksel/topoğrafik katmanlar — Natural Earth (kamu malı) → atlas/web/public/geo/fiz/.
Kullanım: MAPSHAPER=... python atlas/araclar/fiziksel_hazirla.py /tmp/ne
Çıktı: batimetri.json (200/1000/3000/5000 m), nehir.json, gol.json, kent.json (kent alanları), etiket_fiz.json (dağ/çöl/deniz adları ve zirveler), agi.json (10° ağ)."""
import json, os, subprocess, sys, tempfile
NE = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ne"; MS = os.environ.get("MAPSHAPER", "mapshaper")
OUT = os.path.join(os.path.dirname(__file__), "..", "web", "public", "geo", "fiz"); os.makedirs(OUT, exist_ok=True)
T = tempfile.mkdtemp()
def ms(*a): subprocess.run([MS, "-i", *a, "-quiet"], check=True)
def oku(p): return json.load(open(p, encoding="utf-8"))
def yaz(ad, d): json.dump(d, open(f"{OUT}/{ad}", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
def yuv(g, n=2):
    def r(c): return [round(c[0], n), round(c[1], n)] if isinstance(c[0], (int, float)) else [r(x) for x in c]
    g["coordinates"] = r(g["coordinates"]); return g
# batimetri: 4 derinlik bandı, tek dosya
fs = []
for k, d in (("K_200", 200), ("J_1000", 1000), ("F_5000", 5000)):   # 3 bant: performans (2.0 ölçümü)
    ms(f"{NE}/ne_10m_bathymetry_{k}.geojson", "-simplify", "1.2%", "keep-shapes", "-filter-slivers", "min-area=800km2", "-o", f"{T}/b.geojson", "format=geojson")
    for f in oku(f"{T}/b.geojson")["features"]:
        if f["geometry"]: fs.append({"type": "Feature", "properties": {"d": d}, "geometry": yuv(f["geometry"], 2)})
yaz("batimetri.json", {"type": "FeatureCollection", "features": fs})
# nehirler, göller
ms(f"{NE}/ne_10m_rivers_lake_centerlines.geojson", "-filter", "scalerank <= 8", "-simplify", "7%", "-o", f"{T}/r.geojson", "format=geojson")
yaz("nehir.json", {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"ad": f["properties"].get("name") or "", "mz": f["properties"].get("min_zoom") or 0,
    "sr": f["properties"].get("scalerank")}, "geometry": yuv(f["geometry"], 3)} for f in oku(f"{T}/r.geojson")["features"] if f["geometry"]]})
ms(f"{NE}/ne_10m_lakes.geojson", "-filter", "scalerank <= 8", "-simplify", "6%", "keep-shapes", "-o", f"{T}/l.geojson", "format=geojson")
yaz("gol.json", {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {"ad": f["properties"].get("name_tr") or f["properties"].get("name") or "",
    "mz": f["properties"].get("min_zoom") or 0}, "geometry": yuv(f["geometry"], 3)} for f in oku(f"{T}/l.geojson")["features"] if f["geometry"]]})
# kent alanları (yalnız yakın ölçek)
ms(f"{NE}/ne_10m_urban_areas.geojson", "-filter", "area_sqkm >= 20", "-simplify", "4%", "keep-shapes", "-o", f"{T}/u.geojson", "format=geojson")
yaz("kent.json", {"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": yuv(f["geometry"], 3)} for f in oku(f"{T}/u.geojson")["features"] if f["geometry"]]})
# fiziksel etiketler: bölge/deniz poligonlarının iç noktası + zirveler
et = []
for dosya, tur_alani in (("ne_10m_geography_regions_polys", "FEATURECLA"), ("ne_10m_geography_marine_polys", "featurecla")):
    ms(f"{NE}/{dosya}.geojson", "-points", "inner", "-o", f"{T}/p.geojson", "format=geojson")
    for f in oku(f"{T}/p.geojson")["features"]:
        p = {k.lower(): v for k, v in f["properties"].items()}
        if not f["geometry"]: continue
        et.append({"type": "Feature", "properties": {"ad": p.get("name_tr") or p.get("name") or "", "tur": str(p.get("featurecla") or "").lower(), "ml": p.get("min_label") or 3,
                   "sr": p.get("scalerank") or 5}, "geometry": yuv(f["geometry"], 3)})
for f in oku(f"{NE}/ne_10m_geography_regions_elevation_points.geojson")["features"]:
    p = f["properties"]
    et.append({"type": "Feature", "properties": {"ad": p.get("name_tr") or p.get("name") or "", "tur": "zirve", "yuk": p.get("elevation"), "ml": p.get("min_zoom") or 5, "sr": p.get("scalerank") or 5},
               "geometry": yuv(f["geometry"], 3)})
yaz("etiket_fiz.json", {"type": "FeatureCollection", "features": et})


for f in sorted(os.listdir(OUT)): print(f, os.path.getsize(f"{OUT}/{f}") // 1024, "KB")

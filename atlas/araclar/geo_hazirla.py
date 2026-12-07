"""ATLAS coğrafi katmanları — Natural Earth (kamu malı) → atlas/web/public/geo/.
Kullanım: python atlas/araclar/geo_hazirla.py /tmp/ne   (ne_*.geojson dosyaları; mapshaper PATH'te ya da MAPSHAPER ortam değişkeninde)
Üretilen: ulkeler.json (50m, sadeleştirilmiş), bolge/<ADM0_A3>.json (10m il/eyalet, ülke başına), sehirler.json, limanlar.json, kitalar.json, KAYNAK.json"""
import json, os, subprocess, sys, hashlib, collections, tempfile

NE = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ne"
OUT = os.path.join(os.path.dirname(__file__), "..", "web", "public", "geo")
MS = os.environ.get("MAPSHAPER", "mapshaper")
os.makedirs(os.path.join(OUT, "bolge"), exist_ok=True)


def ms(args):
    subprocess.run([MS, "-i"] + args + ["-quiet"], check=True)


def oku(p): return json.load(open(p, encoding="utf-8"))


def yuvarla(geom, n=3):
    def r(c): return [round(c[0], n), round(c[1], n)] if isinstance(c[0], (int, float)) else [r(x) for x in c]
    geom["coordinates"] = r(geom["coordinates"]); return geom


# 1) ülkeler (50m, %20 sadeleştirme)
tmp = tempfile.mkdtemp()
ms([f"{NE}/ne_50m_admin_0_countries.geojson", "-simplify", "20%", "keep-shapes", "-o", f"{tmp}/u.geojson", "format=geojson"])
U = oku(f"{tmp}/u.geojson")
ulke = []
for f in U["features"]:
    p = f["properties"]
    f["properties"] = dict(a3=p["ADM0_A3"], n3=p.get("ISO_N3_EH"), a2=p.get("ISO_A2_EH"), iso=p["ISO_A3_EH"] if p["ISO_A3_EH"] != "-99" else p["ADM0_A3"], ad=p.get("NAME_TR") or p["NAME"], en=p["NAME"],
                           kita=p["CONTINENT"], altbolge=p["SUBREGION"], lx=p["LABEL_X"], ly=p["LABEL_Y"], nufus=p["POP_EST"], nufus_yil=p["POP_YEAR"],
                           gsyh_milyon_usd=p["GDP_MD"], gsyh_yil=p["GDP_YEAR"], gelir=p["INCOME_GRP"], ekonomi=p["ECONOMY"], rank=p["LABELRANK"])
    f["geometry"] = yuvarla(f["geometry"]); ulke.append(f["properties"])
json.dump(U, open(f"{OUT}/ulkeler.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

# kıta sınır kutuları (etiket noktalarından değil, geometriden)
kut = collections.defaultdict(lambda: [180, 90, -180, -90])
def gez(c, k):
    if isinstance(c[0], (int, float)):
        k[0] = min(k[0], c[0]); k[1] = min(k[1], c[1]); k[2] = max(k[2], c[0]); k[3] = max(k[3], c[1])
    else:
        for x in c: gez(x, k)
ulke_kutu = {}
for f in U["features"]:
    k = [180, 90, -180, -90]; gez(f["geometry"]["coordinates"], k); ulke_kutu[f["properties"]["a3"]] = k
    kk = kut[f["properties"]["kita"]]
    if f["properties"]["a3"] not in ("RUS", "FJI", "KIR", "USA", "NZL", "ATA"):   # 180° meridyenini aşan ülkeler kıta kutusunu bozmasın
        kk[0] = min(kk[0], k[0]); kk[1] = min(kk[1], k[1]); kk[2] = max(kk[2], k[2]); kk[3] = max(kk[3], k[3])
KITA_TR = {"Africa": "Afrika", "Europe": "Avrupa", "Asia": "Asya", "North America": "Kuzey Amerika", "South America": "Güney Amerika",
           "Oceania": "Okyanusya", "Antarctica": "Antarktika", "Seven seas (open ocean)": "Açık deniz adaları"}
EL = {"Europe": [-25, 34, 45, 71.5], "North America": [-170, 7, -50, 75], "Oceania": [110, -48, 180, 5]}   # el ile: Rusya/ABD hariç tutulunca görünüm kutusu
json.dump([dict(ad=KITA_TR.get(k, k), en=k, kutu=EL.get(k, v)) for k, v in kut.items()], open(f"{OUT}/kitalar.json", "w", encoding="utf-8"), ensure_ascii=False)
json.dump(ulke_kutu, open(f"{OUT}/ulke_kutu.json", "w"), separators=(",", ":"))

# 2) il/eyalet (10m), ülke başına dosya, %8 sadeleştirme
ms([f"{NE}/ne_10m_admin_1_states_provinces.geojson", "-simplify", "8%", "keep-shapes", "-o", f"{tmp}/a1.geojson", "format=geojson"])
A = oku(f"{tmp}/a1.geojson")
grup = collections.defaultdict(list)
for f in A["features"]:
    p = f["properties"]
    f["properties"] = dict(kod=p["adm1_code"], ad=p.get("name_tr") or p["name"], yerel=p.get("name_local"), tur=p.get("type_en"), iso=p.get("iso_3166_2"),
                           lx=p.get("longitude"), ly=p.get("latitude"))
    if f["geometry"]: f["geometry"] = yuvarla(f["geometry"]); grup[p["adm0_a3"]].append(f)
for a3, fs in grup.items():
    json.dump({"type": "FeatureCollection", "features": fs}, open(f"{OUT}/bolge/{a3}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

# 3) şehirler (10m yerleşimler)
C = oku(f"{NE}/ne_10m_populated_places.geojson")
seh = []
for f in C["features"]:
    p = f["properties"]
    seh.append([p.get("NAME_TR") or p["NAME"], p["NAME"], p["ADM0_A3"], p.get("ADM1NAME") or "", round(p["LONGITUDE"], 4), round(p["LATITUDE"], 4),
                int(p.get("POP_MAX") or 0), int(p.get("SCALERANK") or 10), (2 if p.get("ADM0CAP") else 0) + (1 if p.get("WORLDCITY") else 0),
                round(float(p.get("MIN_ZOOM") or 6), 1), p.get("WIKIDATAID") or ""])
seh.sort(key=lambda s: -s[6])
json.dump({"alanlar": ["ad", "en", "a3", "il", "lon", "lat", "nufus_max", "olcek", "baskent2_dunya1", "min_zoom", "wikidata"], "veri": seh},
          open(f"{OUT}/sehirler.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

# 4) limanlar (10m ports)
P = oku(f"{NE}/ne_10m_ports.geojson")
lim = [[f["properties"]["name"], round(f["geometry"]["coordinates"][0], 4), round(f["geometry"]["coordinates"][1], 4), f["properties"].get("website") or ""]
       for f in P["features"]]
json.dump({"alanlar": ["ad", "lon", "lat", "web"], "veri": lim}, open(f"{OUT}/limanlar.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

ozet = {f: hashlib.sha256(open(f"{NE}/{f}.geojson", "rb").read()).hexdigest()[:16] for f in
        ("ne_50m_admin_0_countries", "ne_10m_admin_1_states_provinces", "ne_10m_populated_places", "ne_10m_ports")}
json.dump({"kaynak": "Natural Earth (naturalearthdata.com), github.com/nvkelso/natural-earth-vector master", "lisans": "Kamu malı (public domain)",
           "not": "Ülke nüfus/GSYH alanları Natural Earth'ün 2019 tahminidir; ekonomik veri değil, coğrafi referanstır.", "sha256_16": ozet,
           "ulke": len(U["features"]), "bolge_ulke": len(grup), "bolge": sum(len(v) for v in grup.values()), "sehir": len(seh), "liman": len(lim)},
          open(f"{OUT}/KAYNAK.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("tamam", len(U["features"]), len(grup), len(seh), len(lim))

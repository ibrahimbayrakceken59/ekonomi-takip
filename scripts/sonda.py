"""Sonda: PortWatch servis adları (salt okuma)."""
import requests, pathlib, json
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
r = requests.get("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services", params={"f": "json"}, timeout=60)
ad = [s["name"] for s in r.json().get("services", [])]
out.append(f"servis sayısı {len(ad)}"); out += [a for a in ad if any(k in a.lower() for k in ("choke", "port", "daily", "trade"))]
for s in [a for a in ad if "choke" in a.lower()][:4]:
    q = requests.get(f"https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/{s}/FeatureServer/0/query",
                     params={"where": "1=1", "outFields": "*", "resultRecordCount": "1", "orderByFields": "date DESC", "f": "json"}, timeout=60).json()
    out.append(f"== {s}: {json.dumps(q)[:400]}")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

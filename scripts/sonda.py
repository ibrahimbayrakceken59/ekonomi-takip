"""Sonda: PortWatch yeni günlük servisleri (salt okuma)."""
import requests, pathlib, json
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
B = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services"
ad = [s["name"] for s in requests.get(B, params={"f": "json"}, timeout=60).json()["services"]]
out.append("tüm adlar: " + ", ".join(ad))
for s in ["Daily_Regional_Data", "Daily_Trade_Data_WLD", "Daily_Trade_Data_REG", "Daily_Ports_Data", "Daily_Chokepoints_Data"]:
    m = requests.get(f"{B}/{s}/FeatureServer/0", params={"f": "json"}, timeout=60).json()
    alan = [f["name"] for f in m.get("fields", [])][:25]
    q = requests.get(f"{B}/{s}/FeatureServer/0/query", params={"where": "1=1", "outFields": "*", "resultRecordCount": "1", "f": "json"}, timeout=60).json()
    out.append(f"== {s}: alanlar={alan} | örnek={json.dumps(q.get('features', q))[:300]}")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

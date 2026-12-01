"""Sonda: Opet fiyat arşivi parametreleri (salt okuma)."""
import requests, pathlib, time, json
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
H = {"User-Agent": "Mozilla/5.0", "Accept": "application/json", "Origin": "https://www.opet.com.tr", "Referer": "https://www.opet.com.tr/"}
U = "https://api.opet.com.tr/api/fuelprices/prices/archive"
g = requests.get("https://api.opet.com.tr/api/fuelprices/prices", params={"ProvinceCode": "34"}, headers=H, timeout=40).json()
ilce = [(x["districtCode"], x["districtName"]) for x in g][:3]; out.append(f"ilçeler: {ilce}")
dc = ilce[0][0]
for prm in [{"DistrictCode": dc, "StartDate": "2024-01-01", "EndDate": "2024-01-31"},
            {"districtCode": dc, "startDate": "2024-01-01", "endDate": "2024-01-31"},
            {"DistrictCode": dc, "StartDate": "2016-01-01", "EndDate": "2016-12-31"},
            {"DistrictCode": dc, "StartDate": "2010-01-01", "EndDate": "2010-01-31"},
            {"DistrictCode": dc}]:
    r = requests.get(U, params=prm, headers=H, timeout=60)
    t = r.text; out.append(f"== {prm}: {r.status_code} {len(t)}B | {t[:600]}")
    time.sleep(1.5)
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

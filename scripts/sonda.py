"""Sonda: Türkiye akaryakıt fiyat arşivi uç noktaları (salt okuma)."""
import requests, pathlib, time
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
H = {"User-Agent": "Mozilla/5.0", "Accept": "application/json, text/plain, */*", "Origin": "https://www.opet.com.tr", "Referer": "https://www.opet.com.tr/"}
def t(ad, u, **kw):
    try:
        r = requests.get(u, headers=H, timeout=40, **kw); out.append(f"== {ad}: {r.status_code} {len(r.text)}B | {r.text[:300].replace(chr(10),' ')}")
    except Exception as e: out.append(f"== {ad}: HATA {type(e).__name__}")
    time.sleep(1.5)
t("opet_guncel", "https://api.opet.com.tr/api/fuelprices/prices", params={"ProvinceCode": "34"})
for yol in ["prices/archive", "prices/archives", "archive", "prices/history", "pricearchive"]:
    t(f"opet_{yol}", f"https://api.opet.com.tr/api/fuelprices/{yol}", params={"ProvinceCode": "34", "StartDate": "2024-01-01", "EndDate": "2024-01-31"})
t("opet_arsiv_sayfa", "https://www.opet.com.tr/akaryakit-fiyatlari-arsivi")
t("po_arsiv", "https://www.petrolofisi.com.tr/arsiv-fiyatlari")
t("shell_tr", "https://www.turkiyeshell.com/pompatest/pompa-fiyatlari")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

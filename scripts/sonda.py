"""Sonda: isyatirim kayıt alanları (düzeltilmemiş fiyat var mı)."""
import pathlib, json, requests
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
r = requests.get("https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil", params={"hisse": "ALVES", "startdate": "26-02-2024", "enddate": "08-03-2024"}, headers=UA, timeout=60)
v = r.json()["value"]
out = [json.dumps(v[0], ensure_ascii=False), json.dumps(v[1], ensure_ascii=False), json.dumps(v[-1], ensure_ascii=False)]
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

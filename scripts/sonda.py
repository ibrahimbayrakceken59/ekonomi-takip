"""Sonda: İş Yatırım mali tablo servisi ve hisse listesi."""
import pathlib, re, requests
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
B = "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/MaliTablo"
for grp in ("XI_29", "UFRS"):
    try:
        r = requests.get(B, params={"companyCode": "THYAO", "exchange": "TRY", "financialGroup": grp, "year1": 2025, "period1": 9, "year2": 2025, "period2": 6,
                                    "year3": 2025, "period3": 3, "year4": 2024, "period4": 12}, headers=UA, timeout=60)
        v = r.json().get("value", [])
        out.append(f"{grp}: {r.status_code} {len(v)} kalem")
        for x in v:
            if re.search(r"(?i)dönem kar|net kar|ana ortaklık", str(x.get("itemDescTr", ""))):
                out.append(f"   {x}")
    except Exception as e:
        out.append(f"{grp}: {e}")
try:
    h = requests.get("https://www.isyatirim.com.tr/tr-tr/analiz/hisse/Sayfalar/Temel-Degerler-Ve-Oranlar.aspx", headers=UA, timeout=60).text
    kod = sorted(set(re.findall(r'hisse=([A-Z0-9]{3,6})', h)))
    out.append(f"liste: {len(kod)} kod, örnek {kod[:15]}")
except Exception as e:
    out.append(f"liste: {e}")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

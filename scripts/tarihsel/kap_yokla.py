"""KAP erişim yoklaması: robots.txt + herkese açık bildirim sorgu uç noktaları. Bot koruması/engel varsa aşılmaz, yalnız kaydedilir."""
import os, json, requests
from urllib.robotparser import RobotFileParser
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36", "Accept": "application/json, text/plain, */*"}
os.makedirs("sonuc/kap", exist_ok=True); out = {}
rb = requests.get("https://www.kap.org.tr/robots.txt", headers=UA, timeout=30)
out["robots"] = {"durum": rb.status_code, "metin": rb.text[:1500]}
rp = RobotFileParser(); rp.parse(rb.text.splitlines() if rb.status_code == 200 else [])
denemeler = [
  ("POST", "https://www.kap.org.tr/tr/api/memberDisclosureQuery", {"fromDate": "2025-11-01", "toDate": "2025-11-12", "disclosureClass": "FR", "subjectList": [], "mkkMemberOidList": [], "bdkMemberOidList": [], "inactiveMkkMemberOidList": [], "isLate": "", "mainSector": "", "sector": "", "subSector": "", "marketOidList": [], "index": "", "bdkReview": "", "srcCategory": "", "discIndex": [], "fromSrc": False, "year": "", "term": "", "ruleType": "", "period": "", "fromLastDays": ""}),
  ("GET", "https://www.kap.org.tr/tr/api/disclosure/list/main", None),
  ("GET", "https://www.kap.org.tr/tr/bildirim-sorgu", None),
]
for yontem, url, govde in denemeler:
    izin = rp.can_fetch(UA["User-Agent"], url) if rb.status_code == 200 else None
    k = {"robots_izin": izin}
    if izin is False: out[url] = k; continue
    try:
        r = requests.post(url, json=govde, headers=UA, timeout=60) if yontem == "POST" else requests.get(url, headers=UA, timeout=60)
        k.update(durum=r.status_code, tur=r.headers.get("content-type"), boy=len(r.content), bas=r.text[:600])
    except Exception as e:
        k["hata"] = repr(e)
    out[url] = k
json.dump(out, open("sonuc/kap/yokla.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1)[:4000])

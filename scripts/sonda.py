"""Resmî Gazete ve ilgili kamu kaynaklarına GitHub'dan erişim sondası."""
import requests, time, pathlib, re
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "tr-TR,tr;q=0.9"}
HEDEF = {
 "rg_ana": "https://www.resmigazete.gov.tr/",
 "rg_gun": "https://www.resmigazete.gov.tr/eskiler/2026/11/20261127.htm",
 "rg_arsiv_gun": "https://www.resmigazete.gov.tr/eskiler/2025/12/20251231.htm",
 "mevzuat": "https://www.mevzuat.gov.tr/",
 "gib": "https://www.gib.gov.tr/",
 "ticaret": "https://ticaret.gov.tr/",
 "gumruk_esatis": "https://esatis.ticaret.gov.tr/",
 "uyap_esatis": "https://esatis.uyap.gov.tr/",
}
out = []
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True)
for ad, url in HEDEF.items():
    try:
        r = requests.get(url, headers=UA, timeout=25)
        t = r.text
        (p / f"{ad}.html").write_text(t[:300000], encoding="utf-8", errors="ignore")
        bas = re.search(r"<title>(.*?)</title>", t, re.S | re.I)
        out.append(f"{ad}\t{r.status_code}\t{len(t)}B\t{(bas.group(1).strip()[:80] if bas else '-')}\t{r.url}")
    except Exception as e:
        out.append(f"{ad}\tHATA\t{type(e).__name__}: {str(e)[:120]}")
    time.sleep(2)
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

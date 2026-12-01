"""Sonda: kazanç araştırması kaynaklarına erişim (salt okuma, belgelenmiş/herkese açık adresler).
Her kaynak için HTTP durumu, boyut, bulunan veri bağlantıları. Engel aşılmaya çalışılmaz."""
import json, pathlib, re
import requests

p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}


def dene(ad, url, method="GET", desen=None, **kw):
    try:
        r = requests.request(method, url, headers={**UA, **kw.pop("headers", {})}, timeout=60, **kw)
        s = f"{ad}: HTTP {r.status_code}, {len(r.content)} bayt, tür={r.headers.get('content-type','')[:40]}"
        if desen and r.ok:
            bul = sorted(set(re.findall(desen, r.text)))[:25]
            s += f"\n   bağlantılar: {bul}"
        if r.ok and "json" in r.headers.get("content-type", ""):
            s += f"\n   örnek: {r.text[:300]}"
        out.append(s); return r
    except Exception as e:
        out.append(f"{ad}: HATA {type(e).__name__} {str(e)[:150]}")


dene("JKP ana", "https://jkpfactors.com/", desen=r'href="([^"]+)"')
dene("JKP veri", "https://jkpfactors.com/data", desen=r'href="([^"]+)"')
dene("OAP veri", "https://www.openassetpricing.com/data/", desen=r'href="([^"]*(?:drive|zip|csv|github)[^"]*)"')
dene("OAP github", "https://api.github.com/repos/OpenSourceAP/CrossSection")
dene("AQR veri", "https://www.aqr.com/Insights/Datasets", desen=r'href="(/Insights/Datasets/[^"]+)"')
dene("French kütüphane", "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html", desen=r'href="(ftp/[^"]*(?:Emerging|Developed|International)[^"]*_CSV\.zip)"')
dene("French EM 5 faktör", "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/Emerging_5_Factors_CSV.zip")
dene("CFTC tarihsel", "https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm", desen=r'href="([^"]+\.zip)"')
dene("ALFRED", "https://alfred.stlouisfed.org/series?seid=GDP")
dene("EIA açık veri", "https://api.eia.gov/v2/?api_key=DEMO_KEY")
dene("BIS veri", "https://data.bis.org/")
dene("TEFAS geçmiş", "https://www.tefas.gov.tr/api/DB/BindHistoryInfo", method="POST",
     data={"fontip": "YAT", "bastarih": "01.11.2026", "bittarih": "05.11.2026", "fonkod": "TTE"},
     headers={"Origin": "https://www.tefas.gov.tr", "Referer": "https://www.tefas.gov.tr/TarihselVeriler.aspx", "X-Requested-With": "XMLHttpRequest"})
dene("TEFAS sayfa", "https://www.tefas.gov.tr/TarihselVeriler.aspx")
dene("KAP ana", "https://www.kap.org.tr/tr/")
dene("halkarz.com", "https://halkarz.com/", desen=r'href="(https://halkarz\.com/[^"]+)"')
dene("Yahoo IPO örnek (DSTKF.IS)", "https://query1.finance.yahoo.com/v8/finance/chart/DSTKF.IS?range=max&interval=1d")
dene("Cboe strateji endeksleri", "https://www.cboe.com/us/indices/benchmark_indices/", desen=r'href="([^"]+\.csv)"')
dene("VIOP/Borsa İstanbul veri", "https://www.borsaistanbul.com/tr/sayfa/2369/gunluk-bultenler", desen=r'href="([^"]+(?:zip|csv|xls)[^"]*)"')
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

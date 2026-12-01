"""FOMC planlı toplantı karar tarihleri (2000–2026) -> sonuc/fomc_tarih.csv.
Birincil: eco3min.fr kayıt CSV'si. Yedek: federalreserve.gov yıllık tarih sayfaları."""
import io, os, re
import pandas as pd, requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}
os.makedirs("sonuc", exist_ok=True)
log = []


def eco3min():
    u = "https://eco3min.fr/en/every-fomc-rate-decision-since-1990/"
    h = requests.get(u, headers=UA, timeout=60).text
    linkler = re.findall(r'href="([^"]+\.csv[^"]*)"', h)
    log.append(f"eco3min csv linkleri: {linkler[:5]}")
    for l in linkler:
        if l.startswith("/"):
            l = "https://eco3min.fr" + l
        try:
            d = pd.read_csv(io.StringIO(requests.get(l, headers=UA, timeout=60).text))
            log.append(f"{l}: {d.shape} {list(d.columns)[:12]}")
            return d
        except Exception as e:
            log.append(f"{l}: {e}")
    return None


def fed():
    ay = {m: i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                       "September", "October", "November", "December"], 1)}
    out = []
    for y in range(2000, 2021):
        try:
            h = requests.get(f"https://www.federalreserve.gov/monetarypolicy/fomchistorical{y}.htm", headers=UA, timeout=60).text
        except Exception as e:
            log.append(f"fed {y}: {e}"); continue
        for m, gun in re.findall(r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}(?:-\d{1,2})?)\s+Meeting", h):
            son = int(gun.split("-")[-1])
            out.append({"tarih": f"{y}-{ay[m]:02d}-{son:02d}", "kaynak": "fed"})
        log.append(f"fed {y}: toplam {len(out)}")
    h = requests.get("https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm", headers=UA, timeout=60).text
    for blok in re.split(r'<h4>', h):
        yy = re.search(r"(20\d\d) FOMC Meetings", blok)
        if not yy:
            continue
        for m, gun in re.findall(r'fomc-meeting__month[^>]*>\s*<strong>(\w+)(?:/\w+)?</strong>.*?fomc-meeting__date[^>]*>(\d{1,2}(?:-\d{1,2})?)\*?<', blok, re.S):
            if m in ay:
                out.append({"tarih": f"{yy.group(1)}-{ay[m]:02d}-{int(gun.split('-')[-1]):02d}", "kaynak": "fed"})
    return pd.DataFrame(out).drop_duplicates("tarih").sort_values("tarih")


d = eco3min()
if d is not None:
    d.to_csv("sonuc/fomc_eco3min.csv", index=False)
f = fed()
f.to_csv("sonuc/fomc_fed.csv", index=False)
log.append(f"fed toplam {len(f)}; yıl başına: {f['tarih'].str[:4].value_counts().sort_index().to_dict() if len(f) else {}}")
open("sonuc/fomc_log.txt", "w").write("\n".join(log))
print("\n".join(log))

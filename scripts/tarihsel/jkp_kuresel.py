"""JKP tüm ülkeler tema getirileri + ülke piyasa büyüklüğü (market_equity faktör dosyasından değil, tema dosyası) -> sonuc/jkp/."""
import io, os, zipfile, requests, json
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
B = "https://data.jkpfactors.com/public/"; os.makedirs("sonuc/jkp", exist_ok=True); log = []
a = requests.get(B + "availability.json", headers=UA, timeout=60).json()
ulkeler = [k for k in a["factors"] if len(k) == 3]
log.append(f"ülke sayısı {len(ulkeler)}")
for d in ["[all_countries]_[all_themes]_[monthly]_[vw_cap]", "[developed]_[all_themes]_[monthly]_[vw_cap]",
          "[all_countries]_[mkt]_[monthly]_[vw_cap]", "[all_countries]_[market_equity]_[monthly]_[vw_cap]"]:
    u = B + d.replace("[", "%5B").replace("]", "%5D") + ".zip"
    r = requests.get(u, headers=UA, timeout=600); log.append(f"{d}: {r.status_code} {len(r.content)}")
    if r.ok:
        z = zipfile.ZipFile(io.BytesIO(r.content))
        for n in z.namelist():
            open("sonuc/jkp/" + d.replace("[", "").replace("]", "") + ".csv", "wb").write(z.read(n))
json.dump(a["dropdown_options"], open("sonuc/jkp/dropdown.json", "w"))
open("sonuc/jkp/log_kuresel.txt", "w").write("\n".join(log)); print("\n".join(log))

"""JKP (Jensen–Kelly–Pedersen) ülke faktör getirileri: Türkiye ve gelişen piyasalar -> sonuc/jkp/. CC BY-NC 4.0."""
import io, os, zipfile, requests
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
B = "https://data.jkpfactors.com/public/"
os.makedirs("sonuc/jkp", exist_ok=True); log = []
dosyalar = ["[tur]_[all_factors]_[monthly]_[vw_cap]", "[tur]_[all_factors]_[monthly]_[ew]",
            "[tur]_[all_themes]_[monthly]_[vw_cap]", "[emerging]_[all_themes]_[monthly]_[vw_cap]",
            "[emerging]_[all_factors]_[monthly]_[vw_cap]", "portfolios/[tur]_[all_factors]_[monthly]_[vw_cap]"]
for d in dosyalar:
    for fmt in ("zip", "parquet"):
        u = B + d.replace("[", "%5B").replace("]", "%5D") + "." + fmt
        try:
            r = requests.get(u, headers=UA, timeout=300)
        except Exception as e:
            log.append(f"{d}.{fmt}: {e}"); continue
        log.append(f"{d}.{fmt}: {r.status_code} {len(r.content)}")
        if r.ok:
            ad = d.replace("/", "__").replace("[", "").replace("]", "")
            if fmt == "zip":
                z = zipfile.ZipFile(io.BytesIO(r.content))
                for n in z.namelist():
                    open(f"sonuc/jkp/{ad}.csv", "wb").write(z.read(n)); log.append(f"  -> {n}")
            else:
                open(f"sonuc/jkp/{ad}.parquet", "wb").write(r.content)
            break
open("sonuc/jkp/log.txt", "w").write("\n".join(log)); print("\n".join(log))

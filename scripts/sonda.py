"""Sonda: JKP faktör dosyası adres deseni (sayfa JS paketinden), deneme indirmesi."""
import pathlib, re, requests
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
h = requests.get("https://jkpfactors.com/data", headers=UA, timeout=60).text
js = sorted(set(re.findall(r'https://jkpfactors\.com/build/assets/[^"\']+\.js', h)))
out.append(f"js: {js}")
for u in js:
    t = requests.get(u, headers=UA, timeout=60).text
    for m in sorted(set(re.findall(r'[^"\'`\s]{0,80}(?:data\.jkpfactors|public/|\.zip|\.parquet)[^"\'`\s]{0,120}', t)))[:40]:
        out.append(f"{u.split('/')[-1]}: {m}")
# sayfadaki gömülü yapılandırma
for m in sorted(set(re.findall(r'[^"\'\s<>]{0,60}(?:public/|\.zip)[^"\'\s<>]{0,100}', h)))[:40]:
    out.append(f"html: {m}")
for aday in ["https://data.jkpfactors.com/public/[TUR]_[all_factors]_[monthly]_[vw_cap].zip",
             "https://data.jkpfactors.com/public/TUR/all_factors/monthly/vw_cap.zip"]:
    try:
        r = requests.get(aday, headers=UA, timeout=60); out.append(f"aday {aday}: {r.status_code} {len(r.content)}")
    except Exception as e:
        out.append(f"aday {aday}: {e}")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

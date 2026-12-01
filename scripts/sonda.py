"""Sonda: JKP availability.json ve dosya yolu kurgusu."""
import pathlib, re, requests, json
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
h = requests.get("https://jkpfactors.com/data", headers=UA, timeout=60).text
i = h.find("s3BaseUrl")
for m in re.finditer(r"(path|file)\s*=", h):
    out.append("kod: " + h[max(0, m.start()-400):m.start()+500].replace("\n", " ")[:900]); 
    if len(out) > 6: break
a = requests.get("https://data.jkpfactors.com/public/availability.json", headers=UA, timeout=60)
out.append(f"availability {a.status_code} {len(a.content)}: {a.text[:1500]}")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

"""Sonda: JKP name() fonksiyonu ve availability anahtarları."""
import pathlib, re, requests, json
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
h = requests.get("https://jkpfactors.com/data", headers=UA, timeout=60).text
for m in re.finditer(r"function name\(|const name\s*=|name = \(", h):
    out.append("name: " + h[m.start():m.start()+700].replace("\n", " "))
a = requests.get("https://data.jkpfactors.com/public/availability.json", headers=UA, timeout=60).json()
out.append(f"üst anahtarlar: {list(a.keys())}")
for k, v in a.items():
    if isinstance(v, dict):
        out.append(f"{k}: alt anahtarlar {list(v.keys())[:60]}")
s = json.dumps(a)
for m in re.finditer(r'.{0,80}(tur|TUR|Turkey|turkey).{0,80}', s):
    out.append("tr: " + m.group(0)); 
    if len(out) > 40: break
for m in re.finditer(r'<option[^>]*value="([^"]+)"[^>]*>([^<]{0,40})', h):
    if any(x in m.group(2) for x in ("Turk", "Türk", "Emerging", "World", "Monthly", "Capped")):
        out.append(f"option {m.group(1)} = {m.group(2)}")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

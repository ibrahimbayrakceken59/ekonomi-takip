"""Sonda: TEFAS sayfasının JS paketlerinden API uç noktalarını bul; adayları dene."""
import pathlib, re, requests
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
for sayfa in ("https://www.tefas.gov.tr/", "https://www.tefas.gov.tr/TarihselVeriler.aspx"):
    h = requests.get(sayfa, headers=UA, timeout=40).text
    out.append(f"{sayfa}: {h[:600]!r}")
    js = sorted(set(re.findall(r'(?:src|href)="([^"]+\.js[^"]*)"', h)))
    out.append(f"js: {js}")
    for u in js[:8]:
        if u.startswith("/"): u = "https://www.tefas.gov.tr" + u
        elif not u.startswith("http"): u = "https://www.tefas.gov.tr/" + u
        try:
            t = requests.get(u, headers=UA, timeout=40).text
            for m in sorted(set(re.findall(r'["\'`](/?api/[A-Za-z0-9_/\-\.]{3,80})["\'`]', t)))[:40]:
                out.append(f"  {u.split('/')[-1][:30]}: {m}")
            for m in sorted(set(re.findall(r'https?://[a-z0-9\.\-]+(?:/[A-Za-z0-9_\-]+){0,3}', t)))[:30]:
                out.append(f"  url: {m}")
        except Exception as e:
            out.append(f"  {u}: {e}")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

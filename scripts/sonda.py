"""Sonda: BPP Dataverse dosya listeleri (salt okuma)."""
import requests, pathlib, time, io, zipfile
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
for doi in ["doi:10.7910/DVN/HHHM5E", "doi:10.7910/DVN/NV26Z6", "doi:10.7910/DVN/NY7IP4", "doi:10.7910/DVN/IAH6Z6", "doi:10.7910/DVN/XXOUHF"]:
    r = requests.get("https://dataverse.harvard.edu/api/datasets/:persistentId/", params={"persistentId": doi}, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0 Safari/537.36", "Accept": "application/json"}, timeout=60)
    try:
        v = r.json()["data"]["latestVersion"]; out.append(f"== {doi} lisans={v.get('license', {}).get('name') if isinstance(v.get('license'), dict) else v.get('license')} terms={str(v.get('termsOfUse',''))[:80]}")
        for f in v["files"][:25]:
            df = f["dataFile"]; out.append(f"   {df.get('filename')} | {df.get('filesize',0)/1e6:.1f} MB | id={df.get('id')} | kısıtlı={f.get('restricted')}")
    except Exception as e: out.append(f"== {doi}: {r.status_code} {e}")
    time.sleep(1)
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

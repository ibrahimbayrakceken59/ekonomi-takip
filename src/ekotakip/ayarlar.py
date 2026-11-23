import csv, yaml
from . import CONFIG

def ayarlar():
    return yaml.safe_load(open(CONFIG / "settings.yaml", encoding="utf-8"))

def degiskenler():
    rows = list(csv.DictReader(open(CONFIG / "variables.csv", encoding="utf-8")))
    for r in rows:
        r["no"] = int(r["no"]); r["katman"] = int(r["katman"]); r["isaret"] = int(r["isaret"] or 0)
    return rows

def evds_eslesme():
    """İlk çalıştırmada keşfedilen EVDS kodları (config/evds_kodlar.csv) varsa onları döndürür."""
    p = CONFIG / "evds_kodlar.csv"
    if not p.exists():
        return {}
    return {int(r["no"]): r["kod"] for r in csv.DictReader(open(p, encoding="utf-8")) if r.get("kod")}

"""TCMB EVDS 3 web servisi. Ücretsiz kişisel API anahtarı gerekir (EVDS_API_KEY).
İstek başına en fazla 150 gözlem döndüğü için tarih aralığı parçalara bölünür."""
import os, re, time, requests, pandas as pd
from datetime import datetime, timedelta
from urllib.parse import urlencode

BASE = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"

def _anahtar():
    k = os.environ.get("EVDS_API_KEY", "")
    if not k:
        raise RuntimeError("EVDS_API_KEY tanımlı değil")
    return k

def _get(endpoint, params):
    url = BASE + endpoint + urlencode(params)
    hata = ""
    for deneme in range(3):
        try:
            r = requests.get(url, headers={"key": _anahtar()}, timeout=(15, 90))
            if r.status_code == 200:
                return r.json()
            hata = f"HTTP {r.status_code}"
        except requests.RequestException as e:          # zaman aşımı ve bağlantı kopması da yeniden denenir
            hata = type(e).__name__
        time.sleep(5 * (deneme + 1))
    raise RuntimeError(f"EVDS {hata}")

def _tarih(s):
    s = str(s).strip()
    for f in ("%d-%m-%Y", "%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(s, f)
        except ValueError:
            pass
    m = re.match(r"^(\d{4})-(\d{1,2})$", s)            # aylık: 2026-10
    if m:
        return datetime(int(m[1]), int(m[2]), 1)
    m = re.match(r"^(\d{4})-Q(\d)$", s)                 # çeyreklik
    if m:
        return datetime(int(m[1]), 3 * int(m[2]) - 2, 1)
    m = re.match(r"^(\d{4})$", s)
    if m:
        return datetime(int(m[1]), 1, 1)
    return None

def evds_cek(kod, baslangic, gunluk=True):
    bas = datetime.strptime(baslangic, "%Y-%m-%d"); son = datetime.now()
    adim = timedelta(days=140 if gunluk else 365 * 10)
    kolon = kod.replace(".", "_")
    veriler = {}
    t = bas
    while t <= son:
        t2 = min(t + adim, son)
        js = _get("", {"series": kod, "startDate": t.strftime("%d-%m-%Y"), "endDate": t2.strftime("%d-%m-%Y"),
                       "type": "json", "formulas": "", "frequency": "", "aggregationTypes": ""})
        for it in js.get("items", []):
            d = _tarih(it.get("Tarih"))
            v = it.get(kolon)
            if d is None or v in (None, "", "ND"):
                continue
            try:
                veriler[d] = float(str(v).replace(",", "."))
            except ValueError:
                pass
        t = t2 + timedelta(days=1)
        time.sleep(0.3)
    return pd.Series(veriler, dtype=float).sort_index()

def metaveri_indir(paralel=8):
    """Tüm veri grupları ve seriler (bir kez, ilk kurulumda). Gruplar paralel indirilir."""
    from concurrent.futures import ThreadPoolExecutor
    gruplar = _get("datagroups/", {"mode": 0, "code": "", "type": "json"})
    kodlar = [str(g.get("DATAGROUP_CODE", "")).strip() for g in gruplar]
    kodlar = [k for k in kodlar if k]

    def grup(kod):
        try:
            liste = _get("serieList/", {"type": "json", "code": kod})
            for s in liste:
                s["DATAGROUP_CODE"] = kod
            return liste
        except Exception:
            return []

    satirlar = []
    with ThreadPoolExecutor(max_workers=paralel) as ex:
        for liste in ex.map(grup, kodlar):
            satirlar.extend(liste)
    return pd.DataFrame(satirlar)

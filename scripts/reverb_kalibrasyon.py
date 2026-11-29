"""Reverb kalibrasyon toplayıcısı (30 Kasım 2026, R1: 'ABD'de kalibrasyon, Türkiye'de uygulama').
Amaç: Akakçe'de yaptığımız 'stok/ilan düşüşünden satış tahmini' yönteminin doğruluğunu,
gerçek satışı ayrıca gösteren bir pazarda ölçmek.
  vekil  = canlı ilan sayısı değişimi (Akakçe'de gözleyebildiğimiz şeyin karşılığı)
  gerçek = 'satıldı' toplamındaki artış + kaybolan ilanların sold/ended ayrımı
Salt okuma, anahtarsız açık API. Kilitli makro/raf modüllerine dokunmaz."""
import requests, time, csv, pathlib, datetime as dt
SORGULAR = ["boss ds-1", "boss bd-2", "ibanez ts9", "big muff pi", "mxr phase 90",
            "fender player stratocaster", "squier classic vibe", "shure sm57",
            "focusrite scarlett 2i2", "roland tr-8s"]
API = "https://api.reverb.com/api/listings"
H = {"Accept-Version": "3.0", "Accept": "application/hal+json", "User-Agent": "EkonomiTakip-Kalibrasyon/1.0"}
D = pathlib.Path("data/reverb"); D.mkdir(parents=True, exist_ok=True)
bugun = dt.datetime.utcnow().strftime("%Y-%m-%d")

def get(u, params=None):
    for _ in range(3):
        try:
            r = requests.get(u, headers=H, params=params, timeout=30)
            if r.status_code == 429: time.sleep(20); continue
            return r
        except requests.RequestException: time.sleep(5)
    return None

# 1) Günlük toplamlar: canlı ilan sayısı (vekil) ve satılmış toplamı (gerçek)
top = D / "toplamlar.csv"; yeni = not top.exists()
with top.open("a", newline="") as f:
    w = csv.writer(f)
    if yeni: w.writerow(["tarih", "sorgu", "canli_toplam", "satilmis_toplam"])
    for q in SORGULAR:
        a = get(API, {"query": q, "per_page": "1"}); time.sleep(1.5)
        s = get(API, {"query": q, "per_page": "1", "show_only_sold": "true"}); time.sleep(1.5)
        ca = a.json().get("total") if a is not None and a.ok else ""
        sa = s.json().get("total") if s is not None and s.ok else ""
        w.writerow([bugun, q, ca, sa])

# 2) İlan kohortu: her sorgunun ilk 50 canlı ilanı; dünkü listede olup bugün olmayanların durumu
izl = D / "izlenen.csv"
eski = {}
if izl.exists():
    with izl.open() as f: eski = {r["id"]: r for r in csv.DictReader(f)}
bugun_gorulen = set()
for q in SORGULAR:
    r = get(API, {"query": q, "per_page": "50"}); time.sleep(1.5)
    if r is None or not r.ok: continue
    for x in r.json().get("listings", []):
        i = str(x["id"]); bugun_gorulen.add(i)
        p = x.get("price") or {}
        if i not in eski:
            eski[i] = {"id": i, "sorgu": q, "fiyat": p.get("amount"), "para": p.get("currency"),
                       "ilk_gorulme": bugun, "son_gorulme": bugun, "durum": "live", "durum_tarihi": ""}
        elif eski[i]["durum"] == "live":
            eski[i]["son_gorulme"] = bugun; eski[i]["fiyat"] = p.get("amount")
kontrol = 0
for i, r in eski.items():
    if r["durum"] == "live" and i not in bugun_gorulen and kontrol < 250:
        d = get(f"{API}/{i}"); time.sleep(1.2); kontrol += 1
        if d is None: continue
        if d.status_code == 404: r["durum"], r["durum_tarihi"] = "silindi", bugun; continue
        if d.ok:
            st = (d.json().get("state") or {}).get("slug", "")
            if st and st != "live": r["durum"], r["durum_tarihi"] = st, bugun
with izl.open("w", newline="") as f:
    alan = ["id", "sorgu", "fiyat", "para", "ilk_gorulme", "son_gorulme", "durum", "durum_tarihi"]
    w = csv.DictWriter(f, fieldnames=alan); w.writeheader(); w.writerows(eski.values())
from collections import Counter
print(bugun, "izlenen:", len(eski), "durumlar:", Counter(r["durum"] for r in eski.values()), "kontrol:", kontrol)

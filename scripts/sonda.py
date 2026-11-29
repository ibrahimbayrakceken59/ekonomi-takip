"""ABD D4 sondası, 2. tur (30 Kasım 2026). Salt okuma; üretime dokunmaz.
Soru: Reverb ilan durumu (sold) ve Discogs ilan sayısı anahtarsız izlenebilir mi?"""
import requests, time, pathlib, json
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
HV = {"Accept-Version": "3.0", "Accept": "application/hal+json", "User-Agent": "EkonomiTakipSonda/1.0"}
def j(u, ad, params=None, h=HV):
    try:
        r = requests.get(u, headers=h, params=params, timeout=30)
        (p / f"{ad}.json").write_text(r.text[:200000], encoding="utf-8")
        out.append(f"== {ad}: {r.status_code} {len(r.text)}B {r.url[:140]}")
        return r.json() if r.ok else {}
    except Exception as e:
        out.append(f"== {ad}: HATA {e!r}"); return {}
# Reverb: aktif ilan alanları
d = j("https://api.reverb.com/api/listings", "rv_aktif", {"query": "boss ds-1", "per_page": "3"})
L = d.get("listings", [])
if L:
    x = L[0]; out.append(f"  alanlar: {sorted(x)[:40]}")
    out.append(f"  durum: {x.get('state')} fiyat: {x.get('price',{}).get('amount')} {x.get('price',{}).get('currency')} olusma: {x.get('created_at')}")
    det = j(f"https://api.reverb.com/api/listings/{x['id']}", "rv_detay")
    out.append(f"  detay durum: {det.get('state')} stok: {det.get('inventory')}")
time.sleep(2)
# Reverb: satılmış ilan filtresi var mı
for prm in [{"state": "sold"}, {"show_only_sold": "true"}, {"sold": "true"}]:
    q = {"query": "boss ds-1", "per_page": "3"}; q.update(prm)
    d = j("https://api.reverb.com/api/listings", f"rv_{list(prm)[0]}", q)
    L = d.get("listings", [])
    out.append(f"  {prm}: toplam {d.get('total')} | ilk durumlar {[ (l.get('state') or {}).get('slug') if isinstance(l.get('state'),dict) else l.get('state') for l in L]}")
    time.sleep(2)
# Reverb: tamamlanmış/satılmış ürün sayfası API'si
j("https://api.reverb.com/api/csps", "rv_csps", {"query": "boss ds-1", "per_page": "2"})
time.sleep(2)
# Discogs: anahtarsız sürüm listesi (sanatçı) + sürüm detayı (have/want topluluk sayıları)
DH = {"User-Agent": "EkonomiTakipSonda/1.0"}
d = j("https://api.discogs.com/artists/45467/releases", "dc_sanatci", {"per_page": "5"}, DH)
out.append(f"  sürüm sayısı: {d.get('pagination',{}).get('items')}")
d = j("https://api.discogs.com/releases/249504", "dc_surum", None, DH)
out.append(f"  community: {d.get('community',{}).get('have')} have / {d.get('community',{}).get('want')} want | num_for_sale {d.get('num_for_sale')} lowest {d.get('lowest_price')}")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

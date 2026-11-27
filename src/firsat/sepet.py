"""SABİT ÜRÜN SEPETİ: aynı ürünleri her gün ürün sayfasından izler (kategori endeksindeki popüler-liste kaymasından bağımsız).

Seçim kuralı (önceden yazılı): bir kategori için sepet ilk kez kurulurken o günün popüler 32 ürün listesinin
ilk `urun_sayisi` ürünü alınır ve SABİT kalır. Bir ürün `pasif_gun` gün üst üste alınamaz ya da teklifsiz kalırsa
PASİF olur; yerine o günün popüler listesinde sepette hiç bulunmamış ilk ürün eklenir. Yeni ürün ayrı bir seridir,
eskisiyle birleştirilmez; eskinin geçmişi silinmez.

Kaydedilen alanlar (gözlem): fiyat (kargo dahil en ucuz), teklif sayısı, sayfadaki satıcı sayısı metni,
listelenen satırlar, listede benzersiz satıcı, stok (alt sınır; "100+" gibi sansürlü değerler işaretlenir),
stoğu belirtilmeyen satır, teslim süresi, HTTP ve ayrıştırma durumu, eksik alanlar.
Stok bilgisi yoksa SIFIR YAZILMAZ (boş kalır).
"""
import json
import re
import time

import numpy as np
import pandas as pd
import requests

from .raf import UA

URUN_SUTUN = ["kategori", "akakce_id", "url", "ad", "marka", "model_kodu", "secim_tarihi", "durum", "pasif_tarihi"]
GOZLEM_SUTUN = ["tarih", "zaman", "kategori", "akakce_id", "http", "ayristirma", "en_dusuk", "en_yuksek",
                "teklif_sayisi", "satici_sayisi_metin", "listelenen_satir", "benzersiz_satici_listede",
                "stok_adet_alt_sinir", "stok_sansurlu_satir", "stok_belirtilmeyen_satir", "teslim_gun_medyan",
                "teslim_gun_maks", "availability", "eksik_alanlar"]


def model_kodu(ad):
    """Ürün adındaki model kodu (harf+rakam içeren, en az 6 karakterlik büyük harfli parça). Bulunamazsa boş."""
    aday = [p for p in re.split(r"[\s(),]+", ad or "") if len(p) >= 6 and re.search(r"\d", p)
            and re.search(r"[A-Z]", p) and p.upper() == p and not re.fullmatch(r"\d+(GB|TB|MHZ|MHz)", p)]
    return aday[0] if aday else ""


def ayristir(html):
    """Ürün sayfası → alan sözlüğü. Bulunamayan alan None (sıfır değil)."""
    o = {k: None for k in GOZLEM_SUTUN[6:]}
    urun = None
    for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            d = json.loads(b)
        except ValueError:
            continue
        for g in d.get("@graph", [d]) if isinstance(d, dict) else []:
            if g.get("@type") == "Product":
                urun = g
    if urun:
        of = urun.get("offers") or {}
        for alan, anahtar in (("en_dusuk", "lowPrice"), ("en_yuksek", "highPrice"), ("teklif_sayisi", "offerCount")):
            try:
                o[alan] = float(of.get(anahtar)) if of.get(anahtar) is not None else None
            except (TypeError, ValueError):
                pass
        o["availability"] = (of.get("availability") or "").rsplit("/", 1)[-1] or None
    m = re.search(r"(\d+)\s*satıcı içinde", html)
    o["satici_sayisi_metin"] = int(m.group(1)) if m else None
    stoklar = re.findall(r'class="stock_v8">([^<]*)<', html)
    teslim = [int(x) for x in re.findall(r'title="Gönderi Süresi">\s*(\d+)\s*iş günü', html)]
    saticilar = set()
    for m in re.finditer(r'class="v_v8">', html):           # satıcı: logo alt metni ya da kalın ad (yaklaşık)
        parca = html[m.end():m.end() + 300]
        a = re.search(r'alt="([^"]+)"', parca) or re.match(r'(?:Satıcı: )?<b>([^<]+)</b>', parca)
        if a:
            saticilar.add(a.group(1).strip())
    if stoklar:
        o["listelenen_satir"] = len(stoklar)
        adet = [re.search(r"(\d+)(\+?)\s*adet", s) for s in stoklar]
        bilinen = [a for a in adet if a]
        o["stok_belirtilmeyen_satir"] = len(adet) - len(bilinen)
        o["stok_sansurlu_satir"] = sum(1 for a in bilinen if a.group(2) == "+")
        o["stok_adet_alt_sinir"] = sum(int(a.group(1)) for a in bilinen) if bilinen else None
    if saticilar:
        o["benzersiz_satici_listede"] = len(saticilar)
    if teslim:
        o["teslim_gun_medyan"] = float(np.median(teslim))
        o["teslim_gun_maks"] = max(teslim)
    eksik = [k for k in ("en_dusuk", "teklif_sayisi", "listelenen_satir", "teslim_gun_medyan") if o[k] is None]
    o["eksik_alanlar"] = ";".join(eksik)
    return o, urun


def cek_urun(url):
    try:
        r = requests.get(url, headers=UA, timeout=30)
        r.encoding = "utf-8"                           # sayfa UTF-8; otomatik algılama yanlış çıkıyor
        if r.status_code != 200:
            return r.status_code, None
        return 200, r.text
    except requests.RequestException:
        return None, None


def sepet_kur(U, populer, kategori, bugun, n=10):
    """Kategori için sepet yoksa ilk n popüler ürünü ekler. `populer`: raf.ayikla çıktısı (url dahil), sıralı."""
    U = U if U is not None and not U.empty else pd.DataFrame(columns=URUN_SUTUN)
    if (U["kategori"] == kategori).any() or not populer:
        return U
    yeni = [{"kategori": kategori, "akakce_id": str(p["id"]), "url": p["url"], "ad": p["ad"], "marka": "",
             "model_kodu": model_kodu(p["ad"]), "secim_tarihi": bugun, "durum": "aktif", "pasif_tarihi": ""}
            for p in populer[:n]]
    return pd.concat([U, pd.DataFrame(yeni)], ignore_index=True)


def gunluk(U, Gz, populer_haritasi, bugun, e, cek_fn=cek_urun, bekle=3):
    """Aktif sepet ürünlerini çeker, gözlem ekler, pasifleştirme ve yerine koyma kuralını uygular."""
    n = e.get("sepet_urun_sayisi", 10)
    pasif_gun = e.get("sepet_pasif_gun", 14)
    zaman = pd.Timestamp.now(tz="Europe/Istanbul").strftime("%Y-%m-%d %H:%M")
    for k, pop in populer_haritasi.items():
        U = sepet_kur(U, pop, k, bugun, n)
    U["akakce_id"] = U["akakce_id"].astype(str)
    bos = U["model_kodu"].isna() | (U["model_kodu"].astype(str).str.strip() == "")
    U.loc[bos, "model_kodu"] = U.loc[bos, "ad"].map(model_kodu)     # yalnızca boş kimlik alanı tamamlanır
    Gz = Gz if Gz is not None and not Gz.empty else pd.DataFrame(columns=GOZLEM_SUTUN)
    Gz = Gz[Gz["tarih"] != bugun]                    # aynı gün tekrar çalışırsa üzerine yaz
    satir = []
    for i, (_, u) in enumerate(U[U["durum"] == "aktif"].iterrows()):
        if i and bekle:
            time.sleep(bekle)
        kod, html = cek_fn(u["url"])
        if html is None:
            satir.append({"tarih": bugun, "zaman": zaman, "kategori": u["kategori"], "akakce_id": u["akakce_id"],
                          "http": kod, "ayristirma": "alinamadi", "eksik_alanlar": "hepsi"})
            continue
        o, urun = ayristir(html)
        if urun and not u.get("marka"):
            U.loc[U["akakce_id"] == u["akakce_id"], "marka"] = ((urun.get("brand") or {}).get("name") or "")
        satir.append({"tarih": bugun, "zaman": zaman, "kategori": u["kategori"], "akakce_id": u["akakce_id"],
                      "http": kod, "ayristirma": "tamam" if urun else "urun_verisi_yok", **o})
    Gz = pd.concat([Gz, pd.DataFrame(satir)], ignore_index=True).reindex(columns=GOZLEM_SUTUN)
    Gz["akakce_id"] = Gz["akakce_id"].astype(str)
    # pasifleştirme: son `pasif_gun` gözlemin hepsi başarısız ya da teklifsizse
    for idx, u in U[U["durum"] == "aktif"].iterrows():
        g = Gz[Gz["akakce_id"] == u["akakce_id"]].sort_values("tarih").tail(pasif_gun)
        basarisiz = (g["ayristirma"] != "tamam") | (pd.to_numeric(g["teklif_sayisi"], errors="coerce").fillna(0) <= 0)
        if len(g) >= pasif_gun and basarisiz.all():
            U.loc[idx, ["durum", "pasif_tarihi"]] = ["pasif", bugun]
            pop = populer_haritasi.get(u["kategori"]) or []
            gorulmus = set(U["akakce_id"])
            yedek = next((p for p in pop if str(p["id"]) not in gorulmus), None)
            if yedek:
                U = pd.concat([U, pd.DataFrame([{"kategori": u["kategori"], "akakce_id": str(yedek["id"]),
                                                 "url": yedek["url"], "ad": yedek["ad"], "marka": "",
                                                 "model_kodu": model_kodu(yedek["ad"]), "secim_tarihi": bugun,
                                                 "durum": "aktif", "pasif_tarihi": ""}])], ignore_index=True)
    return U[URUN_SUTUN], Gz

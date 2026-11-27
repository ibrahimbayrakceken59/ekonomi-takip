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

URUN_SUTUN = ["kategori", "akakce_id", "url", "ad", "marka", "model_kodu", "ozellikler", "secim_tarihi", "durum",
              "pasif_tarihi", "pasif_neden"]
# durum: aktif (her gün) | dusuk_siklik (teklifsiz kaldı: kıtlık gözlemi sansürlenmesin diye haftada bir) | pasif
# pasif_neden: sayfa_yok (404) | teknik (erişim/ayrıştırma) | teklifsiz (dusuk_siklik'e alınır)
GOZLEM_SUTUN = ["tarih", "zaman", "kategori", "akakce_id", "http", "ayristirma", "en_dusuk", "en_yuksek",
                "teklif_sayisi", "satici_sayisi_metin", "listelenen_satir", "benzersiz_satici_listede",
                "stok_adet_alt_sinir", "stok_sansurlu_satir", "stok_belirtilmeyen_satir", "teslim_gun_medyan",
                "teslim_gun_maks", "availability", "en_dusuk_satici", "en_dusuk_stok", "en_dusuk_teslim_gun",
                "ikinci_en_dusuk", "eksik_alanlar"]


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
    satirlar = teklif_satirlari(html)
    if satirlar:
        o["listelenen_satir"] = len(satirlar)
        adet = [re.search(r"(\d+)(\+?)\s*adet", r["stok"] or "") for r in satirlar]
        bilinen = [a for a in adet if a]
        o["stok_belirtilmeyen_satir"] = len(adet) - len(bilinen)
        o["stok_sansurlu_satir"] = sum(1 for a in bilinen if a.group(2) == "+")
        o["stok_adet_alt_sinir"] = sum(int(a.group(1)) for a in bilinen) if bilinen else None
        o["benzersiz_satici_listede"] = len({r["satici"] for r in satirlar if r["satici"]}) or None
        teslim = [r["teslim"] for r in satirlar if r["teslim"] is not None]
        if teslim:
            o["teslim_gun_medyan"] = float(np.median(teslim)); o["teslim_gun_maks"] = max(teslim)
        en = satirlar[0]
        o["en_dusuk_satici"], o["en_dusuk_stok"], o["en_dusuk_teslim_gun"] = en["satici"], en["stok"], en["teslim"]
        o["ikinci_en_dusuk"] = satirlar[1]["fiyat"] if len(satirlar) > 1 else None
    eksik = [k for k in ("en_dusuk", "teklif_sayisi", "listelenen_satir", "teslim_gun_medyan") if o[k] is None]
    o["eksik_alanlar"] = ";".join(eksik)
    return o, urun


def teklif_satirlari(html):
    """Satıcı teklif satırları (fiyat sırasıyla): fiyat, satıcı, stok metni, teslim günü.
    Sayfanın başındaki 'en ucuz' vitrin kutusu listenin ilk satırını tekrar ettiği için ayıklanır."""
    bas = [m.start() for m in re.finditer(r'<span class="pb_v8">', html)]
    out = []
    for i, b in enumerate(bas):
        seg = html[b: bas[i + 1] if i + 1 < len(bas) else b + 3000]
        p = re.search(r'class="pt_v8 ?">([\d\.]+)<i>,(\d+)', seg)
        if not p:
            continue
        st = re.search(r'class="stock_v8">([^<]*)<', seg)
        sa = re.search(r'class="v_v8">(?:Satıcı: )?(?:<img[^>]*alt="([^"]+)"|<b>([^<]+)</b>)', seg)
        td = re.search(r'title="Gönderi Süresi">\s*(\d+)', seg)
        out.append({"fiyat": float(p.group(1).replace(".", "") + "." + p.group(2)),
                    "stok": re.sub(r"\s+", " ", st.group(1)).strip() if st else None,
                    "satici": (sa.group(1) or sa.group(2)).strip() if sa else None,
                    "teslim": int(td.group(1)) if td else None})
    if len(out) > 1 and (out[0]["fiyat"], out[0]["satici"]) == (out[1]["fiyat"], out[1]["satici"]):
        out = out[1:]                                    # vitrin kutusu
    return out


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
             "model_kodu": model_kodu(p["ad"]), "ozellikler": "", "secim_tarihi": bugun, "durum": "aktif",
             "pasif_tarihi": "", "pasif_neden": ""}
            for p in populer[:n]]
    return pd.concat([U, pd.DataFrame(yeni)], ignore_index=True)


def gunluk(U, Gz, populer_haritasi, bugun, e, cek_fn=cek_urun, bekle=3):
    """Aktif sepet ürünlerini çeker, gözlem ekler, pasifleştirme ve yerine koyma kuralını uygular."""
    n = e.get("sepet_urun_sayisi", 10)
    pasif_gun = e.get("sepet_pasif_gun", 14)
    zaman = pd.Timestamp.now(tz="Europe/Istanbul").strftime("%Y-%m-%d %H:%M")
    for k, pop in populer_haritasi.items():
        U = sepet_kur(U, pop, k, bugun, n)
    U = U.reindex(columns=URUN_SUTUN)
    U["akakce_id"] = U["akakce_id"].astype(str)
    for c in ("ozellikler", "pasif_neden", "marka"):
        U[c] = U[c].fillna("").astype(str)
    bos = U["model_kodu"].isna() | (U["model_kodu"].astype(str).str.strip() == "")
    U.loc[bos, "model_kodu"] = U.loc[bos, "ad"].map(model_kodu)     # yalnızca boş kimlik alanı tamamlanır
    Gz = Gz if Gz is not None and not Gz.empty else pd.DataFrame(columns=GOZLEM_SUTUN)
    Gz = Gz[Gz["tarih"] != bugun]                    # aynı gün tekrar çalışırsa üzerine yaz
    satir = []
    son_gozlem = Gz.groupby("akakce_id")["tarih"].max() if not Gz.empty else pd.Series(dtype=object)
    haftalik = U["durum"].eq("dusuk_siklik") & U["akakce_id"].map(
        lambda x: x not in son_gozlem or (pd.Timestamp(bugun) - pd.Timestamp(son_gozlem[x])).days >= 7)
    izlenen = U[U["durum"].eq("aktif") | haftalik]
    for i, (_, u) in enumerate(izlenen.iterrows()):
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
        if urun and not u.get("ozellikler"):                 # kapasite, frekans, bellek vb. teknik varyant (kimlik)
            oz = {p.get("name"): p.get("value") for p in (urun.get("additionalProperty") or []) if p.get("name")}
            U.loc[U["akakce_id"] == u["akakce_id"], "ozellikler"] = json.dumps(oz, ensure_ascii=False)
        satir.append({"tarih": bugun, "zaman": zaman, "kategori": u["kategori"], "akakce_id": u["akakce_id"],
                      "http": kod, "ayristirma": "tamam" if urun else "urun_verisi_yok", **o})
    Gz = pd.concat([Gz, pd.DataFrame(satir)], ignore_index=True).reindex(columns=GOZLEM_SUTUN)
    Gz["akakce_id"] = Gz["akakce_id"].astype(str)
    # pasifleştirme: son `pasif_gun` gözlemin hepsi başarısız ya da teklifsizse
    for idx, u in U[U["durum"] == "aktif"].iterrows():
        g = Gz[Gz["akakce_id"] == u["akakce_id"]].sort_values("tarih").tail(pasif_gun)
        basarisiz = (g["ayristirma"] != "tamam") | (pd.to_numeric(g["teklif_sayisi"], errors="coerce").fillna(0) <= 0)
        if len(g) >= pasif_gun and basarisiz.all():
            http = pd.to_numeric(g["http"], errors="coerce")
            if (http == 404).all():
                neden, yeni_durum = "sayfa_yok", "pasif"
            elif (g["ayristirma"] == "tamam").all():
                neden, yeni_durum = "teklifsiz", "dusuk_siklik"     # kıtlık olabilir: haftalık izlemeye devam
            else:
                neden, yeni_durum = "teknik", "pasif"
            U.loc[idx, ["durum", "pasif_tarihi", "pasif_neden"]] = [yeni_durum, bugun, neden]
            pop = populer_haritasi.get(u["kategori"]) or []
            gorulmus = set(U["akakce_id"])
            yedek = next((p for p in pop if str(p["id"]) not in gorulmus), None)
            if yedek:
                U = pd.concat([U, pd.DataFrame([{"kategori": u["kategori"], "akakce_id": str(yedek["id"]),
                                                 "url": yedek["url"], "ad": yedek["ad"], "marka": "",
                                                 "model_kodu": model_kodu(yedek["ad"]), "ozellikler": "",
                                                 "secim_tarihi": bugun, "durum": "aktif", "pasif_tarihi": "",
                                                 "pasif_neden": ""}])], ignore_index=True)
    return U[URUN_SUTUN], Gz

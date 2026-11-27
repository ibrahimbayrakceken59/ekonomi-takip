"""RAF FİYATI: zincirin SONU. Türkiye'deki mağaza fiyatlarını (Akakçe kategori sayfaları) her gün kaydeder.

Neden: radar zincirin başını (üretici hisseleri) izliyor. Stoklama kararı için asıl soru şu:
"Baş yükselmiş ama Türkiye'de raf henüz yükselmemiş mi?" Raf zaten yükselmişse fırsat kaçmıştır.

Yöntem
- Her kategori sayfasındaki popüler ~32 ürünün en düşük fiyatı (sayfadaki schema.org verisi) kaydedilir.
- Kategori endeksi zincirleme hesaplanır: iki ardışık kayıtta ikisinde de bulunan ürünlerin
  fiyat değişiminin medyanı alınır ve toplanır. Popüler listesi değişse bile aynı ürün aynı ürünle kıyaslanır.
- Endeks hem TL hem dolar cinsinden tutulur. Dolar endeksi kur etkisini ayıklar: TL'deki artış
  sadece kurdan mı, yoksa malın kendisi mi pahalanıyor?
- Geçmiş yok: kayıt ilk çalıştırmadan itibaren birikir. 30 günden az veride durum "veri birikiyor" olur ve 30 günlük değişim hesaplanmaz.
"""
import json
import re
import sqlite3
import time

import numpy as np
import pandas as pd
import requests

KAYNAK = "https://www.akakce.com/{kat}.html"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0 Safari/537.36", "Accept-Language": "tr-TR,tr;q=0.9"}
SUTUN = ["tarih", "kategori", "id", "ad", "fiyat"]


def ayikla(html):
    """Kategori sayfasındaki schema.org ItemList'ten (id, ad, fiyat) listesi."""
    out = []
    for blok in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            d = json.loads(blok)
        except ValueError:
            continue
        for g in d.get("@graph", [d]) if isinstance(d, dict) else []:
            if g.get("@type") != "ItemList":
                continue
            for x in g.get("itemListElement", []):
                it = x.get("item") or {}
                of = it.get("offers") or {}
                fiyat = of.get("price") or of.get("lowPrice")
                m = re.search(r",(\d+)\.html", it.get("url", ""))
                if not (fiyat and m):
                    continue
                try:
                    out.append({"id": m.group(1), "ad": it.get("name", "")[:120], "fiyat": float(fiyat),
                                "url": it.get("url", "")})
                except ValueError:
                    pass
    return out


def cek(kategori):
    """Bir kategori sayfası. Alınamazsa boş liste (radar durmaz)."""
    try:
        r = requests.get(KAYNAK.format(kat=kategori), headers=UA, timeout=30)
        if r.status_code != 200:
            print(f"UYARI: raf {kategori}: HTTP {r.status_code}")
            return []
        return ayikla(r.text)
    except requests.RequestException as e:
        print(f"UYARI: raf {kategori}: {type(e).__name__}")
        return []


def kaydet(gecmis, kategoriler, bugun, cek_fn=cek, bekle=3):
    """Bugünün fiyatlarını geçmişe ekler (aynı gün tekrar çalışırsa üzerine yazar)."""
    bugun = pd.Timestamp(bugun).strftime("%Y-%m-%d")
    yeni, alinamayan = [], []
    kaydet.son_populer = {}
    for i, k in enumerate(kategoriler):
        if i and bekle:
            time.sleep(bekle)
        L = cek_fn(k)
        if not L:
            alinamayan.append(k)
        kaydet.son_populer[k] = L                      # sabit sepet seçimi/yenilemesi için (sıralı popüler liste)
        yeni += [{"tarih": bugun, "kategori": k, **x} for x in L]
    G = gecmis if gecmis is not None and not gecmis.empty else pd.DataFrame(columns=SUTUN)
    if yeni:
        Y = pd.DataFrame(yeni)
        G = G[~((G["tarih"] == bugun) & G["kategori"].isin(Y["kategori"].unique()))]
        G = pd.concat([G, Y], ignore_index=True)
    G["id"] = G["id"].astype(str)
    G["fiyat"] = pd.to_numeric(G["fiyat"], errors="coerce")
    return G[SUTUN], alinamayan


def endeks(G, kategori, min_ortak=5):
    """Zincirleme medyan endeks (ilk gün = 100). Index: tarih.
    Bir günün en son GEÇERLİ güne göre en az `min_ortak` ortak ürünü yoksa o gün NaN olur (veri kalitesi sorunu,
    fiyat istikrarı sayılmaz) ve zincir bir sonraki yeterli günde son geçerli günden devam eder."""
    D = G[G["kategori"] == kategori]
    if D.empty:
        return pd.Series(dtype=float)
    P = D.pivot_table(index="tarih", columns="id", values="fiyat", aggfunc="min").sort_index()
    P.index = pd.to_datetime(P.index)
    L = np.log(P)
    deger = [100.0]
    j = 0                                    # son geçerli gün
    for i in range(1, len(L)):
        d = (L.iloc[i] - L.iloc[j]).dropna()
        if len(d) >= min_ortak:
            deger.append(deger[j] * float(np.exp(d.median())) if not np.isnan(deger[j]) else np.nan)
            j = i
        else:
            deger.append(np.nan)
    return pd.Series(deger, index=L.index)


def degisim(seri, gun=30):
    """Son değer ile `gun` gün önceki (ya da öncesindeki en yakın) değer arasındaki % fark."""
    seri = seri.dropna() if seri is not None else seri
    if seri is None or len(seri) < 2:
        return None
    son = seri.index[-1]
    once = seri[seri.index <= son - pd.Timedelta(days=gun)]
    if once.empty:                       # pencere kadar geçmiş yoksa hesaplama yapma (kısa dönemi 30 gün diye gösterme)
        return None
    ilk = once.iloc[-1]
    return round(float((seri.iloc[-1] / ilk - 1) * 100), 1)


def gun_sayisi(seri):
    return 0 if seri.empty else int((seri.index[-1] - seri.index[0]).days)


def durum(asama, raf_usd_30, gun, e, son_gecerli=True):
    """Zincir başı (aşama) ile raf hareketini birleştirir. Bilinmeyen hareket istikrar sayılmaz."""
    if gun < e.get("raf_min_gun", 30):
        return "veri birikiyor"
    if raf_usd_30 is None or not son_gecerli:
        return "veri eksik"
    if asama not in ("GÜÇLÜ", "OLUŞUYOR"):
        if raf_usd_30 is not None and raf_usd_30 >= e.get("raf_fiyatlandi", 15):
            return "raf yükseliyor, baş sakin"
        return "sakin"
    if raf_usd_30 < e.get("raf_acik", 5):
        return "AÇIK"            # baş yükseliyor, raf henüz yerinde: stoklama penceresi
    if raf_usd_30 < e.get("raf_fiyatlandi", 15):
        return "BAŞLADI"         # raf yükselmeye başladı: pencere kapanıyor
    return "FİYATLANDI"          # raf zaten yükselmiş: geç kalındı


DURUM_METNI = {
    "AÇIK": "Raf fiyatı henüz yükselmedi. Stoklama penceresi açık.",
    "BAŞLADI": "Raf fiyatı yükselmeye başladı. Pencere kapanıyor.",
    "FİYATLANDI": "Raf fiyatı zaten yükseldi. Bu turu kaçırdık, yeni alım için geç.",
    "raf yükseliyor, baş sakin": "Rafta yükseliş var ama üretici tarafı sakin; kalıcı olmayabilir.",
}


def stok_puani(s):
    """Stoklanabilirlik: bozulma, satış kolaylığı, eskime hızı, birim sermaye. 0–8 arası; etiketle döner."""
    if not s:
        return None, ""
    p = (0 if s.get("bozulur") else 2) + {"yuksek": 2, "orta": 1}.get(s.get("likidite"), 0) \
        + {"yavas": 2, "orta": 1}.get(s.get("eskime"), 0) + {"dusuk": 2, "orta": 1}.get(s.get("birim_sermaye"), 0)
    et = "iyi" if p >= 6 else "orta" if p >= 4 else "zayıf"
    return p, et


KARNE_SUTUN = ["acilis", "kapanis_plan", "durum", "tema", "kategori", "model_surumu",
               "giris", "giris_mevduat_yillik_net", "iskonto_normal", "iskonto_stres",
               "son", "son_tarih", "brut_yuzde", "mevduat_yuzde", "doviz_yuzde",
               "ekonomik_yuzde", "ekonomik_stres_yuzde",
               "azami_iskonto_mevduat", "azami_iskonto_doviz"]
METIN = ("acilis", "kapanis_plan", "durum", "tema", "kategori", "model_surumu", "son_tarih")


def ekonomik_getiri(oran, iskonto_yuzde, mevduat_yuzde):
    """Raf fiyatı oranı (son/giriş) → mevduata göre ekonomik getiri, %.
    net_satis = guncel_raf × (1 − iskonto); ekonomik = net_satis − alis × (1 + mevduat)."""
    return round((oran * (1 - iskonto_yuzde / 100) - (1 + mevduat_yuzde / 100)) * 100, 1)


def azami_iskonto(oran, alternatif_yuzde, hedef_kar_yuzde=0.0):
    """Başabaş: ürünü güncel raf fiyatına göre en fazla yüzde kaç iskontoyla satarsak alternatifi
    (mevduat ya da dolar) + hedef kârı yakalarız. azami = 1 − alış × (1 + alternatif + hedef) / güncel_raf.
    Satış giderleri (kargo, komisyon) TL cinsinden sabit olduğu için endeks oranında yer almaz; ürün düzeyinde eklenir.
    Negatifse: iskontosuz satış bile alternatifi geçemiyor."""
    return round((1 - (1 + (alternatif_yuzde + hedef_kar_yuzde) / 100) / oran) * 100, 1)


def _bos_karne(K):
    K = (K.copy() if K is not None and not K.empty else pd.DataFrame(columns=KARNE_SUTUN)).reindex(columns=KARNE_SUTUN)
    for c in KARNE_SUTUN:
        K[c] = K[c].astype(object) if c in METIN else pd.to_numeric(K[c], errors="coerce").astype(float)
    return K


def karne_guncelle(K, raf_ozet, bugun, e, mevduat_yillik_net=None, kur=None, model_surumu="", onceki_durum=None):
    """Sanal alım karnesi.
    - Pencere AÇIK olduğu ilk gün kategori için kayıt açılır. Giriş günü varsayımları KAYDA YAZILIR ve sonra
      değişmez: net mevduat faizi (vadeli mevduat açılışta kilitlenir), iskonto varsayımları, model sürümü.
      Giriş faizi bilinmiyorsa ekonomik sonuç hesaplanmaz (geriye dönük doldurulmaz).
    - Kayıt `karne_gun` dolunca TAMAMLANDI olur ve bir daha yeniden hesaplanmaz. Dönem sonunda yakın tarihli
      raf verisi yoksa VERİ YETERSİZ olarak kapanır.
    - Yeni kayıt yalnızca pencere AÇIK'a GEÇTİĞİNDE açılır (`onceki_durum[kategori]` AÇIK değilken). Kesintisiz açık
      kalan bir pencere, önceki kayıt kapandıktan sonra ikinci bir kayıt açmaz.
    - Kategori verisi tamamen kaybolsa bile dönem sonu gelince kayıt VERİ YETERSİZ olarak kapanır.
    - Karşılaştırma: aynı parayı net TL mevduatta ya da dolarda tutmak. İskontolar varsayımdır, ölçülmüş değildir."""
    onceki_durum = onceki_durum or {}
    bugun_t = pd.Timestamp(bugun).normalize()
    bugun = bugun_t.strftime("%Y-%m-%d")
    K = _bos_karne(K)
    sure = e.get("karne_gun", 90)
    for r in raf_ozet:
        s = r["seri"].dropna() if r["seri"] is not None else None
        if s is None or s.empty:
            continue
        acik_var = ((K["kategori"] == r["kategori"]) & (K["durum"] == "AÇIK")).any()
        gecis = onceki_durum.get(r["kategori"]) != "AÇIK"
        if r["durum"] == "AÇIK" and gecis and not acik_var:
            K.loc[len(K)] = {"acilis": bugun, "kapanis_plan": (bugun_t + pd.Timedelta(days=sure)).strftime("%Y-%m-%d"),
                             "durum": "AÇIK", "tema": r["tema"], "kategori": r["kategori"], "model_surumu": model_surumu,
                             "giris": float(s.iloc[-1]),
                             "giris_mevduat_yillik_net": np.nan if mevduat_yillik_net is None else float(mevduat_yillik_net),
                             "iskonto_normal": float(e.get("satis_kaybi_yuzde", 12)),
                             "iskonto_stres": float(e.get("satis_kaybi_stres_yuzde", 20))}
            K = _bos_karne(K)
    for i, row in K.iterrows():
        if row["durum"] != "AÇIK":
            continue                                           # tamamlanmış kayıt değişmez
        ac, kap = pd.Timestamp(row["acilis"]), pd.Timestamp(row["kapanis_plan"])
        seri = next((r["seri"] for r in raf_ozet if r["kategori"] == row["kategori"]), None)
        s = seri.dropna() if seri is not None else pd.Series(dtype=float)
        if not s.empty:
            s = s[(s.index >= ac) & (s.index <= kap)]
        if s.empty:
            if bugun_t >= kap:                                 # veri tamamen kayıp: açık kalmasın
                K.at[i, "durum"] = "VERİ YETERSİZ"
            continue
        gun = (s.index[-1] - ac).days
        oran = float(s.iloc[-1] / row["giris"])
        dep = None if pd.isna(row["giris_mevduat_yillik_net"]) else round(float(row["giris_mevduat_yillik_net"]) * gun / 365, 2)
        dov = None
        if kur is not None and not kur.empty:
            k0, k1 = kur[kur.index <= ac], kur[kur.index <= s.index[-1]]
            if len(k0) and len(k1):
                dov = round(float(k1.iloc[-1] / k0.iloc[-1] - 1) * 100, 1)
        for c, deger in (("son", float(s.iloc[-1])), ("son_tarih", s.index[-1].strftime("%Y-%m-%d")),
                         ("brut_yuzde", round((oran - 1) * 100, 1)), ("mevduat_yuzde", dep), ("doviz_yuzde", dov),
                         ("ekonomik_yuzde", None if dep is None else ekonomik_getiri(oran, row["iskonto_normal"], dep)),
                         ("ekonomik_stres_yuzde", None if dep is None else ekonomik_getiri(oran, row["iskonto_stres"], dep)),
                         ("azami_iskonto_mevduat", None if dep is None else azami_iskonto(oran, dep)),
                         ("azami_iskonto_doviz", None if dov is None else azami_iskonto(oran, dov))):
            K.at[i, c] = np.nan if deger is None else deger
        if bugun_t >= kap:                                     # dönem doldu: kapat ve dondur
            K.at[i, "durum"] = "TAMAMLANDI" if s.index[-1] >= kap - pd.Timedelta(days=7) else "VERİ YETERSİZ"
    return K


def mevduat_net_yillik(db_yolu, stopaj=0.175, seri="v245"):
    """Ana sistemin veritabanından en son TL mevduat faizi (stopaj sonrası, yıllık %). Yoksa None."""
    try:
        con = sqlite3.connect(db_yolu)
        r = con.execute("SELECT deger FROM gozlem WHERE seri=? ORDER BY tarih DESC LIMIT 1", (seri,)).fetchone()
        con.close()
        return None if r is None else round(float(r[0]) * (1 - stopaj), 2)
    except sqlite3.Error:
        return None

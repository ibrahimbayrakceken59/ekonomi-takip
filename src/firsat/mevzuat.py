"""Günlük Resmî Gazete takibi (yalnızca KAYIT; bildirim üretmez).

Tur 8–9 sonucu: vergi kararlarında (ÖTV/KDV/harç) yayım ile yürürlük arası 0–4 gün; önceden ilan avantajı
olumsuz kanıt statüsünde. Kalan hipotezler (vergi sonrası raf gecikmesi, ithalat önlemlerinin gecikmeli
perakende etkisi) ileriye dönük ölçülebilir; bunun için olayın yayım günü kaydedilmesi gerekir.
Günde 1 fihrist + mükerrer sayfa isteği. İlgili başlıklar data/firsat/rg_gunluk.csv'ye eklenir.
Ürün eşleştirmesi ve ekonomik değerlendirme haftalık analizde elle yapılır."""
import html as H
import re

import pandas as pd
import requests

from .raf import UA

ANAHTAR = (r"özel tüketim|katma değer vergisi|harçlar kanun|maktu|ilave gümrük|ithalat rejimi|korunma önlem|"
           r"haksız rekabet|tarife kontenjan|ek mali yükümlülük|ithalatta gözetim|gümrük tarife")
# Stopaj/tevkifat kararları (2006/10731 sayılı BKK, GVK geçici 67): nakit yönetimindeki vergi kamasını açıp kapatır.
# 2015–Nisan 2024 arasında fon/mevduat kaması yılda 0,5–1,3 puan değer üretti; Mayıs 2024'ten beri kapalı. Bu başlıklar BİLDİRİLİR.
STOPAJ = r"tevkifat|stopaj|geçici 67|2006/10731|menkul sermaye irad|mevduat ve katılım hesab"
ANAHTAR = ANAHTAR + "|" + STOPAJ
SUTUN = ["tarih", "gorulme", "sayi", "baslik", "bag", "tur"]


def ayikla(metin, tarih8):
    """Fihrist HTML'inden (başlık, bağlantı). İlan bölümü ve yayın-yok bildirimleri ayrı tür."""
    out = []
    for bag, ic in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', metin, re.S):
        b = re.sub(r"\s+", " ", H.unescape(re.sub("<.*?>", "", ic))).strip()
        if len(b) <= 20 or not re.search(r"\d{8}(?:M\d+)?-\d+\.(htm|pdf)", bag):
            continue
        tur = "ilan" if "ilanlar" in bag else ("yayin_yok" if "yayımlanmamaktadır" in b else "mevzuat")
        out.append((b, bag, tur))
    return out


def gunluk(G, bugun, getir=None):
    getir = getir or (lambda u: requests.get(u, headers=UA, timeout=40))
    t = pd.Timestamp(bugun)
    y, m, d = f"{t:%Y}", f"{t:%m}", f"{t:%d}"
    gorulme = pd.Timestamp.now(tz="Europe/Istanbul").strftime("%Y-%m-%d %H:%M")
    G = G if G is not None and not G.empty else pd.DataFrame(columns=SUTUN)
    G = G[G["tarih"] != t.strftime("%Y-%m-%d")]
    r = getir(f"https://www.resmigazete.gov.tr/eskiler/{y}/{m}/{y}{m}{d}.htm")
    if r is None or r.status_code != 200:
        return G, {"durum": f"alinamadi ({getattr(r, 'status_code', None)})", "ilgili": []}
    metin = r.content.decode("windows-1254", errors="replace")
    satirlar = [("asil", *x) for x in ayikla(metin, f"{y}{m}{d}")]
    for kod in sorted(set(re.findall(rf"({y}{m}{d}M\d+)\.htm", metin))):
        rr = getir(f"https://www.resmigazete.gov.tr/eskiler/{y}/{m}/{kod}.htm")
        if rr is not None and rr.status_code == 200:
            satirlar += [(kod, *x) for x in ayikla(rr.content.decode("windows-1254", errors="replace"), kod)]
    ilgili = [s for s in satirlar if s[3] == "mevzuat" and re.search(ANAHTAR, s[1], re.I)]
    yeni = pd.DataFrame([{"tarih": t.strftime("%Y-%m-%d"), "gorulme": gorulme, "sayi": s[0], "baslik": s[1],
                          "bag": s[2], "tur": s[3]} for s in ilgili], columns=SUTUN)
    return pd.concat([G, yeni], ignore_index=True), {"durum": "tamam", "toplam_baslik": len(satirlar),
                                                     "ilgili": [s[1][:160] for s in ilgili],
                                                     "stopaj": [s[1][:200] for s in ilgili if re.search(STOPAJ, s[1], re.I)]}

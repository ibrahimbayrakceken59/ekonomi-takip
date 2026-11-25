"""Veri toplama motoru: aktif değişkenleri kendi kaynağından çeker, depoya yazar, her çekimi loglar."""
import traceback, pandas as pd
from datetime import timedelta
from .ayarlar import ayarlar, degiskenler, evds_eslesme
from .depo import Depo
from . import connectors as C

GERI_DOLDURULUR = ("fred", "yahoo", "evds")
VARLIKLAR = {"a_usdtry": ("yahoo", "TRY=X"), "a_xu100": ("yahoo", "XU100.IS")}

def seri_adi(no):
    return f"v{no}"

def _baslangic(depo, seri, varsayilan, geri_gun=45):
    son, _ = depo.son_tarih(seri)
    if not son:
        return varsayilan
    return (pd.Timestamp(son) - timedelta(days=geri_gun)).strftime("%Y-%m-%d")

def _cek(kon, anahtar, bas, v=None):
    if kon == "fred":
        return C.fred_cek(anahtar, bas)
    if kon == "yahoo":
        return C.yahoo_cek(anahtar, bas)
    if kon == "evds":
        gunluk = (v or {}).get("siklik") in ("Sn", "G", "H")
        return C.evds_cek(anahtar, bas, gunluk=gunluk)
    if kon == "gdelt":
        tur = (v or {}).get("donusum", "vol")
        return C.gdelt_cek(anahtar, "tone" if tur == "tone" else "vol", gun=90)
    if kon == "btcturk":
        return C.btcturk_cek(anahtar)
    if kon == "usgs":
        return C.usgs_cek(bas)
    raise ValueError(f"bilinmeyen konektör {kon}")

def topla(depo=None, sadece=None):
    a = ayarlar(); depo = depo or Depo(); kodlar = evds_eslesme()
    ozet = {"ok": 0, "hata": 0, "atlandi": 0, "hatalar": [], "haber_alinamadi": []}
    gdelt_kapali = False
    isler = [(k, {"konektor": kon, "anahtar": an, "siklik": "G", "donusum": "level"}) for k, (kon, an) in VARLIKLAR.items()]
    for v in degiskenler():
        if v["durum"] not in ("aktif", "aktif-kod-kesfi"):
            continue
        an = v["anahtar"]
        if v["konektor"] == "evds":
            k = kodlar.get(v["no"])
            if an in ("", "?") or (k and k != an and depo.durum_al(f"bayat_{an}")):
                an = k or an                            # sabit kod öncelikli; yayımı durmuşsa keşfedilen koda geçilir
            if an in ("", "?"):
                ozet["atlandi"] += 1
                depo.log(seri_adi(v["no"]), "evds", "kod-yok", 0, "EVDS kodu henüz keşfedilmedi (kesfet komutu)")
                continue
        isler.append((seri_adi(v["no"]), {**v, "anahtar": an}))
    for seri, v in isler:
        if sadece and v["konektor"] not in sadece:
            continue
        if v["konektor"] == "gdelt" and gdelt_kapali:
            ozet["haber_alinamadi"].append(seri); depo.log(seri, "gdelt", "atlandi", 0, "GDELT hız sınırı")
            continue
        if v["konektor"] == "evds":
            eski = depo.durum_al(f"kod_{seri}"); son, _ = depo.son_tarih(seri)
            bayat = eski is None and son is not None and (pd.Timestamp.today() - pd.Timestamp(son)).days > 365
            if (eski not in (None, v["anahtar"])) or bayat:
                depo.con.execute("DELETE FROM gozlem WHERE seri=?", (seri,)); depo.con.commit()   # kod değişti / ölü eski seri: silinir
        try:
            bas = _baslangic(depo, seri, a["baslangic_tarihi"])
            geri = False
            if v["konektor"] in GERI_DOLDURULUR and not depo.durum_al(f"geri_{seri}_{a['baslangic_tarihi']}"):
                ilk = depo.ilk_tarih(seri)               # başlangıç tarihi geriye çekildiyse bir kez geçmiş doldurulur
                if ilk and pd.Timestamp(ilk) > pd.Timestamp(a["baslangic_tarihi"]) + timedelta(days=400):
                    bas = a["baslangic_tarihi"]
                geri = True
            s = _cek(v["konektor"], v["anahtar"], bas, v)
            n = depo.yaz(seri, s, v["konektor"])
            if geri and n:
                depo.durum_yaz(f"geri_{seri}_{a['baslangic_tarihi']}", True)
            if v["konektor"] == "evds":
                depo.durum_yaz(f"kod_{seri}", v["anahtar"])
                son, _ = depo.son_tarih(seri)                 # 400 günden eski veri: seri yayımdan kalkmış sayılır
                depo.durum_yaz(f"bayat_{v['anahtar']}", bool(son and (pd.Timestamp.today() - pd.Timestamp(son)).days > 400))
            depo.log(seri, v["konektor"], "ok" if n else "bos", n, "")
            ozet["ok" if n else "hata"] += 1
            if not n:
                ozet["hatalar"].append(f"{seri} ({v['anahtar']}): boş yanıt")
        except Exception as e:
            if v["konektor"] == "gdelt":                 # haber verisi yardımcı katman: hata sayılmaz, sonraki turda tekrar denenir
                ozet["haber_alinamadi"].append(seri)
                depo.log(seri, "gdelt", "hata", 0, str(e)[:300])
                gdelt_kapali = True                      # hız sınırına takıldıysa kalan GDELT isteklerini bu tur atla
                continue
            ozet["hata"] += 1
            ozet["hatalar"].append(f"{seri} ({v['anahtar']}): {type(e).__name__}: {str(e)[:120]}")
            depo.log(seri, v["konektor"], "hata", 0, traceback.format_exc()[-400:])
    return ozet

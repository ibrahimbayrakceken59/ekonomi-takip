"""Telegram için sade Türkçe mesajlar.

Kurallar: ilk satır sonucu söyler; en fazla birkaç madde; her madde 'ne oldu' ve 'ne anlama geliyor';
teknik terim yok; ayrıntılar panelde kalır.
"""
import re

AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
DURUM = {"R1": "Faizler yüksek, TL'de kalmak getiri sağlıyor",
         "R2": "Faizler iniyor, kur üzerinde baskı birikiyor",
         "R3": "Piyasa stresli",
         "R4": "Piyasa normalleşiyor"}
VARLIK = {"usdtry": ("💵", "Dolar/TL"), "gramaltin": ("🥇", "Gram altın"), "xu100": ("📈", "BIST 100"),
          "xbank": ("🏦", "Banka hisseleri"), "tlmevduat": ("💰", "TL mevduat")}
SINIF = {"ÇOK GÜÇLÜ FIRSAT": "Çok güçlü fırsat", "GÜÇLÜ FIRSAT": "Güçlü fırsat", "İZLEME": "İzlemede",
         "RİSK UYARISI": "Risk uyarısı", "SİNYAL YOK": "Sinyal yok"}


def _tarih(zaman):
    try:
        y, a, g = zaman[:10].split("-")
        return f"{int(g)} {AYLAR[int(a) - 1]}"
    except (ValueError, IndexError):
        return zaman


def _yuzde(x):
    return f"%{x * 100:.0f}"


def _guven(s):
    """Sinyalin geçmiş isabetini sade dille anlatır."""
    g = s.get("gecmis_isabet")
    if g is None:
        return "geçmişte yeterli örnek yok"
    if g >= 0.5:
        return f"geçmişte {_yuzde(g)} doğru"
    return "ama geçmişte güvenilir değil"


def _gorunum(s):
    v = s["varlik"]
    if s["sinif"] == "SİNYAL YOK":
        return "net bir işaret yok"
    if v == "tlmevduat":
        yon = "dövize ve altına göre zayıf görünüyor" if s["skor"] < 0 else "dövize göre avantajlı görünüyor"
    else:
        yon = "yükseliş yönlü" if s["skor"] > 0 else "düşüş yönlü"
    return f"{yon} ({_guven(s)})" if s.get("gecmis_isabet") is None or s["gecmis_isabet"] >= 0.5 else f"{yon}, {_guven(s)}"


def _tipik_hareket(s):
    m = re.match(r"%([+-]?\d+\.?\d*) \(geçmiş medyan, (\d+) iş günü\)", s.get("hedef", ""))
    if not m:
        return None
    return f"Geçmişte bu durumdan sonra tipik hareket: %{float(m.group(1)):+.1f} ({m.group(2)} iş günü)".replace(".", ",")


def sinyal_metni(s):
    """Anlık sinyal bildirimi (yalnızca geçmiş isabeti %50 ve üstü olanlar gönderilir)."""
    em, ad = VARLIK.get(s["varlik"], ("🔔", s["varlik_adi"]))
    etken = ", ".join(d["faktor_adi"].lower() for d in s["degiskenler"][:3])
    satir = [f"🔔 {em} {ad} · {s['ufuk_aciklama']}",
             f"{SINIF.get(s['sinif'], s['sinif'])}: {_gorunum(s)}",
             "",
             f"Öne çıkan etkenler: {etken}."]
    th = _tipik_hareket(s)
    if th:
        satir.append(th)
    satir += ["", "İşlem önerisi değildir. Ayrıntılar panelde."]
    return "\n".join(satir)


def sok_metni(u):
    return f"🚨 {u.get('kisa', u['baslik'])}\n{u.get('neden', '')}\nBu bir tahmin değil, açıklanmış resmi veri.".strip()


def _uyari_sade(u):
    """Model uyarısını sayısız, tek cümleye indirir."""
    if u["baslik"] == "Rejim değişti":
        return "Piyasa durumu değişti: " + u["aciklama"].split(" (")[0]
    yon = u.get("10g_degisim")
    etken = re.findall(r"([A-Za-zÇĞİÖŞÜçğıöşü ]+?) [+-]\d", u["aciklama"].split("Öne çıkan faktörler:")[-1]) \
        if "Öne çıkan faktörler:" in u["aciklama"] else []
    cumle = u["baslik"] + (" artıyor" if yon is not None and yon > 0 else " azalıyor" if yon is not None else "")
    return cumle + (f". Etkenler: {', '.join(e.strip().lower() for e in etken[:3])}." if etken else ".")


def gunluk_ozet(rapor):
    r = rapor
    baslik = f"📊 Ekonomi · {_tarih(r['zaman'])}" + (" · Haftalık" if r.get("mod") == "haftalik" else "")
    soklar = sorted([u for u in r["uyarilar"] if u["baslik"].startswith("Veri şoku")], key=lambda u: -abs(u.get("z", 0)))
    diger = [u for u in r["uyarilar"] if not u["baslik"].startswith("Veri şoku")]
    durum = DURUM.get(r["rejim"], r["rejim"])
    ana = f" Ana konu: {soklar[0]['kisa_konu']}." if soklar and soklar[0].get("kisa_konu") else ""
    s = [baslik, "", f"{durum}.{ana}"]

    if soklar or diger:
        s += ["", "⚠️ Dikkat"]
        for u in soklar[:2]:
            s.append(u.get("kisa", u["baslik"]))
            if u.get("neden"):
                s.append(u["neden"])
        for u in diger[:2]:
            s.append(_uyari_sade(u))

    haftalik = {x["varlik"]: x for x in r["sinyaller"] if x["ufuk"] == "haftalik"}
    if haftalik:
        s += ["", "1–4 hafta görünümü"]
        for v in ("usdtry", "gramaltin", "xu100", "xbank", "tlmevduat"):
            if v in haftalik:
                em, ad = VARLIK[v]
                s.append(f"{em} {ad}: {_gorunum(haftalik[v])}")

    th = r.get("toplama", {})
    kes = [d for d in r.get("saglik", []) if d["kesinti"] and d.get("kaynak") != "gdelt"]
    if th.get("hatalar") or kes:
        s += ["", f"ℹ️ {len(th.get('hatalar', [])) + len(kes)} veri kaynağı bu tur güncel değil; sistem eski değerlerle devam ediyor."]
    s += ["", "Ayrıntılar panelde. İşlem önerisi değildir."]
    return "\n".join(s)


def kesinti_metni(adlar):
    return ("ℹ️ Şu veriler beklenen sürede güncellenmedi: " + ", ".join(adlar[:8]) + (" ve diğerleri" if len(adlar) > 8 else "") +
            ".\nSistem bunları son bilinen değerleriyle kullanmaya devam ediyor.")

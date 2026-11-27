"""Erken uyarı, rejim geçişi alarmı, anomali tespiti ve değişkenler arası ilişki analizi.

Uyarılar iki etiketle gelir:
  GERÇEKLEŞMİŞ: yeni açıklanan veriye ya da gerçekleşmiş fiyat hareketine dayanır.
  OLUŞUYOR:     eğilim var, ama eşik henüz aşılmadı."""
import numpy as np, pandas as pd
from .ayarlar import ayarlar
from .analiz import FAKTORLER, REJIMLER


def _g(F, k):
    return F[k].fillna(0) if k in F else pd.Series(0.0, index=F.index)


def baski_endeksleri(F):
    return pd.DataFrame({
        "Döviz piyasasında baskı": (_g(F, "F2") - _g(F, "F6") - _g(F, "F7") + _g(F, "F10") + 0.5 * _g(F, "F8")) / 4.5,
        "Normalleşme ihtimali": (-_g(F, "F2") + _g(F, "F7") - _g(F, "F10") + 0.5 * _g(F, "F6")) / 3.5,
        "Emtia ve enflasyon baskısı": (_g(F, "F3") + _g(F, "F5")) / 2,
        "Seçim öncesi gevşeme ve birikim": (_g(F, "F9") - _g(F, "F4") + _g(F, "F11") + _g(F, "F8")) / 4,
    })


def erken_uyarilar(sonuc):
    F = sonuc["F"]; B = baski_endeksleri(F).rolling(5, min_periods=1).mean()
    out = []
    for ad, s in B.items():
        if s.dropna().empty:
            continue
        son = float(s.iloc[-1]); once = float(s.iloc[-11]) if len(s) > 11 else son
        egim = son - once
        if son >= 1.0:
            durum = "GERÇEKLEŞMİŞ"
        elif son >= 0.5 and egim > 0.2:
            durum = "OLUŞUYOR"
        else:
            continue
        katkilar = _katki_aciklama(ad, F)
        out.append({"baslik": ad, "durum": durum, "seviye": round(son, 2), "10g_degisim": round(egim, 2),
                    "aciklama": f"{ad} endeksi {son:+.2f} (10 günde {egim:+.2f}). {katkilar}",
                    "not": "Henüz işlem sinyali değildir." if durum == "OLUŞUYOR" else "Eşik aşıldı."})
    return out


def _katki_aciklama(ad, F):
    son = F.iloc[-1].dropna().sort_values(key=abs, ascending=False)
    parca = [f"{FAKTORLER[k]} {v:+.2f}" for k, v in son.head(3).items()]
    return "Öne çıkan faktörler: " + ", ".join(parca) if parca else ""


def rejim_gecisi(R):
    a = ayarlar(); out = []
    if len(R) < 6:
        return out
    simdi, once = R.iloc[-1], R.iloc[-6]
    bas_simdi, bas_once = simdi.idxmax(), once.idxmax()
    if bas_simdi != bas_once:
        out.append({"durum": "GERÇEKLEŞMİŞ", "baslik": "Rejim değişti",
                    "aciklama": f"{REJIMLER[bas_once]} → {REJIMLER[bas_simdi]} (olasılık %{simdi[bas_simdi]*100:.0f})"})
    for r in REJIMLER:
        if r != bas_simdi and simdi[r] - once[r] > 0.15 and simdi[r] > 0.30:
            out.append({"durum": "OLUŞUYOR", "baslik": "Rejim geçişi ihtimali",
                        "aciklama": f"{REJIMLER[r]} olasılığı 5 günde %{once[r]*100:.0f} → %{simdi[r]*100:.0f}"})
    return out


def anomaliler(sonuc):
    a = ayarlar(); Z = sonuc["Z"]; meta = sonuc["meta"]; esik = a["anomali_z"]
    if Z.empty:
        return []
    son = Z.iloc[-1]; dz = Z.diff(5).iloc[-1]
    out = []
    for k in Z.columns:
        if (abs(son.get(k, 0)) >= esik) or (abs(dz.get(k, 0)) >= esik):
            out.append({"no": int(k), "degisken": meta[k]["degisken"], "katman": meta[k]["katman"],
                        "z": round(float(son[k]), 2), "z_5g_degisim": round(float(dz[k]), 2) if pd.notna(dz[k]) else None,
                        "tetik": "Katman 3 tetiklendi" if meta[k]["katman"] == 3 else ""})
    return sorted(out, key=lambda x: -abs(x["z"] or 0))


ILISKILER = [  # (ad, x, y, beklenen işaret)
    ("EM risk primi ↔ yabancı hisse akımı", 23, 281, -1),
    ("TCMB rezervleri ↔ yerleşik döviz talebi", 167, 301, -1),
    ("Yen ↔ USD/TRY (carry)", 43, "a_usdtry", -1),
    ("Brent ↔ enflasyon beklentisi", 61, 189, 1),
    ("DXY ↔ gelişmekte olan ülke hisseleri", 41, 27, -1),
    ("Banka endeksi ↔ BIST 100", 401, "a_xu100", 1),
    ("VIX ↔ USD/TRY", 21, "a_usdtry", 1),
]


def _seri(sonuc, k):
    if isinstance(k, str):
        return sonuc["fiyat"].get(k)
    return sonuc["P"][k] if k in sonuc["P"] else None


def iliski_analizi(sonuc):
    out = []
    for ad, x, y, isaret in ILISKILER:
        sx, sy = _seri(sonuc, x), _seri(sonuc, y)
        if sx is None or sy is None:
            out.append({"iliski": ad, "durum": "veri yok"}); continue
        d = pd.concat([sx.diff(5), sy.diff(5)], axis=1).dropna()
        if len(d) < 300:
            out.append({"iliski": ad, "durum": "yetersiz geçmiş"}); continue
        kisa = d.iloc[-120:].corr().iloc[0, 1]; uzun = d.iloc[-372:-120].corr().iloc[0, 1]
        en_iyi, gecikme = 0, 0
        for lag in range(-10, 11):
            c = d.iloc[-250:, 0].corr(d.iloc[-250:, 1].shift(-lag))
            if pd.notna(c) and abs(c) > abs(en_iyi):
                en_iyi, gecikme = c, lag
        kirilma = pd.notna(kisa) and pd.notna(uzun) and abs(kisa - uzun) > 0.4
        out.append({"iliski": ad, "durum": "KIRILMA" if kirilma else "normal",
                    "korelasyon_120g": round(float(kisa), 2), "korelasyon_onceki_yil": round(float(uzun), 2),
                    "beklenen_isaret": "+" if isaret > 0 else "−",
                    "en_guclu_gecikme_gun": gecikme, "gecikmeli_korelasyon": round(float(en_iyi), 2),
                    "yorum": ("İlişki bozuldu; model bu ilişkiye dayanan sinyalleri sorgulamalı" if kirilma else
                              ("Beklenen yönde" if np.sign(kisa) == isaret else "Beklenenin tersi yönde"))})
    return out


def veri_sagligi(depo):
    """Her aktif serinin son başarılı çekimi ve son veri tarihi; beklenen sıklığa göre kesinti tespiti."""
    from .ayarlar import degiskenler
    from .topla import seri_adi
    a = ayarlar(); lim = a["kesinti_esigi_gun"]; bugun = pd.Timestamp.today().normalize()
    log = depo.son_loglar().set_index("seri") if True else None
    out = []
    for v in degiskenler():
        if v["durum"] not in ("aktif", "aktif-kod-kesfi"):
            continue
        s = seri_adi(v["no"]); son, gelis = depo.son_tarih(s)
        l = log.loc[s] if s in log.index else None
        gun = (bugun - pd.Timestamp(son)).days if son else None
        esik = lim.get(v["siklik"], 30)
        seri = depo.oku(s)
        if len(seri) >= 6:                                   # seri aslında daha seyrek yayımlanıyorsa
            aralik = seri.index.to_series().diff().dt.days.iloc[-6:].median()
            esik = max(esik, int(aralik * 2 + 45))
        kesik = son is None or gun > esik
        out.append({"no": v["no"], "degisken": v["degisken"], "kaynak": v["konektor"], "son_veri": son,
                    "son_cekim": l["zaman"] if l is not None else None, "cekim_durumu": l["durum"] if l is not None else "hiç",
                    "gun": gun, "kesinti": bool(kesik)})
    return out


# Model tahmini değil, açıklanmış veri olayı: kritik haftalık serilerde olağan dışı hareket.
# Geriye dönük test gerektirmez; resmi veri açıklandığı gün bildirilir.
SOK_SERILERI = {
    167: ("TCMB brüt döviz rezervi", "fark", 1e-3, "milyar $"),     # EVDS milyon $ → milyar $
    168: ("TCMB net rezervi", "fark", 1.0, "milyar $"),             # analizde milyar $'a çevrildi
    301: ("Yerleşiklerin döviz mevduatı akımı", "akim", 1e-3, "milyar $"),
    281: ("Yabancıların haftalık hisse alım-satımı", "akim", 1.0, "milyon $"),
}


def veri_soklari(sonuc, esik=2.5, pencere=156):
    out = []
    for no, (ad, tur, carpan, birim) in SOK_SERILERI.items():
        s = sonuc.get("ham", {}).get(no)
        if s is None or len(s.dropna()) < 60:
            continue
        s = s.dropna().resample("W-FRI").last().dropna() * carpan
        d = s.diff() if tur == "fark" else s
        d = d.dropna()
        if len(d) < 60:
            continue
        gecmis = d.iloc[-pencere - 1:-1]
        sd = gecmis.std()
        if not sd or pd.isna(sd):
            continue
        z = (d.iloc[-1] - gecmis.mean()) / sd
        if abs(z) < esik:
            continue
        hareket = f"{d.iloc[-1]:+,.1f} {birim}"
        seviye = f" (seviye {s.iloc[-1]:,.1f} {birim})" if tur == "fark" else ""
        dd, sev = float(d.iloc[-1]), float(s.iloc[-1])
        tr = lambda x: f"{x:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
        if tur == "fark":
            kisa = f"{ad} bir haftada {tr(abs(dd))} {birim} {'azaldı' if dd < 0 else 'arttı'}; şu an {tr(sev)} {birim}."
        else:
            kisa = f"{ad}: bir haftada {tr(abs(dd))} {birim} {'çıkış' if dd < 0 else 'giriş'}."
        neden = ("Son 3 yılın en sert haftalık hareketlerinden biri." if abs(z) >= 3
                 else "Son 3 yılın olağan haftalık hareketlerinin belirgin dışında.")
        out.append({"durum": "GERÇEKLEŞMİŞ", "baslik": f"Veri şoku: {ad}", "no": no, "tarih": str(s.index[-1].date()), "z": round(float(z), 1),
                    "kisa": kisa, "neden": neden, "kisa_konu": f"{ad} sert {'düştü' if dd < 0 else 'arttı'}" if tur == "fark" else f"{ad.lower()}nda olağan dışı hareket",
                    "aciklama": f"{s.index[-1].date()} haftası {hareket}{seviye}. Son 3 yılın haftalık hareketlerine göre {z:+.1f} standart sapma. "
                                "Bu bir model tahmini değil, açıklanmış resmi veridir."})
    return out

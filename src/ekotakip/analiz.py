"""Analiz motoru: dönüşümler, zaman-noktası doğru panel, z-skorlar, 12 faktör, rejim olasılıkları.

Önemli ilke: Her değişken, yayın gecikmesi kadar ileri kaydırılarak panele girer. Böylece geriye
dönük testte sistem bir tarihte, o tarihte gerçekten bilinmeyen veriyi göremez."""
import numpy as np, pandas as pd
from .ayarlar import ayarlar, degiskenler
from .topla import seri_adi

FAKTORLER = {
    "F1": "Küresel likidite", "F2": "Küresel risk", "F3": "Emtia ve enerji şoku",
    "F4": "Para politikası duruşu", "F5": "Enflasyon dinamiği", "F6": "Dış denge ve finansman",
    "F7": "Akımlar ve pozisyonlanma", "F8": "Değerleme (reel kur)", "F9": "Mali duruş ve seçim döngüsü",
    "F10": "Siyasi ve kurumsal risk", "F11": "Reel ekonomi ve kredi", "F12": "Teknik ve oynaklık",
}
REJIMLER = {"R1": "Sıkılaşma ve carry", "R2": "Gevşeme ve baskı birikimi", "R3": "Stres ve kriz", "R4": "Normalleşme"}


def _is_gunleri(bas, son):
    return pd.bdate_range(bas, son)


def donustur(s, tur):
    """Ham seriyi analiz edilecek forma çevirir. Seri kendi sıklığında gelir."""
    if s.empty:
        return s
    s = s.sort_index()
    gunluk = s.resample("B").last().ffill()
    if tur == "chg20":
        return gunluk.pct_change(20, fill_method=None) * 100
    if tur == "yoy":
        return gunluk.pct_change(260, fill_method=None) * 100
    if tur == "mom":
        aylik = s.resample("MS").last()
        return (aylik.pct_change(fill_method=None) * 100)
    if tur == "count":
        return gunluk.rolling(30, min_periods=1).sum()
    return s  # level, vol, tone


def panel_kur(depo, bugun=None):
    """Zaman-noktası doğru, iş günü frekansında, dönüştürülmüş değişken paneli + varlık fiyatları."""
    a = ayarlar(); bugun = pd.Timestamp(bugun or pd.Timestamp.today().normalize())
    idx = _is_gunleri(a["baslangic_tarihi"], bugun)
    gec = a["yayin_gecikmesi_gun"]
    sutunlar, meta = {}, {}
    ham = {}
    for v in degiskenler():
        if v["durum"] not in ("aktif", "aktif-kod-kesfi"):
            continue
        s = depo.oku(seri_adi(v["no"]))
        if s.empty:
            continue
        ham[v["no"]] = s
        t = donustur(s, v["donusum"] or "level")
        t.index = t.index + pd.Timedelta(days=gec.get(v["siklik"], 1))  # yayın gecikmesi
        sutunlar[v["no"]] = t.groupby(level=0).last().reindex(idx, method="ffill")
        meta[v["no"]] = v
    fiyat = {}
    for k in ("a_usdtry", "a_xu100"):
        s = depo.oku(k)
        if not s.empty:
            fiyat[k] = s.reindex(idx, method="ffill")
    if "a_usdtry" in fiyat and 81 in ham:
        fiyat["a_gramaltin"] = ham[81].reindex(idx, method="ffill") * fiyat["a_usdtry"] / 31.1035
    if 401 in ham:
        fiyat["a_xbank"] = ham[401].reindex(idx, method="ffill")
    # türetilmiş değişkenler
    dv = {v["no"]: v for v in degiskenler()}
    if 161 in sutunlar and 189 in sutunlar:
        sutunlar[162] = sutunlar[161] - sutunlar[189]; meta[162] = dv[162]
    if "a_usdtry" in fiyat:
        u = fiyat["a_usdtry"]
        sutunlar[380] = np.log(u).diff().rolling(20).std() * np.sqrt(252) * 100; meta[380] = dv[380]
        if 181 in ham:
            tufe = ham[181].resample("MS").last()
            tufe_yoy = (tufe.pct_change(12, fill_method=None) * 100)
            tufe_yoy.index = tufe_yoy.index + pd.Timedelta(days=gec["A"])
            tufe_yoy = tufe_yoy.reindex(idx, method="ffill")
            sutunlar[375] = u.pct_change(260, fill_method=None) * 100 - tufe_yoy; meta[375] = dv[375]
        if "a_xu100" in fiyat:
            sutunlar[370] = (fiyat["a_xu100"] / u).pct_change(20, fill_method=None) * 100; meta[370] = dv[370]
    if "a_gramaltin" in fiyat:
        meta[381] = dv[381]
    P = pd.DataFrame(sutunlar, index=idx)
    F = pd.DataFrame(fiyat, index=idx)
    return P, F, meta, ham


def zskor(P):
    a = ayarlar(); w = a["zscore_pencere_gun"]; mn = a["zscore_min_gozlem"]
    ort = P.rolling(w, min_periods=mn).mean()
    ss = P.rolling(w, min_periods=mn).std()
    Z = (P - ort) / ss.replace(0, np.nan)
    return Z.clip(-5, 5)


def faktorler(Z, meta):
    """Her faktör = üye değişkenlerin işaretli z-skorlarının ortalaması.
    Katman 3 üyeleri sadece |z| tetik eşiğini aşınca hesaba girer."""
    a = ayarlar(); tetik = a["katman3_tetik_z"]
    out, sayi = {}, {}
    for f in FAKTORLER:
        uyeler = [n for n, v in meta.items() if v["faktor"] == f and n in Z]
        if not uyeler:
            continue
        parca = []
        for n in uyeler:
            z = Z[n] * meta[n]["isaret"]
            if meta[n]["katman"] == 3:
                z = z.where(Z[n].abs() >= tetik)
            parca.append(z)
        M = pd.concat(parca, axis=1)
        out[f] = M.mean(axis=1, skipna=True)
        sayi[f] = M.notna().sum(axis=1)
    return pd.DataFrame(out), pd.DataFrame(sayi)


def _g(F, k):
    return F[k] if k in F else pd.Series(0.0, index=F.index)


def rejim_olasiliklari(F):
    """Kural tabanlı başlangıç rejim modeli. Az sayıda tarihsel kriz olduğu için
    olasılıklar yumuşak (softmax) tutulur; gözlem döneminden sonra kalibre edilecek."""
    F = F.fillna(0)
    d4 = _g(F, "F4").diff(20)
    skor = pd.DataFrame({
        "R1": _g(F, "F4") + _g(F, "F6") + _g(F, "F7") - _g(F, "F2") - _g(F, "F10"),
        "R2": -_g(F, "F4") + _g(F, "F11") - _g(F, "F6") + _g(F, "F9") + _g(F, "F8"),
        "R3": 1.3 * _g(F, "F2") + 1.3 * _g(F, "F10") - _g(F, "F7") + _g(F, "F12"),
        "R4": -_g(F, "F2") - _g(F, "F10") + _g(F, "F7") - d4.fillna(0).clip(lower=0) * 0.5 + 0.5 * _g(F, "F4").clip(lower=0),
    })
    e = np.exp(1.2 * (skor - skor.max(axis=1).values[:, None]))
    return e.div(e.sum(axis=1), axis=0)


def analiz_et(depo, bugun=None):
    P, Fiyat, meta, ham = panel_kur(depo, bugun)
    Z = zskor(P)
    F, Fsayi = faktorler(Z, meta)
    R = rejim_olasiliklari(F)
    return {"P": P, "Z": Z, "F": F, "Fsayi": Fsayi, "R": R, "fiyat": Fiyat, "meta": meta, "ham": ham}

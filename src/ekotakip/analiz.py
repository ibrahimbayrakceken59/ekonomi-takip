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


YEREL = {"H": "W-FRI", "A": "MS", "Ç": "QS"}            # kendi sıklığında değerlendirilen seriler
DONEM = {  # dönüşüm → (haftalık, aylık, çeyreklik) dönem sayısı
    "chg20": {"H": 4, "A": 1, "Ç": 1}, "yoy": {"H": 52, "A": 12, "Ç": 4},
    "mom": {"H": 4, "A": 1, "Ç": 1}, "fark4": {"H": 4, "A": 1, "Ç": 1}}
TESPIT = {}   # veri tanımıyla ilgili otomatik tespitler (rapora yazılır)


def donustur(s, tur):
    """Günlük (ya da olay bazlı) seriyi analiz edilecek forma çevirir."""
    if s.empty:
        return s
    s = s.sort_index()
    gunluk = s.resample("B").last().ffill()
    if tur == "chg20":
        return gunluk.pct_change(20, fill_method=None) * 100
    if tur == "yoy":
        return gunluk.pct_change(260, fill_method=None) * 100
    if tur == "mom":
        return s.resample("MS").last().pct_change(fill_method=None) * 100
    if tur == "fark4":
        return gunluk.diff(20)
    if tur == "count":
        return gunluk.rolling(30, min_periods=1).sum()
    return s  # level, vol, tone


def _akim(n, no=None):
    """Haftalık akım serisi. Seri yıl başından birikimli yayımlanıyorsa haftalık akıma çevrilir.
    Tespit: yılın ilk değeri, önceki yılın son değerinden belirgin küçükse (sıfırlanma) birikimlidir."""
    yil = n.index.year
    sinir = [(n[yil == y].iloc[0], n[yil == y - 1].iloc[-1]) for y in sorted(set(yil))[1:] if (yil == y - 1).any()]
    sifirlanma = [abs(a) < 0.5 * abs(b) for a, b in sinir if b != 0]
    birikimli = len(sifirlanma) >= 3 and sum(sifirlanma) / len(sifirlanma) >= 0.7
    if no is not None:
        TESPIT[no] = "yıl başından birikimli (haftalık akıma çevrildi)" if birikimli else "haftalık akım"
    akim = n.groupby(yil).diff().fillna(n) if birikimli else n
    return akim.rolling(4, min_periods=4).sum()


def donustur_yerel(n, tur, siklik, no=None):
    """Haftalık/aylık/çeyreklik seriyi kendi sıklığında dönüştürür (günlüğe kopyalamadan)."""
    if tur == "akim4":
        return _akim(n, no)
    k = DONEM.get(tur, {}).get(siklik)
    if tur in ("chg20", "yoy", "mom"):
        return n.pct_change(k, fill_method=None) * 100
    if tur == "fark4":
        return n.diff(k)
    return n


def panel_kur(depo, bugun=None):
    """Zaman-noktası doğru, iş günü frekansında, dönüştürülmüş değişken paneli + varlık fiyatları.
    Haftalık/aylık seriler kendi sıklığında dönüştürülüp z-skorlanır, yayın gecikmesi kadar kaydırılır,
    sonra iş günlerine taşınır. Böylece etkin gözlem sayısı şişirilmez."""
    a = ayarlar(); bugun = pd.Timestamp(bugun or pd.Timestamp.today().normalize())
    idx = _is_gunleri(a["baslangic_tarihi"], bugun)
    gec = a["yayin_gecikmesi_gun"]; yerel_pencere = a.get("zscore_yerel", {})
    sutunlar, meta, ham, Zy = {}, {}, {}, {}
    for v in degiskenler():
        if v["durum"] not in ("aktif", "aktif-kod-kesfi"):
            continue
        s = depo.oku(seri_adi(v["no"]))
        if s.empty:
            continue
        if v["no"] == 168:                      # bin TL → milyar dolar (kur etkisini ayıklar)
            k = depo.oku("a_usdtry")
            if not k.empty:
                s = (s / k.reindex(s.index, method="ffill") / 1e6).dropna()
        ham[v["no"]] = s
        tur = v["donusum"] or "level"
        kay = pd.Timedelta(days=gec.get(v["siklik"], 1))       # yayın gecikmesi
        if v["siklik"] in YEREL and v["siklik"] in yerel_pencere:
            n = s.resample(YEREL[v["siklik"]]).last().dropna()
            t = donustur_yerel(n, tur, v["siklik"], v["no"])
            w, mn = yerel_pencere[v["siklik"]]
            z = ((t - t.rolling(w, min_periods=mn).mean()) / t.rolling(w, min_periods=mn).std().replace(0, np.nan)).clip(-5, 5)
            t.index = t.index + kay; z.index = z.index + kay
            sutunlar[v["no"]] = t.groupby(level=0).last().reindex(idx, method="ffill")
            Zy[v["no"]] = z.groupby(level=0).last().reindex(idx, method="ffill")
        else:
            t = donustur(s, tur)
            t.index = t.index + kay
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
    if 312 in ham and "a_usdtry" in fiyat:        # USDT/TRY primi: kripto kuru / resmi kur − 1
        u = ham[312].resample("B").last()
        sutunlar[312] = (u / fiyat["a_usdtry"].reindex(u.index) - 1).mul(100).reindex(idx, method="ffill", limit=3)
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
    return P, F, meta, ham, pd.DataFrame(Zy, index=idx)


def zskor(P, Zyerel=None):
    """Günlük seriler için 3 yıllık yürüyen z-skor; haftalık/aylık seriler için kendi sıklığında hesaplanmış z."""
    a = ayarlar(); w = a["zscore_pencere_gun"]; mn = a["zscore_min_gozlem"]
    ort = P.rolling(w, min_periods=mn).mean()
    ss = P.rolling(w, min_periods=mn).std()
    Z = ((P - ort) / ss.replace(0, np.nan)).clip(-5, 5)
    if Zyerel is not None:
        for c in Zyerel.columns:
            Z[c] = Zyerel[c]
    return Z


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
    """Kural tabanlı başlangıç rejim modeli. Çıktı softmax ile normalleştirilmiş SKORDUR, kalibre edilmiş
    olasılık değildir; raporlarda öyle etiketlenir. Gözlem döneminden sonra geçmiş verilere göre kalibre edilecek."""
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
    P, Fiyat, meta, ham, Zy = panel_kur(depo, bugun)
    Z = zskor(P, Zy)
    F, Fsayi = faktorler(Z, meta)
    R = rejim_olasiliklari(F)
    return {"P": P, "Z": Z, "F": F, "Fsayi": Fsayi, "R": R, "fiyat": Fiyat, "meta": meta, "ham": ham,
            "tespit": dict(TESPIT)}

"""Zincir başı skoru, tema aşaması ve geçmiş vakalarla sınama."""
import numpy as np
import pandas as pd

ASAMA_SIRA = {"DÜŞÜŞ": -2, "ZAYIFLIYOR": -1, "SAKİN": 0, "İZLEME": 1, "OLUŞUYOR": 2, "GÜÇLÜ": 3}


def zincir_z(f, kiyas=None, pencere=63, gecmis=756):
    """Son `pencere` günlük getirinin, kendi son `gecmis` günlük dağılımına göre z-skoru.
    Kıyas verilirse getiri ona göre ölçülür (TL hisselerde enflasyonu ayıklar). Sadece geçmiş veri kullanılır."""
    f = f.dropna()
    f = f[(f > 0) & ~f.index.duplicated(keep="last")].sort_index()
    r = np.log(f / f.shift(pencere))
    if kiyas is not None and not kiyas.empty:
        k = kiyas.dropna()
        k = k[(k > 0) & ~k.index.duplicated(keep="last")].sort_index().reindex(f.index, method="ffill")
        r = r - np.log(k / k.shift(pencere))
    ort = r.shift(1).rolling(gecmis, min_periods=252).mean()
    sd = r.shift(1).rolling(gecmis, min_periods=252).std()
    return ((r - ort) / sd.replace(0, np.nan)).clip(-6, 6)


def tema_serisi(zler):
    """Sembol z-skorlarından tema skoru: medyan z, yukarı ve aşağı genişlik (iş günü bazında)."""
    if not zler:
        return pd.DataFrame(columns=["U", "gen", "gen_asagi", "n"])
    Z = pd.concat(zler, axis=1).sort_index()
    Z = Z[Z.index.dayofweek < 5].ffill(limit=5)
    n = Z.notna().sum(axis=1)
    out = pd.DataFrame({"U": Z.median(axis=1, skipna=True),
                        "gen": (Z > 1).sum(axis=1) / n.replace(0, np.nan),
                        "gen_asagi": (Z < -1).sum(axis=1) / n.replace(0, np.nan), "n": n})
    return out[out["n"] >= max(1, int(np.ceil(Z.shape[1] / 2)))]


def asama(U, gen, gen_asagi, e):
    if pd.isna(U):
        return "SAKİN"
    if U >= e["guclu"] and gen >= e["genislik"]:
        return "GÜÇLÜ"
    if U >= e["olusuyor"]:
        return "OLUŞUYOR"
    if U >= 1.0:
        return "İZLEME"
    if U <= -e["guclu"] and gen_asagi >= e["genislik"]:
        return "DÜŞÜŞ"
    if U <= -e["olusuyor"]:
        return "ZAYIFLIYOR"
    return "SAKİN"


def asama_serisi(T, e):
    return pd.Series([asama(u, g, ga, e) for u, g, ga in zip(T["U"], T["gen"], T["gen_asagi"])], index=T.index)


def vaka_testi(T, vakalar, e, geriye_gun=365):
    """Her geçmiş vaka için: perakende sıçramadan önceki bir yılda radar ilk ne zaman OLUŞUYOR / GÜÇLÜ dedi?"""
    if T.empty:
        return []
    A = asama_serisi(T, e)
    out = []
    for v in vakalar:
        D = pd.Timestamp(v["perakende_baslangic"])
        pencere = A[(A.index >= D - pd.Timedelta(days=geriye_gun)) & (A.index <= D)]
        if pencere.empty:
            out.append({"vaka": v["ad"], "perakende_baslangic": str(D.date()), "sonuc": "veri yok"})
            continue
        ilk_o = pencere[pencere.isin(["OLUŞUYOR", "GÜÇLÜ"])]
        ilk_g = pencere[pencere == "GÜÇLÜ"]
        out.append({
            "vaka": v["ad"], "perakende_baslangic": str(D.date()),
            "ilk_olusuyor": str(ilk_o.index[0].date()) if len(ilk_o) else None,
            "olusuyor_onculuk_gun": int((D - ilk_o.index[0]).days) if len(ilk_o) else None,
            "ilk_guclu": str(ilk_g.index[0].date()) if len(ilk_g) else None,
            "guclu_onculuk_gun": int((D - ilk_g.index[0]).days) if len(ilk_g) else None,
            "sonuc": "yakalandı" if len(ilk_o) else "kaçırıldı",
        })
    return out


def alarm_sikligi(T, e, ara_gun=60):
    """Tüm geçmişte yılda kaç kez yeni bir yukarı alarm (OLUŞUYOR ya da üstü) başladı: radarın gürültü düzeyi."""
    if T.empty:
        return None
    A = asama_serisi(T, e)
    aktif = A.isin(["OLUŞUYOR", "GÜÇLÜ"])
    baslangic, son_aktif = [], None
    for t, a in aktif.items():
        if a:
            if son_aktif is None or (t - son_aktif).days > ara_gun:
                baslangic.append(t)
            son_aktif = t
    yil = max((A.index[-1] - A.index[0]).days / 365.25, 1e-9)
    return {"alarm_sayisi": len(baslangic), "yil": round(yil, 1), "yilda": round(len(baslangic) / yil, 1),
            "baslangiclar": [str(t.date()) for t in baslangic[-8:]]}


def haber_orani(gecmis, bu_hafta, min_hafta=4, bakis=8):
    """Bu haftaki haber sayısı / son `bakis` haftanın medyanı. Yeterli geçmiş yoksa None."""
    g = [x for x in gecmis[-bakis:] if x is not None]
    if bu_hafta is None or len(g) < min_hafta:
        return None
    m = float(np.median(g))
    return round(bu_hafta / max(m, 1.0), 2)

"""Geriye dönük test (yürüyen pencere).

- Panel zaman-noktası doğrudur: her veri yayın gecikmesi kadar kaydırılmıştır.
- z-skorlar sadece geçmiş pencereden hesaplanır (rolling), gelecek veri kullanılmaz.
- Ağırlıklar önceden belirlenmiştir; teste uydurulmaz. Bu yüzden her gün bir "test dışı" gündür.
- Sinyaller üst üste binmesin diye ufuk kadar aralıkla değerlendirilir.
- İşlem maliyeti (alış+satış) her sinyalden düşülür.
- Sinyal kapanış verisiyle üretilir; getiri ertesi iş gününden itibaren ölçülür (işlem gecikmesi).
- Sınıflandırma canlı sistemle aynı fonksiyonu kullanır (risk uyarısı dahil).
- TL mevduat getirisi gerçek TL mevduat faizinden (stopaj düşülerek) hesaplanır.
- Varlık getirileri MEVDUATI AŞAN getiri olarak ölçülür: alternatif her zaman TL mevduatta beklemektir.
  "Al" sinyali: varlık − mevduat; "sat / uzak dur" sinyali: mevduat − varlık. (27.11.2026 düzeltmesi;
  öncesinde ham nominal getiri kullanılıyordu ve enflasyonlu dönemde "al" isabetini şişiriyordu.)"""
import numpy as np, pandas as pd
from .ayarlar import ayarlar
from .sinyal import skorla, nihai_sinif, FIYAT, W


def _getiri(fiyat, h, gecikme=0):
    """t gününde üretilen sinyal için, t+gecikme kapanışından t+gecikme+h kapanışına getiri (%)."""
    return (fiyat.shift(-(h + gecikme)) / fiyat.shift(-gecikme) - 1) * 100


GUCLU = ["GÜÇLÜ FIRSAT", "ÇOK GÜÇLÜ FIRSAT"]


def _oncu_sure(v, t, ham, S, K, R, a):
    """Büyük hareketten (t) hemen önceki gün CANLI sınıflandırmayla aynı yönde GÜÇLÜ+ sinyal varsa,
    bu kesintisiz sinyalin kaç gündür sürdüğü. Yoksa None (sistem o hareketi önceden bildirmezdi)."""
    onceki = S.index[S.index < t][-20:]
    sure = 0
    for g in reversed(onceki):
        sk = S.at[g, v]
        if pd.isna(sk) or np.sign(sk) != np.sign(ham):
            break
        sinif, _ = nihai_sinif(v, sk, K[v].loc[g].to_dict(), R.at[g, "R3"], a)
        if sinif not in GUCLU:
            break
        sure += 1
    return sure or None


def calistir(sonuc, isinma_gun=500, islemler=None):
    """Getiri tanımları (her kayıtta ayrı tutulur):
      ham_getiri    : varlığın kendi getirisi (büyük hareket tespiti bununla yapılır)
      mevduat       : aynı ufukta net TL mevduat getirisi
      fazla_getiri  : ham_getiri − mevduat
      net           : yön × fazla_getiri − işlem maliyeti (performans istatistikleri bununla)
    Saklı dönem (teknik.sakli_baslangic, varsayılan 2022-01-01) `sakli_test_ac` false iken HİÇ hesaplanmaz.
    `islemler` listesi verilirse işlem düzeyindeki kayıtlar oraya eklenir (ön kayıtlı test ve bağımsız denetim için)."""
    a = ayarlar(); F = sonuc["F"]; R = sonuc["R"]; fiyat = sonuc["fiyat"]
    ta = a.get("teknik", {})
    sakli = pd.Timestamp(ta.get("sakli_baslangic", "2022-01-01"))
    sakli_acik = bool(ta.get("sakli_test_ac", False))
    istat, rapor = {}, []
    gec = a.get("islem_gecikmesi_gun", 1)
    from .teknik import _mevduat_getirisi
    for ufuk, yum in (("gunluk", 1), ("haftalik", 5)):
        h = a["ufuklar"][ufuk]["ileri_gun"]
        S, K = skorla(F, R, yumusat=yum)
        for v in W:
            if v == "tlmevduat":
                if "a_usdtry" not in fiyat:
                    continue
                # TL'de kalma getirisi = net mevduat faizi (stopaj sonrası) − kur getirisi; alternatif dolar
                faiz = sonuc["P"].get(245)
                if faiz is None or faiz.notna().sum() < 100:
                    faiz = sonuc["P"].get(161)              # mevduat faizi yoksa politika faizi (yaklaşık)
                if faiz is None:
                    continue
                net_faiz = faiz * (1 - a.get("mevduat_stopaj", 0.0))
                ham_g = net_faiz / 252 * h - _getiri(fiyat["a_usdtry"], h, gec)
                mev = pd.Series(0.0, index=ham_g.index)
                maliyet = 0.0
            else:
                if FIYAT[v] not in fiyat:
                    continue
                ham_g = _getiri(fiyat[FIYAT[v]], h, gec)
                mev = _mevduat_getirisi(sonuc, ham_g.index, h)
                maliyet = 2 * a["maliyet_yuzde"].get(v, 0.2)
            fazla = ham_g - mev
            sig = ham_g.rolling(260, min_periods=60).std().shift(h + gec)   # sadece geçmiş oynaklık (ham getiri)
            gunler = S.index[isinma_gun::h]
            if not sakli_acik:
                # sinyal günü değil ÇIKIŞ günü saklı sınırdan önce olmalı (ileri getiri saklı fiyatı kullanmasın)
                fi = fiyat["a_usdtry"] if v == "tlmevduat" else fiyat[FIYAT[v]]
                fidx = fi.index
                cikis = pd.Series([fidx[min(fidx.searchsorted(t) + gec + h, len(fidx) - 1)] for t in gunler], index=gunler)
                gunler = gunler[(cikis < sakli).values]
            kayit = []
            for t in gunler:
                sk = S.at[t, v]
                if pd.isna(sk) or pd.isna(ham_g.get(t)) or pd.isna(fazla.get(t)):
                    continue                               # mevduatı bilinmeyen dönem testten düşer
                sinif, _ = nihai_sinif(v, sk, K[v].loc[t].to_dict(), R.at[t, "R3"], a)
                yon = np.sign(sk) or 1
                net = yon * fazla[t] - maliyet
                kayit.append({"tarih": t, "varlik": v, "ufuk": ufuk, "sinif": sinif, "skor": sk, "yon": int(yon),
                              "donem": "sakli" if t >= sakli else "gelistirme",
                              "ham_getiri": ham_g[t], "mevduat": mev.get(t), "fazla_getiri": fazla[t],
                              "maliyet": maliyet, "net": net, "sigma": sig.get(t)})
            if not kayit:
                continue
            df = pd.DataFrame(kayit)
            if islemler is not None:
                islemler.extend(kayit)
            for sinif, grp in df.groupby("sinif"):
                if sinif == "SİNYAL YOK":
                    continue
                esit = np.concatenate([[0.0], grp["net"].cumsum().values])     # başlangıç 0 dahil
                istat[f"{v}|{ufuk}|{sinif}"] = {
                    "n": int(len(grp)), "isabet": float((grp["net"] > 0).mean()),
                    "yanlis": float((grp["net"] <= 0).mean()), "ort_net": float(grp["net"].mean()),
                    "medyan_getiri": float((np.sign(grp["skor"]) * grp["fazla_getiri"]).median()),
                    "sigma": float(grp["sigma"].median()) if grp["sigma"].notna().any() else 0.0,
                    # aritmetik toplam üzerinden en büyük geri çekilme; bileşik portföy düşüşü DEĞİLDİR
                    "toplam_dusus_aritmetik": float((esit - np.maximum.accumulate(esit)).min())}
            # büyük hareket: HAM varlık getirisi geçmiş oynaklığın 2 katını aşan dönemler
            buyuk = df[df["ham_getiri"].abs() > 2 * df["sigma"]]
            dogru_yon = np.sign(buyuk["skor"]) == np.sign(buyuk["ham_getiri"])
            yakalanan = (buyuk["sinif"].isin(GUCLU) & dogru_yon).mean() if len(buyuk) else np.nan
            sure = [x for x in (_oncu_sure(v, t, hg, S, K, R, a) for t, hg in zip(buyuk["tarih"], buyuk["ham_getiri"]))
                    if x is not None]
            rapor.append({"varlik": v, "ufuk": ufuk, "toplam_gun": int(len(df)),
                          "donem": "tum" if sakli_acik else "gelistirme",
                          "guclu_ve_ustu": int(df["sinif"].isin(GUCLU).sum()),
                          "isabet_guclu": _ort(df, GUCLU, "isabet"),
                          "ort_net_guclu": _ort(df, GUCLU, "net"),
                          "risk_uyarisi_n": int((df["sinif"] == "RİSK UYARISI").sum()),
                          "isabet_risk": _ort(df, ["RİSK UYARISI"], "isabet"),
                          "buyuk_hareket": int(len(buyuk)),
                          "kacirma_orani": None if pd.isna(yakalanan) else round(1 - float(yakalanan), 2),
                          "oncu_yakalanan": len(sure),
                          "ort_oncu_sure_gun": round(float(np.mean(sure)), 1) if sure else None})
    return istat, rapor


def _ort(df, siniflar, tur):
    g = df[df["sinif"].isin(siniflar)]
    if g.empty:
        return None
    return round(float((g["net"] > 0).mean()), 2) if tur == "isabet" else round(float(g["net"].mean()), 2)

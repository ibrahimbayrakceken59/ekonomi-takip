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


def calistir(sonuc, isinma_gun=500):
    a = ayarlar(); F = sonuc["F"]; R = sonuc["R"]; fiyat = sonuc["fiyat"]
    istat, rapor = {}, []
    gec = a.get("islem_gecikmesi_gun", 1)
    for ufuk, yum in (("gunluk", 1), ("haftalik", 5)):
        h = a["ufuklar"][ufuk]["ileri_gun"]
        S, K = skorla(F, R, yumusat=yum)
        for v in W:
            if v == "tlmevduat":
                if "a_usdtry" not in fiyat:
                    continue
                # TL'de kalma getirisi = net mevduat faizi (stopaj sonrası) − kur getirisi
                faiz = sonuc["P"].get(245)
                if faiz is None or faiz.notna().sum() < 100:
                    faiz = sonuc["P"].get(161)              # mevduat faizi yoksa politika faizi (yaklaşık)
                if faiz is None:
                    continue
                net_faiz = faiz * (1 - a.get("mevduat_stopaj", 0.0))
                g = net_faiz / 252 * h - _getiri(fiyat["a_usdtry"], h, gec)
                maliyet = 0.0
            else:
                if FIYAT[v] not in fiyat:
                    continue
                from .teknik import _mevduat_getirisi
                g = _getiri(fiyat[FIYAT[v]], h, gec)
                g = g - _mevduat_getirisi(sonuc, g.index, h)       # mevduatı aşan getiri
                maliyet = 2 * a["maliyet_yuzde"].get(v, 0.2)
            sig = g.rolling(260, min_periods=60).std().shift(h + gec)   # sadece geçmiş oynaklık
            gunler = S.index[isinma_gun::h]
            kayit = []
            for t in gunler:
                sk = S.at[t, v]
                if pd.isna(sk) or pd.isna(g.get(t)):
                    continue
                sinif, _ = nihai_sinif(v, sk, K[v].loc[t].to_dict(), R.at[t, "R3"], a)
                yon = np.sign(sk) or 1
                net = yon * g[t] - maliyet
                kayit.append({"tarih": t, "sinif": sinif, "skor": sk, "net": net, "ham": g[t], "sigma": sig.get(t)})
            if not kayit:
                continue
            df = pd.DataFrame(kayit)
            buyuk = df[df["ham"].abs() > 2 * df["sigma"]]
            for sinif, grp in df.groupby("sinif"):
                if sinif == "SİNYAL YOK":
                    continue
                esit = grp["net"].cumsum()
                dd = float((esit - esit.cummax()).min()) if len(esit) else 0.0
                istat[f"{v}|{ufuk}|{sinif}"] = {
                    "n": int(len(grp)), "isabet": float((grp["net"] > 0).mean()),
                    "yanlis": float((grp["net"] <= 0).mean()), "ort_net": float(grp["net"].mean()),
                    "medyan_getiri": float((np.sign(grp["skor"]) * grp["ham"]).median()),
                    "sigma": float(grp["sigma"].median()) if grp["sigma"].notna().any() else 0.0,
                    "max_dusus": dd}
            # yakalama: büyük hareket gününde GÜÇLÜ+ sinyal VAR ve YÖNÜ hareketle aynı (ters yönlü güçlü sinyal başarı değildir)
            dogru_yon = np.sign(buyuk["skor"]) == np.sign(buyuk["ham"])
            yakalanan = (buyuk["sinif"].isin(["GÜÇLÜ FIRSAT", "ÇOK GÜÇLÜ FIRSAT"]) & dogru_yon).mean() if len(buyuk) else np.nan
            # öncü süre: büyük hareketten önceki son 20 günde hareketle AYNI YÖNDEKİ ilk GÜÇLÜ+ sinyal kaç gün önce geldi
            tam = S[v]
            sure = []
            for t, ham in zip(buyuk["tarih"], buyuk["ham"]):
                pencere = tam.loc[:t].iloc[-21:-1]
                guclu = pencere[(pencere.abs() >= a["sinyal"]["guclu"]["skor"]) & (np.sign(pencere) == np.sign(ham))]
                if len(guclu):
                    sure.append(len(pencere) - list(pencere.index).index(guclu.index[0]))
            rapor.append({"varlik": v, "ufuk": ufuk, "toplam_gun": int(len(df)),
                          "guclu_ve_ustu": int(df["sinif"].isin(["GÜÇLÜ FIRSAT", "ÇOK GÜÇLÜ FIRSAT"]).sum()),
                          "isabet_guclu": _ort(df, ["GÜÇLÜ FIRSAT", "ÇOK GÜÇLÜ FIRSAT"], "isabet"),
                          "ort_net_guclu": _ort(df, ["GÜÇLÜ FIRSAT", "ÇOK GÜÇLÜ FIRSAT"], "net"),
                          "risk_uyarisi_n": int((df["sinif"] == "RİSK UYARISI").sum()),
                          "isabet_risk": _ort(df, ["RİSK UYARISI"], "isabet"),
                          "buyuk_hareket": int(len(buyuk)),
                          "kacirma_orani": None if pd.isna(yakalanan) else round(1 - float(yakalanan), 2),
                          "ort_oncu_sure_gun": round(float(np.mean(sure)), 1) if sure else None})
    return istat, rapor


def _ort(df, siniflar, tur):
    g = df[df["sinif"].isin(siniflar)]
    if g.empty:
        return None
    return round(float((g["net"] > 0).mean()), 2) if tur == "isabet" else round(float(g["net"].mean()), 2)

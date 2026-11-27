"""Trend katmanı (Sürüm 3): literatürde en sağlam kanıtı olan basit trend takibi + makro süzgeçle birleşik sinyal.

Bileşenler (parametreler standart değerlerde SABİT; geçmiş veride ayar yapılmaz):
- 12 aylık (252 iş günü) ve 3 aylık (63 iş günü) zaman serisi momentumu (Moskowitz, Ooi, Pedersen 2012)
- 200 günlük ortalamaya göre konum
- 55 günlük kırılım, 20 günlük ters kırılımda çıkış (Kaplumbağa kuralları)
- Stop mesafesi: 2 × ortalama günlük hareket (kapanış verisiyle ATR vekili)

Birleşik sinyal = trend yönü, ancak makro skor ters yönde güçlü değilse (değer + carry + risk, mevcut model).
Üçlü karşılaştırma: sadece makro / sadece trend / birleşik. Saklı dönem (varsayılan 2022+) kalibrasyona kadar
HESAPLANMAZ; ayarlardaki `sakli_test_ac` true yapıldığında tek seferlik açılır.
"""
import numpy as np, pandas as pd
from .ayarlar import ayarlar
from .sinyal import skorla, FIYAT, VARLIK_ADI

VARSAYILAN = {"ufuk": 20, "trend_esik": 0.5, "makro_esik": 1.0, "atr_kat": 2.0, "min_stop_yuzde": 2.0,
              "sakli_baslangic": "2022-01-01", "sakli_test_ac": False, "isinma_gun": 300}
YON_AD = {"usdtry": ("dolar yükseliş", "dolar düşüş"), "gramaltin": ("yükseliş", "düşüş"),
          "xu100": ("yükseliş", "düşüş"), "xbank": ("yükseliş", "düşüş")}


def _ayar():
    a = dict(VARSAYILAN); a.update(ayarlar().get("teknik", {}) or {})
    return a


def _kirilim(f, gir=55, cik=20):
    """55 günlük zirve/dip kırılımında pozisyon, 20 günlük ters kırılımda çıkış: +1 / -1 / 0."""
    ust, alt = f.rolling(gir).max().shift(1), f.rolling(gir).min().shift(1)
    cu, ca = f.rolling(cik).min().shift(1), f.rolling(cik).max().shift(1)
    durum, d = [], 0.0
    for x, u, l, xu, xa in zip(f.values, ust.values, alt.values, cu.values, ca.values):
        if np.isnan(u):
            durum.append(np.nan); continue
        if x > u:
            d = 1.0
        elif x < l:
            d = -1.0
        elif d == 1.0 and x < xu:
            d = 0.0
        elif d == -1.0 and x > xa:
            d = 0.0
        durum.append(d)
    return pd.Series(durum, index=f.index)


def ozellikler(f):
    """Tek varlığın trend özellikleri ve trend skoru (−1…+1)."""
    f = f.dropna()
    t = pd.DataFrame(index=f.index)
    t["r252"] = f.pct_change(252, fill_method=None) * 100
    t["r63"] = f.pct_change(63, fill_method=None) * 100
    t["sma200"] = (f / f.rolling(200).mean() - 1) * 100
    t["kirilim"] = _kirilim(f)
    t["atr"] = f.diff().abs().rolling(20).mean()
    parcalar = pd.concat([np.sign(t["r252"]), np.sign(t["r63"]), np.sign(t["sma200"]), t["kirilim"]], axis=1)
    t["skor"] = parcalar.mean(axis=1, skipna=False)
    t["fiyat"] = f
    return t


def _birlesik(T, S, a):
    """Birleşik pozisyon: trend yeterince net ve makro ters yönde güçlü değilse trend yönü."""
    tr = np.sign(T).where(T.abs() >= a["trend_esik"], 0.0)
    ters = (np.sign(S) == -tr) & (S.abs() >= a["makro_esik"])
    return tr.where(~ters, 0.0).fillna(0.0)


def analiz(sonuc):
    """Son gün için varlık başına trend durumu, makro uyumu ve birleşik sinyal."""
    a = _ayar()
    S, _ = skorla(sonuc["F"], sonuc["R"])
    out = []
    for v, fk in FIYAT.items():
        if fk not in sonuc["fiyat"]:
            continue
        t = ozellikler(sonuc["fiyat"][fk])
        if t["skor"].dropna().empty:
            continue
        son = t.dropna(subset=["skor"]).iloc[-1]
        s_makro = float(S[v].reindex(t.index).ffill().iloc[-1]) if v in S else np.nan
        poz = float(_birlesik(pd.Series([son["skor"]]), pd.Series([s_makro]), a).iloc[0])
        uyum = ("trend zayıf" if abs(son["skor"]) < a["trend_esik"]
                else "uyumlu" if np.sign(s_makro) == np.sign(son["skor"]) and abs(s_makro) >= a["makro_esik"]
                else "makro ters, işlem yok" if np.sign(s_makro) == -np.sign(son["skor"]) and abs(s_makro) >= a["makro_esik"]
                else "makro nötr")
        mesafe = max(a["atr_kat"] * son["atr"], son["fiyat"] * a["min_stop_yuzde"] / 100)
        stop = son["fiyat"] - poz * mesafe if poz else None
        out.append({
            "varlik": v, "varlik_adi": VARLIK_ADI[v], "tarih": str(t.dropna(subset=["skor"]).index[-1].date()),
            "fiyat": round(float(son["fiyat"]), 4), "trend_skor": round(float(son["skor"]), 2),
            "r252": round(float(son["r252"]), 1), "r63": round(float(son["r63"]), 1),
            "sma200": round(float(son["sma200"]), 1), "kirilim": int(son["kirilim"]),
            "makro_skor": None if np.isnan(s_makro) else round(s_makro, 2), "uyum": uyum,
            "birlesik": "yok" if poz == 0 else YON_AD[v][0 if poz > 0 else 1],
            "stop": None if stop is None else round(float(stop), 4),
            "stop_mesafe_yuzde": None if stop is None else round(float(mesafe / son["fiyat"] * 100), 2),
        })
    return out


def _mevduat_getirisi(sonuc, idx, h):
    """Aynı ufukta TL mevduatın net (stopaj sonrası) getirisi, %. Mevduat faizi yoksa politika faizi.
    Faiz bilgisi olmayan günlerde NaN döner (0 DEĞİL): bilinmeyen mevduat getirisi sıfır sayılırsa
    fazla getiri ham getiriye eşit olur ve sonuç iyimser çıkar. Bu günler testten düşer."""
    A = ayarlar(); P = sonuc.get("P")
    nan = pd.Series(np.nan, index=idx)
    if P is None:
        return nan
    faiz = P.get(245)
    if faiz is None or faiz.notna().sum() < 100:
        faiz = P.get(161)
    if faiz is None:
        return nan
    return faiz.reindex(idx).ffill() * (1 - A.get("mevduat_stopaj", 0.0)) / 252 * h


def karsilastir(sonuc):
    """Üç modelin karşılaştırmalı testi: 20 günlük ufuk, ertesi gün uygulama, maliyet düşülür, örtüşmeyen adımlar.
    Getiri TL mevduata GÖRE ölçülür: "yükseliş" sinyali varlık mevduatı geçerse, "düşüş" sinyali mevduat varlığı geçerse kazanır.
    Al-tut sütunu da mevduata göre fazla getiridir (Türkiye'de nominal getiri enflasyonla şişer).
    Geliştirme dönemi her zaman raporlanır; saklı dönem yalnızca `sakli_test_ac` açıkken."""
    a = _ayar(); A = ayarlar(); h = a["ufuk"]; gec = A.get("islem_gecikmesi_gun", 1)
    S, _ = skorla(sonuc["F"], sonuc["R"])
    sakli = pd.Timestamp(a["sakli_baslangic"])
    rapor = []
    for v, fk in FIYAT.items():
        if fk not in sonuc["fiyat"] or v not in S:
            continue
        f = sonuc["fiyat"][fk].dropna()
        t = ozellikler(f)
        g = (f.shift(-(h + gec)) / f.shift(-gec) - 1) * 100 - _mevduat_getirisi(sonuc, f.index, h)  # TL mevduata göre fazla getiri
        mal = A.get("maliyet_yuzde", {}).get(v, 0.2)
        s = S[v].reindex(f.index).ffill()
        poz = {"makro": np.sign(s).where(s.abs() >= a["makro_esik"], 0.0),
               "trend": np.sign(t["skor"]).where(t["skor"].abs() >= a["trend_esik"], 0.0),
               "birlesik": _birlesik(t["skor"], s, a)}
        gunler = f.index[a["isinma_gun"]::h]
        for donem, maske in (("gelistirme", gunler < sakli), ("sakli", gunler >= sakli)):
            if donem == "sakli" and not a["sakli_test_ac"]:
                continue
            gd = gunler[maske]
            altut = g.reindex(gd).dropna()
            for m, p in poz.items():
                pp = p.reindex(gd).fillna(0.0); gg = g.reindex(gd)
                k = (pp != 0) & gg.notna()
                net = pp[k] * gg[k] - mal
                rapor.append({"varlik": v, "varlik_adi": VARLIK_ADI[v], "donem": donem, "model": m,
                              "islem": int(k.sum()),
                              "isabet": None if k.sum() == 0 else round(float((net > 0).mean()), 2),
                              "ort_net": None if k.sum() == 0 else round(float(net.mean()), 2),
                              "toplam_net": None if k.sum() == 0 else round(float(net.sum()), 1),
                              "al_tut_ort": None if altut.empty else round(float(altut.mean()), 2),
                              "baslangic": str(gd.min().date()) if len(gd) else None,
                              "bitis": str(gd.max().date()) if len(gd) else None})
    return rapor


def ileri_kayit(kayit, analiz_cikti, fiyatlar, ufuk_gun=28):
    """İLERİYE DÖNÜK TEST: geçmiş veride denenmiş ve elenmiş trend katmanına ikinci şans, ama dürüst biçimde.
    Her çalışmada o günkü trend, makro ve birleşik kararı (veri tarihiyle) kaydeder; ufuk dolunca gerçekleşen
    getiriyi yazar. Parametreler değiştirilmez; yalnızca gelecekte ne olduğuna bakılır (geçmişe uydurma yok).
    kayit: önceki liste; analiz_cikti: analiz() çıktısı; fiyatlar: {varlik: pd.Series}."""
    K = {(k["varlik"], k["tarih"]): k for k in (kayit or [])}
    for a in analiz_cikti:
        anahtar = (a["varlik"], a["tarih"])
        if anahtar not in K:
            K[anahtar] = {"varlik": a["varlik"], "tarih": a["tarih"], "fiyat": a["fiyat"],
                          "trend": int(np.sign(a["trend_skor"])) if abs(a["trend_skor"]) >= _ayar()["trend_esik"] else 0,
                          "makro": None if a["makro_skor"] is None else int(np.sign(a["makro_skor"])),
                          "birlesik": a["birlesik"], "getiri": None}
    for k in K.values():
        if k["getiri"] is not None:
            continue
        f = fiyatlar.get(k["varlik"])
        if f is None or f.empty:
            continue
        sonra = f[f.index >= pd.Timestamp(k["tarih"]) + pd.Timedelta(days=ufuk_gun)]
        if len(sonra):
            k["getiri"] = round(float((sonra.iloc[0] / k["fiyat"] - 1) * 100), 2)
            k["bitis"] = str(sonra.index[0].date())
    return sorted(K.values(), key=lambda k: (k["tarih"], k["varlik"]))


def ileri_ozet(kayit):
    """Ufku dolmuş kayıtlarda trend ve makro yönünün isabeti (yön doğru mu)."""
    biten = [k for k in kayit if k.get("getiri") is not None]
    out = {"kayit": len(kayit), "biten": len(biten)}
    for ad in ("trend", "makro"):
        L = [k for k in biten if k.get(ad)]
        if L:
            out[ad] = {"n": len(L), "isabet": round(sum(np.sign(k["getiri"]) == k[ad] for k in L) / len(L), 2)}
    return out

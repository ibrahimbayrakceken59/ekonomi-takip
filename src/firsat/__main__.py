"""Fırsat Radarı çalıştırıcı.

  python -m firsat gunluk     fiyat ve haberleri günceller; bir tema OLUŞUYOR / GÜÇLÜ aşamasına yükselirse anında bildirir
  python -m firsat haftalik   gunluk + tüm temaların haftalık özetini ve geçmiş vaka sınamasını gönderir
  python -m firsat demo       internetsiz, sentetik veriyle uçtan uca deneme
"""
import csv
import json
import re
import sys
from datetime import datetime

import numpy as np
import pandas as pd
import yaml

from . import CONFIG, DATA, KOK, RAPOR, SURUM, mevzuat, raf, sepet, skor, telegram, veri

KOK_DB = KOK / "data" / "ekotakip.db"          # ana sistemin veritabanı (iş akışı veri dalından getirir)

ISARET = {"GÜÇLÜ": "🟢🟢", "OLUŞUYOR": "🟢", "İZLEME": "🟡", "SAKİN": "⚪", "ZAYIFLIYOR": "🔵", "DÜŞÜŞ": "🔵🔵"}
ANLAM = {
    "GÜÇLÜ": "Zincirin başı güçlü ve geniş tabanlı yükseliyor. Geçmişte bu aşama mağaza fiyatı artışından önce geldi.",
    "OLUŞUYOR": "Zincirin başında belirgin hareket var; henüz geniş tabanlı değil.",
    "İZLEME": "Hafif hareket; tek başına anlamlı değil.",
    "SAKİN": "Olağan seyir.",
    "ZAYIFLIYOR": "Zincirin başı geriliyor; fiyat baskısı azalıyor olabilir.",
    "DÜŞÜŞ": "Zincirin başı geniş tabanlı düşüyor; bolluk ve fiyat düşüşü işareti. Alım için beklemek lehte olabilir.",
}


def _temalar():
    with open(CONFIG / "firsat_temalar.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _durum_oku():
    p = DATA / "durum.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _durum_yaz(d):
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "durum.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def _haber_gecmisi():
    p = DATA / "haber.csv"
    if not p.exists():
        return pd.DataFrame(columns=["hafta", "tema", "toplam"])
    return pd.read_csv(p)


def _haber_kaydet(df):
    DATA.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATA / "haber.csv", index=False, quoting=csv.QUOTE_MINIMAL)


def analiz(cfg, fiyat_fn=veri.fiyat_cek, haber_fn=veri.haber_say, bugun=None):
    e = cfg["esik"]
    bugun = pd.Timestamp(bugun or pd.Timestamp.today().normalize())
    hafta = f"{bugun.isocalendar().year}-H{bugun.isocalendar().week:02d}"
    onbellek, eksik = {}, []

    def f(s):
        if s not in onbellek:
            onbellek[s] = fiyat_fn(s)
            if onbellek[s].empty:
                eksik.append(s)
        return onbellek[s]

    HG = _haber_gecmisi()
    yeni_haber, sonuc = [], []
    for kod, t in cfg["temalar"].items():
        zler, semboller = {}, []
        for y in t["yukari"]:
            try:
                s = f(y["sembol"])
                if s.empty:
                    continue
                k = f(y["kiyas"]) if y.get("kiyas") else None
                z = skor.zincir_z(s, k, e["pencere_gun"], e["gecmis_gun"])
                z = z[z.index <= bugun]
                if z.dropna().empty:
                    continue
                zler[y["sembol"]] = z
                once = s[s.index <= bugun - pd.Timedelta(days=91)]
                semboller.append({"sembol": y["sembol"], "z": round(float(z.dropna().iloc[-1]), 2),
                                  "getiri_3ay": round(float((s[s.index <= bugun].iloc[-1] / once.iloc[-1] - 1) * 100), 1) if len(once) else None})
            except Exception as hata:                     # tek sembolün hatası radarı durdurmaz
                print(f"UYARI: {y['sembol']} işlenemedi: {type(hata).__name__}: {hata}")
                eksik.append(y["sembol"])
        T = skor.tema_serisi(zler)
        T = T[T.index <= bugun]
        son = T.iloc[-1] if len(T) else None
        a = skor.asama(son["U"], son["gen"], son["gen_asagi"], e) if son is not None else "SAKİN"
        # haber
        toplam, alinan = 0, 0
        for dil in ("en", "tr"):
            for q in (t.get("haber") or {}).get(dil, []) or []:
                n = haber_fn(q, dil)
                if n is not None:
                    toplam += n; alinan += 1
        bu_hafta = toplam if alinan else None
        gecmis = HG[(HG["tema"] == kod) & (HG["hafta"] != hafta)].sort_values("hafta")["toplam"].tolist()
        oran = skor.haber_orani(gecmis, bu_hafta)
        if bu_hafta is not None:
            yeni_haber.append({"hafta": hafta, "tema": kod, "toplam": bu_hafta})
        sonuc.append({
            "tema": kod, "ad": t["ad"], "asama": a, "anlam": ANLAM[a],
            "skor": None if son is None else round(float(son["U"]), 2),
            "genislik": None if son is None else round(float(son["gen"]), 2),
            "skor_1ay_once": round(float(T["U"].iloc[-22]), 2) if len(T) > 22 else None,
            "semboller": sorted(semboller, key=lambda x: -x["z"]),
            "haber_bu_hafta": bu_hafta, "haber_orani": oran,
            "haber_teyidi": bool(oran is not None and oran >= e["haber_sicrama"]),
            "senin_icin": t.get("senin_icin", ""),
            "vaka_testi": skor.vaka_testi(T, t.get("vaka") or [], e),
            "alarm_sikligi": skor.alarm_sikligi(T, e),
        })
    if yeni_haber:
        eski = HG["hafta"].eq(hafta) & HG["tema"].isin([h["tema"] for h in yeni_haber])
        HG = pd.concat([HG[~eski], pd.DataFrame(yeni_haber)], ignore_index=True)
    sonuc.sort(key=lambda x: (-skor.ASAMA_SIRA[x["asama"]], -(x["skor"] or -9)))
    return {"zaman": datetime.now().strftime("%Y-%m-%d %H:%M"), "surum": SURUM, "hafta": hafta,
            "temalar": sonuc, "alinamayan_semboller": sorted(set(eksik))}, HG


def _csv_oku(ad):
    p = DATA / ad
    return pd.read_csv(p, dtype={"id": str}) if p.exists() else None


def raf_adimi(cfg, rapor, fiyat_fn=veri.fiyat_cek, raf_fn=raf.cek, bugun=None, bekle=3, onceki_kat=None,
              sepet_fn=sepet.cek_urun):
    """Zincirin sonu: Türkiye raf fiyatlarını kaydeder, endeksler, temaya 'raf' bilgisi ve karne ekler."""
    e = cfg["esik"]
    bugun = pd.Timestamp(bugun or pd.Timestamp.today().normalize())
    kat = [k for t in cfg["temalar"].values() for k in (t.get("raf") or {}).get("kategoriler", [])]
    kat += [k for k in cfg.get("raf_izleme", []) if k not in kat]
    if not kat:
        return rapor
    G, alinamayan = raf.kaydet(_csv_oku("raf.csv"), kat, bugun, raf_fn, bekle)
    DATA.mkdir(parents=True, exist_ok=True)
    G.to_csv(DATA / "raf.csv", index=False)
    # sabit ürün sepeti (yalnızca kayıt; bildirim üretmez)
    try:
        sk = e.get("sepet_kategoriler", [])
        pop = {k: v for k, v in getattr(raf.kaydet, "son_populer", {}).items() if k in sk}
        U, Gz = sepet.gunluk(_csv_oku("sepet_urunler.csv"), _csv_oku("sepet.csv"), pop,
                             bugun.strftime("%Y-%m-%d"), e, sepet_fn, bekle)
        U.to_csv(DATA / "sepet_urunler.csv", index=False)
        Gz.to_csv(DATA / "sepet.csv", index=False)
        bg = Gz[Gz["tarih"] == bugun.strftime("%Y-%m-%d")]
        rapor["sepet"] = {"aktif_urun": int((U["durum"] == "aktif").sum()), "bugun_gozlem": int(len(bg)),
                          "bugun_tamam": int((bg["ayristirma"] == "tamam").sum())}
    except Exception as hata:
        print(f"UYARI: sepet adımı çalışmadı: {type(hata).__name__}: {hata}")
        rapor["sepet_hata"] = f"{type(hata).__name__}: {hata}"
    kur = fiyat_fn("TRY=X")
    ozet = []
    for t in rapor["temalar"]:
        rc = cfg["temalar"][t["tema"]].get("raf") or {}
        if not rc:
            continue
        kats = []
        for k in rc.get("kategoriler", []):
            tl = raf.endeks(G, k)
            usd = pd.Series(dtype=float)             # kur yoksa dolar endeksi YOK (TL'yi dolar diye göstermez)
            if not tl.empty and not kur.empty:
                kk = kur.reindex(tl.index, method="ffill")
                if kk.notna().all():
                    usd = tl / kk * float(kk.iloc[0])
            u30 = raf.degisim(usd, 30)
            son_gecerli = bool(len(tl)) and pd.notna(tl.iloc[-1])
            d = raf.durum(t["asama"], u30, raf.gun_sayisi(tl), e, son_gecerli)
            kats.append({"kategori": k, "gun": raf.gun_sayisi(tl), "urun": int((G["kategori"] == k).groupby(G["tarih"]).sum().iloc[-1]) if (G["kategori"] == k).any() else 0,
                         "tl_30": raf.degisim(tl, 30), "usd_30": u30, "durum": d})
            ozet.append({"tema": t["tema"], "kategori": k, "durum": d, "seri": tl})
        sira = ["AÇIK", "BAŞLADI", "FİYATLANDI", "raf yükseliyor, baş sakin", "sakin", "veri eksik", "veri birikiyor"]
        t["raf"] = kats
        t["raf_durum"] = min((x["durum"] for x in kats), key=sira.index) if kats else None
        puan, etiket = raf.stok_puani(rc.get("stok"))
        t["stok"] = {**(rc.get("stok") or {}), "puan": puan, "etiket": etiket}
    stopaj = e.get("mevduat_stopaj", 0.175)
    mev = raf.mevduat_net_yillik(KOK_DB, stopaj) if KOK_DB.exists() else None
    if mev is None:
        mev = e.get("mevduat_net_yillik_yedek")
        print(f"UYARI: mevduat faizi ana veritabanından okunamadı; yedek değer: {mev}")
    rapor["mevduat_net_yillik"] = mev
    K = raf.karne_guncelle(_csv_oku("karne.csv"), ozet, bugun, e, mev, kur, model_surumu=SURUM,
                           onceki_durum=onceki_kat or {})
    rapor["raf_kategori_durum"] = {o["kategori"]: o["durum"] for o in ozet}
    K.to_csv(DATA / "karne.csv", index=False)
    rapor["karne"] = K.to_dict("records")
    rapor["raf_izleme"] = []
    for k in cfg.get("raf_izleme", []):
        tl = raf.endeks(G, k)
        usd = pd.Series(dtype=float)
        if not tl.empty and not kur.empty:
            kk = kur.reindex(tl.index, method="ffill")
            if kk.notna().all():
                usd = tl / kk * float(kk.iloc[0])
        rapor["raf_izleme"].append({"kategori": k, "gun": raf.gun_sayisi(tl),
                                    "tl_30": raf.degisim(tl, 30), "usd_30": raf.degisim(usd, 30)})
    rapor["raf_alinamayan"] = alinamayan
    return rapor


KATEGORI_AD = {"ram": "RAM", "ssd": "SSD", "ekran-karti": "Ekran kartı"}


def raf_satiri(t, onek="Türkiye raf fiyatı: "):
    if not t.get("raf"):
        return None
    parca = []
    for k in t["raf"]:
        ad = KATEGORI_AD.get(k["kategori"], k["kategori"])
        if k["usd_30"] is None or k["tl_30"] is None:
            parca.append(f"{ad}: kayıt birikiyor ({k['gun']} gün)")
        else:
            parca.append(f"{ad} 30 günde TL %{k['tl_30']:+.0f}, dolar %{k['usd_30']:+.0f}")
    s = onek + "; ".join(parca) + "."
    if t.get("raf_durum") in raf.DURUM_METNI:
        s += "\n" + raf.DURUM_METNI[t["raf_durum"]]
    return s


def stok_satiri(t):
    st = t.get("stok") or {}
    if not st.get("etiket"):
        return None
    s = f"Stoklanabilirlik: {st['etiket']}. Tutma süresi: {st.get('tutma', '?')}."
    if st.get("risk"):
        s += f"\nRisk: {st['risk']}"
    return s


def karne_metni(K):
    """Karne: kesin kâr iddiası yerine başabaş. Satış iskontosu ölçülmediği için, fırsatın ekonomik olması
    için ürünün güncel raf fiyatının en az yüzde kaçına satılması gerektiği gösterilir."""
    if not K:
        return None
    s = ["📒 Stoklama karnesi (sanal alım)"]
    for r in K[-6:]:
        ad = KATEGORI_AD.get(r["kategori"], r["kategori"])
        bas = f"• {ad}, {r['acilis']} alım ({r.get('durum', '')}): raf %{float(r['brut_yuzde']):+.0f}"
        if pd.isna(r.get("azami_iskonto_mevduat")):
            s.append(bas + " (mevduat bilgisi yok)")
            continue
        m = float(r["azami_iskonto_mevduat"])
        bas += (f". Mevduatı geçmek için en fazla %{m:.0f} iskontoyla satmak gerekir" if m > 0
                else ". İskontosuz satış bile mevduatı geçemiyor")
        if pd.notna(r.get("azami_iskonto_doviz")):
            d = float(r["azami_iskonto_doviz"])
            bas += f"; doları geçmek için en fazla %{d:.0f}" if d > 0 else "; doları geçemiyor"
        s.append(bas + ".")
    return "\n".join(s)


KISA_ANLAM = {
    "GÜÇLÜ": "Zincirin başında güçlü ve yaygın yükseliş var. Geçmişte bu tür hareket mağaza zamlarından önce geldi.",
    "OLUŞUYOR": "Zincirin başında yükseliş başladı, henüz yaygın değil.",
    "DÜŞÜŞ": "Zincirin başında yaygın düşüş var; fiyatlar gevşeyebilir, alımı ertelemek lehte olabilir.",
    "ZAYIFLIYOR": "Zincirin başı geriliyor; fiyat baskısı azalıyor olabilir.",
}


def _ort_getiri(t):
    g = [x["getiri_3ay"] for x in t["semboller"] if x.get("getiri_3ay") is not None]
    return sum(g) / len(g) if g else None


def tema_metni(t):
    s = [f"{ISARET[t['asama']]} {t['ad']}: {t['asama']}"]
    if t["asama"] in KISA_ANLAM:
        s.append(KISA_ANLAM[t["asama"]])
    g = _ort_getiri(t)
    if g is not None:
        s.append(f"Üretici ve ham madde fiyatları 3 ayda ortalama %{g:+.0f}.")
    if t.get("haber_teyidi"):
        s.append("Haberlerde de konu belirgin şekilde sıklaştı.")
    for ek in (raf_satiri(t), stok_satiri(t) if t.get("raf_durum") in ("AÇIK", "BAŞLADI") else None):
        if ek:
            s.append(ek)
    return "\n".join(s)


def ozet_metni(r):
    one = [t for t in r["temalar"] if t["asama"] in ("GÜÇLÜ", "OLUŞUYOR", "DÜŞÜŞ")]
    kisa = lambda ad: re.sub(r"\s*\(.*?\)", "", ad)
    izle = [kisa(t["ad"]) for t in r["temalar"] if t["asama"] in ("İZLEME", "ZAYIFLIYOR")]
    sakin = [kisa(t["ad"]) for t in r["temalar"] if t["asama"] == "SAKİN"]
    s = ["🔭 Fırsat Radarı · Haftalık", ""]
    s.append(f"Bu hafta {len(one)} konu öne çıkıyor." if one else "Bu hafta öne çıkan bir konu yok.")
    for t in one:
        s += ["", tema_metni(t)]
    if izle:
        s += ["", "İzlemede: " + ", ".join(izle)]
    if sakin:
        s += ["", "Sakin: " + ", ".join(sakin)]
    rafli = [t for t in r["temalar"] if t.get("raf") and t not in one]
    if rafli:
        s += ["", "Raf takibi: " + " ".join(raf_satiri(t, "") for t in rafli)]
    km = karne_metni(r.get("karne"))
    if km:
        s += ["", km]
    vk = [v for t in r["temalar"] for v in t["vaka_testi"] if v["sonuc"] in ("yakalandı", "kaçırıldı")]
    yak = [v for v in vk if v["sonuc"] == "yakalandı"]
    if vk:
        ort = round(sum(v["olusuyor_onculuk_gun"] for v in yak) / len(yak)) if yak else None
        s += ["", f"Geçmiş sınama: {len(vk)} krizin {len(yak)} tanesi mağaza zammından" +
              (f" ortalama {ort} gün önce yakalanırdı." if ort else " önce yakalanamazdı.")]
    s += ["", "İşlem önerisi değildir."]
    return "\n".join(s)


def calistir(mod="gunluk", fiyat_fn=veri.fiyat_cek, haber_fn=veri.haber_say, bildir=True, bugun=None,
             raf_fn=raf.cek, bekle=3, sepet_fn=sepet.cek_urun, rg_fn=mevzuat.gunluk):
    cfg = _temalar()
    rapor, HG = analiz(cfg, fiyat_fn, haber_fn, bugun)
    _haber_kaydet(HG)
    if rg_fn is not None:
        try:                                               # günlük Resmî Gazete kaydı (bildirim yok)
            MG, rapor["mevzuat"] = rg_fn(_csv_oku("rg_gunluk.csv"), bugun or pd.Timestamp.today())
            DATA.mkdir(parents=True, exist_ok=True)
            MG.to_csv(DATA / "rg_gunluk.csv", index=False)
        except Exception as hata:
            rapor["mevzuat"] = {"durum": f"hata: {type(hata).__name__}"}
    try:
        rapor = raf_adimi(cfg, rapor, fiyat_fn, raf_fn, bugun, bekle, _durum_oku().get("raf_kategori", {}), sepet_fn)
    except Exception as hata:                              # raf adımı radarı durdurmaz
        print(f"UYARI: raf adımı çalışmadı: {type(hata).__name__}: {hata}")
        rapor["raf_hata"] = f"{type(hata).__name__}: {hata}"
    durum = _durum_oku()
    onceki = durum.get("asama", {})
    yukselen = [t for t in rapor["temalar"]
                if skor.ASAMA_SIRA[t["asama"]] >= 2 and skor.ASAMA_SIRA[t["asama"]] > skor.ASAMA_SIRA.get(onceki.get(t["tema"], "SAKİN"), 0)]
    dusen = [t for t in rapor["temalar"] if t["asama"] == "DÜŞÜŞ" and onceki.get(t["tema"]) != "DÜŞÜŞ"]
    onceki_raf = durum.get("raf", {})
    pencere = [t for t in rapor["temalar"] if t.get("raf_durum") == "AÇIK" and onceki_raf.get(t["tema"]) != "AÇIK"
               and t not in yukselen]
    if bildir:
        for t in yukselen:
            telegram.gonder("🔭 Fırsat Radarı · yeni sinyal\n\n" + tema_metni(t) +
                            "\n\nBu, zincirin başında hareket olduğunu söyler; fiyatın mutlaka artacağı anlamına gelmez.")
        for t in pencere:
            telegram.gonder("📦 Stoklama penceresi açıldı\n\n" + tema_metni(t))
        for t in dusen:
            telegram.gonder("🔭 Fırsat Radarı · bolluk işareti\n\n" + tema_metni(t))
        if mod == "haftalik":
            telegram.gonder(ozet_metni(rapor))
    stopaj = (rapor.get("mevzuat") or {}).get("stopaj") or []
    yeni_stopaj = [b for b in stopaj if b not in durum.get("rg_stopaj_bildirilen", [])]
    if bildir and yeni_stopaj:
        telegram.gonder("🧾 Resmî Gazete · stopaj/tevkifat kararı\n\n" + "\n".join("• " + b for b in yeni_stopaj) +
                        "\n\nMevduat ile para piyasası fonu arasındaki vergi kaması değişmiş olabilir (2015–Nisan 2024 "
                        "arasında yılda 0,5–1,3 puan; Mayıs 2024'ten beri 0). Oranlar scripts/kazanc/nakit_stopaj.py "
                        "tablosuna işlenip kama yeniden hesaplanmalı.")
    durum["rg_stopaj_bildirilen"] = (durum.get("rg_stopaj_bildirilen", []) + yeni_stopaj)[-50:]
    durum["asama"] = {t["tema"]: t["asama"] for t in rapor["temalar"]}
    durum["raf"] = {t["tema"]: t.get("raf_durum") for t in rapor["temalar"] if t.get("raf_durum")}
    durum["raf_kategori"] = rapor.get("raf_kategori_durum", durum.get("raf_kategori", {}))
    durum["son_calisma"] = rapor["zaman"]
    _durum_yaz(durum)
    rapor["yeni_bildirim"] = [t["tema"] for t in yukselen + dusen + pencere]
    RAPOR.mkdir(parents=True, exist_ok=True)
    (RAPOR / "firsat_rapor.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return rapor


def _demo_fiyat(sembol):
    """Sentetik fiyat: 'MU' ve 'NVDA' son aylarda belirgin yükselir, gerisi rastgele yürür."""
    rng = np.random.default_rng(abs(hash(sembol)) % 2**32)
    idx = pd.bdate_range("2015-01-01", pd.Timestamp.today().normalize())
    r = rng.normal(0.0002, 0.015, len(idx))
    if sembol in ("MU", "000660.KS", "005930.KS", "WDC", "STX"):
        r[-80:] += 0.006
    return pd.Series(100 * np.exp(np.cumsum(r)), index=idx)


def _demo_raf(kat):
    rng = np.random.default_rng(len(kat))
    return [{"id": str(i), "ad": f"{kat} ürün {i}", "fiyat": float(1000 + 100 * i + rng.normal(0, 5)),
             "url": f"https://ornek/{kat}/{i}"} for i in range(20)]


def main():
    mod = sys.argv[1] if len(sys.argv) > 1 else "gunluk"
    if mod == "demo":
        import tempfile
        global DATA, RAPOR
        gecici = tempfile.mkdtemp()
        DATA = RAPOR = __import__("pathlib").Path(gecici)
        r = calistir("haftalik", _demo_fiyat, lambda q, d: 10, bildir=True, raf_fn=_demo_raf, bekle=0,
                     sepet_fn=lambda url: (200, ""), rg_fn=None)
        print(ozet_metni(r))
        return
    r = calistir(mod)
    print(ozet_metni(r))


if __name__ == "__main__":
    main()

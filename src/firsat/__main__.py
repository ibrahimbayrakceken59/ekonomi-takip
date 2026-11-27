"""Fırsat Radarı çalıştırıcı.

  python -m firsat gunluk     fiyat ve haberleri günceller; bir tema OLUŞUYOR / GÜÇLÜ aşamasına yükselirse anında bildirir
  python -m firsat haftalik   gunluk + tüm temaların haftalık özetini ve geçmiş vaka sınamasını gönderir
  python -m firsat demo       internetsiz, sentetik veriyle uçtan uca deneme
"""
import csv
import json
import sys
from datetime import datetime

import numpy as np
import pandas as pd
import yaml

from . import CONFIG, DATA, RAPOR, SURUM, skor, telegram, veri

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


def tema_metni(t):
    sk = "veri yok" if t["skor"] is None else f"{t['skor']:+.2f}"
    s = [f"{ISARET[t['asama']]} {t['ad']}: {t['asama']} (skor {sk}" +
         (f", 1 ay önce {t['skor_1ay_once']:+.2f}" if t.get("skor_1ay_once") is not None else "") + ")",
         f"   {t['anlam']}"]
    ust = ", ".join(f"{x['sembol']} z{x['z']:+.1f}" + (f" ({x['getiri_3ay']:+.0f}% 3 ay)" if x["getiri_3ay"] is not None else "")
                    for x in t["semboller"][:4])
    if ust:
        s.append(f"   Zincir başı: {ust}")
    if t["haber_orani"] is not None:
        s.append(f"   Haber: bu hafta {t['haber_bu_hafta']} (normalin {t['haber_orani']:.1f} katı)" + (" ✔ teyit" if t["haber_teyidi"] else ""))
    elif t["haber_bu_hafta"] is not None:
        s.append(f"   Haber: bu hafta {t['haber_bu_hafta']} (karşılaştırma için birkaç hafta veri birikmeli)")
    if t["senin_icin"]:
        s.append(f"   Senin için: {t['senin_icin']}")
    return "\n".join(s)


def ozet_metni(r):
    s = [f"🔭 FIRSAT RADARI · haftalık özet · {r['zaman']}",
         "Zincirin başında (üretici hisseleri, ham madde) olağan dışı hareket olan temalar. İşlem önerisi değildir.", ""]
    hareketli = [t for t in r["temalar"] if t["asama"] != "SAKİN"]
    for t in hareketli:
        s += [tema_metni(t), ""]
    sakin = [t["ad"] for t in r["temalar"] if t["asama"] == "SAKİN"]
    if sakin:
        s.append("Sakin: " + ", ".join(sakin))
    vk = [(t["ad"], v) for t in r["temalar"] for v in t["vaka_testi"]]
    if vk:
        s += ["", "Radar geçmiş vakalarda ne yapardı (aynı kurallarla):"]
        for ad, v in vk:
            if v["sonuc"] == "yakalandı":
                s.append(f" • {v['vaka']}: perakende sıçramadan {v['olusuyor_onculuk_gun']} gün önce uyarı" +
                         (f", {v['guclu_onculuk_gun']} gün önce GÜÇLÜ" if v.get("guclu_onculuk_gun") is not None else ""))
            else:
                s.append(f" • {v['vaka']}: {v['sonuc']}")
    if r["alinamayan_semboller"]:
        s += ["", "Alınamayan semboller: " + ", ".join(r["alinamayan_semboller"])]
    return "\n".join(s)


def calistir(mod="gunluk", fiyat_fn=veri.fiyat_cek, haber_fn=veri.haber_say, bildir=True, bugun=None):
    cfg = _temalar()
    rapor, HG = analiz(cfg, fiyat_fn, haber_fn, bugun)
    _haber_kaydet(HG)
    durum = _durum_oku()
    onceki = durum.get("asama", {})
    yukselen = [t for t in rapor["temalar"]
                if skor.ASAMA_SIRA[t["asama"]] >= 2 and skor.ASAMA_SIRA[t["asama"]] > skor.ASAMA_SIRA.get(onceki.get(t["tema"], "SAKİN"), 0)]
    dusen = [t for t in rapor["temalar"] if t["asama"] == "DÜŞÜŞ" and onceki.get(t["tema"]) != "DÜŞÜŞ"]
    if bildir:
        for t in yukselen:
            telegram.gonder("🔭 FIRSAT RADARI · yeni tema sinyali\n" + tema_metni(t) +
                            "\n\nNot: Bu, zincirin başında hareket olduğunu söyler; fiyatın mutlaka artacağı anlamına gelmez.")
        for t in dusen:
            telegram.gonder("🔭 FIRSAT RADARI · bolluk işareti\n" + tema_metni(t))
        if mod == "haftalik":
            telegram.gonder(ozet_metni(rapor))
    durum["asama"] = {t["tema"]: t["asama"] for t in rapor["temalar"]}
    durum["son_calisma"] = rapor["zaman"]
    _durum_yaz(durum)
    rapor["yeni_bildirim"] = [t["tema"] for t in yukselen + dusen]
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


def main():
    mod = sys.argv[1] if len(sys.argv) > 1 else "gunluk"
    if mod == "demo":
        r = calistir("haftalik", _demo_fiyat, lambda q, d: 10, bildir=True)
        print(ozet_metni(r))
        return
    r = calistir(mod)
    print(ozet_metni(r))


if __name__ == "__main__":
    main()

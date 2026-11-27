"""Komut satırı:
  python -m ekotakip calistir --mod gunluk|haftalik   tam akış (topla, analiz, sinyal, bildirim, panel)
  python -m ekotakip kesfet                            EVDS seri kodlarını keşfet (ilk kurulum)
  python -m ekotakip saglik                            sadece veri sağlığı kontrolü
  python -m ekotakip demo                              simüle veriyle uçtan uca deneme (internet gerekmez)
"""
import argparse, json, sys
import pandas as pd
from .depo import Depo
from . import RAPOR, DATA


def _son_degerler(depo, adet=4):
    """Kontrol için: Katman 1 ve EVDS serilerinin son birkaç ham değeri (kaynakla karşılaştırmak için)."""
    from .ayarlar import degiskenler
    out = {}
    for v in degiskenler():
        if v["durum"] not in ("aktif", "aktif-kod-kesfi") or not (str(v["katman"]) == "1" or v["konektor"] == "evds"):
            continue
        s = depo.oku(f"v{v['no']}").dropna().tail(adet)
        if len(s):
            out[f"{v['no']} {v['degisken']}"] = {str(t)[:10]: round(float(x), 4) for t, x in s.items()}
    return out

def akis(depo, mod="gunluk", topla_=True, bildir=True):
    from .topla import topla
    from .analiz import analiz_et
    from . import test_motoru, sinyal, uyari, panel, bildirim, metin, teknik
    from .ayarlar import degiskenler
    ozet = topla(depo) if topla_ else {"ok": 0, "hata": 0, "atlandi": 0, "hatalar": []}
    sonuc = analiz_et(depo)
    istat = depo.durum_al("backtest_istat")
    bt = depo.durum_al("backtest_rapor", [])
    from . import SURUM
    if mod == "haftalik" or istat is None or depo.durum_al("model_surum") != SURUM:
        islemler = []
        istat, bt = test_motoru.calistir(sonuc, islemler=islemler)
        if islemler:                                   # işlem düzeyi kayıtlar: ön kayıtlı test ve bağımsız denetim için
            RAPOR.mkdir(exist_ok=True)
            pd.DataFrame(islemler).to_csv(RAPOR / "backtest_islemler.csv", index=False)
        depo.durum_yaz("backtest_istat", istat); depo.durum_yaz("backtest_rapor", bt)
        depo.durum_yaz("teknik_test", teknik.karsilastir(sonuc)); depo.durum_yaz("model_surum", SURUM)
    S = sinyal.sinyaller(sonuc, istat)
    R = sonuc["R"]; F = sonuc["F"]
    tk = teknik.analiz(sonuc)
    ileri = teknik.ileri_kayit(depo.durum_al("teknik_ileri", []), tk,
                               {v: sonuc["fiyat"][fk] for v, fk in teknik.FIYAT.items() if fk in sonuc["fiyat"]})
    depo.durum_yaz("teknik_ileri", ileri)
    rapor = {
        "zaman": pd.Timestamp.now(tz="Europe/Istanbul").strftime("%Y-%m-%d %H:%M"), "mod": mod,
        "rejim": R.iloc[-1].idxmax() if len(R) else "R1",
        "rejim_olasilik": {k: float(v) for k, v in R.iloc[-1].items()} if len(R) else {},
        "faktorler": {k: (None if pd.isna(v) else float(v)) for k, v in F.iloc[-1].items()} if len(F) else {},
        "faktor_uye": {k: int(v) for k, v in sonuc["Fsayi"].iloc[-1].items()} if len(sonuc["Fsayi"]) else {},
        "sinyaller": S, "uyarilar": uyari.veri_soklari(sonuc) + uyari.erken_uyarilar(sonuc) + uyari.rejim_gecisi(R),
        "anomaliler": uyari.anomaliler(sonuc), "iliskiler": uyari.iliski_analizi(sonuc),
        "saglik": uyari.veri_sagligi(depo), "backtest": bt, "toplama": ozet,
        "son_degerler": _son_degerler(depo),
        "surum": SURUM, "veri_tespitleri": {str(k): v for k, v in sonuc.get("tespit", {}).items()},
        "katalog": {"toplam": len(degiskenler()), "aktif": sum(1 for v in degiskenler() if v["durum"] in ("aktif", "aktif-kod-kesfi"))},
        "teknik": tk, "teknik_test": depo.durum_al("teknik_test", []), "teknik_ileri": teknik.ileri_ozet(ileri),
        "revizyon_sayisi": int(depo.con.execute("SELECT COUNT(*) FROM revizyon").fetchone()[0]),
    }
    RAPOR.mkdir(exist_ok=True)
    (RAPOR / "son_rapor.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    yol = panel.uret(rapor)
    # yeni ve önemli sinyaller için anlık bildirim (aynı sinyal tekrar gönderilmez)
    onceki = set(map(tuple, depo.durum_al("son_onemli", [])))
    simdi = set(); bastirilan = []
    from .ayarlar import ayarlar
    esik = ayarlar()["sinyal"].get("bildirim_min_isabet", 0.5)
    for s in S:
        if s["sinif"] in ("ÇOK GÜÇLÜ FIRSAT", "GÜÇLÜ FIRSAT", "RİSK UYARISI"):
            anahtar = (s["varlik"], s["ufuk"], s["sinif"], s["yon"])
            simdi.add(anahtar)
            depo.sinyal_kaydet(s)
            guvenilir = s.get("gecmis_isabet") is not None and s["gecmis_isabet"] >= esik
            if not guvenilir:
                bastirilan.append(f"{s['varlik_adi']} ({s['ufuk']}) {s['sinif']}: {s['tarihsel_olasilik']}")
            # tekil sinyaller artık Telegram'a gitmez; haftalık bültende özetlenir

    depo.durum_yaz("son_onemli", [list(x) for x in simdi])
    rapor["bastirilan"] = bastirilan
    (RAPOR / "son_rapor.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    # veri şoku bildirimi (her veri tarihi için bir kez)
    onceki_sok = set(depo.durum_al("son_sok", []))
    for u in rapor["uyarilar"]:
        if u["baslik"].startswith("Veri şoku"):
            k = f"{u['no']}|{u['tarih']}"
            if bildir and k not in onceki_sok:
                bildirim.gonder(metin.sok_metni(u))
            onceki_sok.add(k)
    depo.durum_yaz("son_sok", sorted(onceki_sok)[-50:])
    # veri kesintisi bildirimi
    kes = sorted(d["no"] for d in rapor["saglik"] if d["kesinti"])
    onceki_kes = set(depo.durum_al("son_kesinti", []))
    yeni_kes = [n for n in kes if n not in onceki_kes]
    if bildir and yeni_kes:
        adlar = {d["no"]: d["degisken"] for d in rapor["saglik"]}
        bildirim.gonder(metin.kesinti_metni([adlar.get(n, str(n)) for n in yeni_kes]))
    depo.durum_yaz("son_kesinti", kes)
    # günlük özet kapatıldı: Telegram'a sadece haftalık bülten + acil alarmlar (veri şoku, kesinti) gider
    if bildir and mod == "haftalik":
        bildirim.gonder(metin.gunluk_ozet(rapor))
        bildirim.dosya_gonder(yol, "Kontrol paneli (tarayıcıda açın)")
    return rapor


def main(argv=None):
    p = argparse.ArgumentParser(prog="ekotakip")
    alt = p.add_subparsers(dest="komut", required=True)
    c = alt.add_parser("calistir"); c.add_argument("--mod", default="gunluk", choices=["gunluk", "haftalik"])
    alt.add_parser("kesfet"); alt.add_parser("saglik"); alt.add_parser("demo")
    a = p.parse_args(argv)
    if a.komut == "calistir":
        r = akis(Depo(), a.mod)
        print(json.dumps(r["toplama"], ensure_ascii=False, indent=1))
    elif a.komut == "kesfet":
        from .kesif import kesfet
        for s in kesfet():
            print(s)
    elif a.komut == "saglik":
        from .uyari import veri_sagligi
        from . import bildirim
        d = Depo(); kes = [x for x in veri_sagligi(d) if x["kesinti"]]
        print(f"{len(kes)} kesinti")
        if kes:
            from . import metin
            bildirim.gonder(metin.kesinti_metni([x["degisken"] for x in kes]))
    elif a.komut == "demo":
        from .demo import demo_veri
        d = Depo(DATA / "demo.db"); demo_veri(d)
        r = akis(d, "haftalik", topla_=False, bildir=False)
        print("Demo tamam. Rejim:", r["rejim"], "| Panel:", RAPOR / "panel.html")
        for s in r["sinyaller"]:
            print(f"  {s['varlik_adi']:<20} {s['ufuk']:<9} {s['sinif']:<18} {s['skor']:+.2f}")


if __name__ == "__main__":
    sys.exit(main())

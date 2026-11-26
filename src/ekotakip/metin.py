"""Telegram için okunabilir Türkçe mesajlar."""
from .analiz import REJIMLER

ISARET = {"ÇOK GÜÇLÜ FIRSAT": "🟢🟢", "GÜÇLÜ FIRSAT": "🟢", "İZLEME": "🟡", "RİSK UYARISI": "🔴", "SİNYAL YOK": "⚪"}

def sinyal_metni(s):
    satir = [f"{ISARET.get(s['sinif'],'')} {s['sinif']} | {s['varlik_adi']} | {s['ufuk_aciklama']}",
             f"Tespit: {s['zaman']} (TSİ)",
             f"Beklenen yön: {s['yon']} (skor {s['skor']:+.2f})",
             f"Rejim (kalibre edilmemiş skor): {s['rejim_adi']} " + " ".join(f"{k}:%{v*100:.0f}" for k, v in s['rejim_olasilik'].items()),
             "Sinyali oluşturan değişkenler:"]
    for d in s["degiskenler"]:
        satir.append(f" • {d['faktor_adi']} (katkı {d['katki']:+.2f})")
        for o in d["ornekler"]:
            satir.append(f"    - {o['degisken']}: {o['deger']} [{o['veri_tarihi']}, {o['kaynak']}] z={o['z']:+.2f}")
    satir += [f"Neden birlikte önemli: {s['neden']}",
              f"Hedef: {s['hedef']}", f"Geçersizlik: {s['gecersizlik']}", f"Risk/getiri: {s['risk_getiri']}",
              f"Tarihsel olasılık: {s['tarihsel_olasilik']}",
              "Geçersiz kılabilecekler: " + "; ".join(s["gecersiz_kilar"]),
              f"Fiyatlama: {s.get('fiyatlama','')}",
              f"Veri tazeliği: {s['veri_tazeligi']}",
              "Not: Otomatik analizdir, yatırım tavsiyesi değildir. Sistem işlem yapmaz."]
    return "\n".join(satir)

def gunluk_ozet(rapor):
    r = rapor; rp = r["rejim_olasilik"]
    s = [f"📊 {'HAFTALIK' if r['mod']=='haftalik' else 'GÜNLÜK'} EKONOMİ RAPORU · {r['zaman']}",
         f"Rejim: {REJIMLER[r['rejim']]} | " + " ".join(f"{k}:%{v*100:.0f}" for k, v in rp.items()),
         "(Rejim yüzdeleri kalibre edilmemiş model skorudur, gerçek olasılık değildir.)", ""]
    s.append("Sinyaller:")
    for x in r["sinyaller"]:
        if x["sinif"] != "SİNYAL YOK":
            s.append(f" {ISARET[x['sinif']]} {x['varlik_adi']} ({x['ufuk']}): {x['sinif']} · {x['yon']}")
    if not any(x["sinif"] != "SİNYAL YOK" for x in r["sinyaller"]):
        s.append(" Sinyal yok. İşlem önerisi yok.")
    if r.get("bastirilan"):
        s += ["", f"Anlık bildirim gönderilmeyenler (geçmiş isabeti %50'nin altında ya da yetersiz veri, {len(r['bastirilan'])}):"] + \
             [f" • {b}" for b in r["bastirilan"]]
    tk = r.get("teknik") or []
    if tk:
        s += ["", "Trend katmanı (izleme, işlem önerisi değil):"]
        for t in tk:
            ek = f" · stop {t['stop']:.2f} (%{t['stop_mesafe_yuzde']:.1f})" if t.get("stop") else ""
            s.append(f" • {t['varlik_adi']}: trend {t['trend_skor']:+.2f} · makro {t['makro_skor'] if t['makro_skor'] is not None else '—'}"
                     f" · {t['uyum']} → birleşik: {t['birlesik']}{ek}")
    if r["uyarilar"]:
        s += ["", "Erken uyarılar:"] + [f" [{u['durum']}] {u['baslik']}: {u['aciklama']}" for u in r["uyarilar"]]
    if r["anomaliler"]:
        s += ["", "Olağan dışı hareketler:"] + [f" • {a['degisken']} z={a['z']:+.2f} {a['tetik']}" for a in r["anomaliler"][:6]]
    kir = [i for i in r["iliskiler"] if i.get("durum") == "KIRILMA"]
    if kir:
        s += ["", "Bozulan ilişkiler:"] + [f" • {i['iliski']}: {i['korelasyon_onceki_yil']} → {i['korelasyon_120g']}" for i in kir]
    th = r.get("toplama", {})
    if th.get("haber_alinamadi"):
        s += ["", f"Haber verisi (GDELT) bu tur alınamadı: {len(th['haber_alinamadi'])} seri, sonraki turda tekrar denenecek."]
    if th.get("hatalar"):
        s += ["", f"Veri çekme hataları ({len(th['hatalar'])}):"] + [f" • {h}" for h in th["hatalar"][:8]]
    ks = [d for d in r["saglik"] if d["kesinti"]]
    kat = r.get("katalog", {})
    s += ["", f"Veri sağlığı: {len(r['saglik'])-len(ks)}/{len(r['saglik'])} seri güncel" +
          (f" · kesinti: {', '.join(str(d['no']) for d in ks[:12])}{'…' if len(ks)>12 else ''}" if ks else "") +
          (f" · katalog kapsamı: {kat['aktif']}/{kat['toplam']} değişken otomatik izleniyor" if kat else "")]
    return "\n".join(s)

"""Tam Maliyet Tarayıcısı çalıştırıcı.

  python -m ithalat tara    verileri çeker (önbellek varsa kullanır), kısa listeyi üretir, Telegram'a özet gönderir
  python -m ithalat demo    internetsiz, sentetik veriyle uçtan uca deneme
"""
import json
import os
import sys
from datetime import datetime

import numpy as np
import pandas as pd
import requests
import yaml

from . import CONFIG, DATA, RAPOR, SURUM, analiz, comtrade

ULKE = {"156": "Çin", "704": "Vietnam", "699": "Hindistan", "276": "Almanya", "380": "İtalya"}


def _cfg():
    with open(CONFIG / "ithalat.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _gonder(metin):
    RAPOR.mkdir(parents=True, exist_ok=True)
    with open(RAPOR / "son_mesajlar.txt", "a", encoding="utf-8") as f:
        f.write(metin + "\n\n" + "=" * 40 + "\n")
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not tok or not chat:
        return
    for parca in [metin[i:i + 3900] for i in range(0, len(metin), 3900)]:
        try:
            requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                          data={"chat_id": chat, "text": parca, "disable_web_page_preview": "true"}, timeout=20)
        except requests.RequestException:
            print("UYARI: Telegram gönderilemedi")


def _onbellekli(ad, fn):
    """Ay başına bir kez çeker; aynı ay içindeki tekrar çalıştırmalar önbellekten okur (günlük sorgu sınırını korur)."""
    DATA.mkdir(parents=True, exist_ok=True)
    p = DATA / f"{ad}__{datetime.now():%Y%m}.csv"
    if p.exists():
        df = pd.read_csv(p, dtype={"cmdCode": str})
        if len(df):
            return df
    df = fn()
    if len(df):
        for eski in DATA.glob(f"{ad}__*.csv"):
            eski.unlink()
        df.to_csv(p, index=False)
    return df


def veri_topla(cfg, cek_fn=comtrade.cek):
    tr = cfg["turkiye"]
    yil, tr_dunya = None, pd.DataFrame()
    for y in (pd.Timestamp.today().year - 1, pd.Timestamp.today().year - 2):
        tr_dunya = _onbellekli(f"{y}_tr_dunya", lambda: cek_fn(tr, [0], "M", y))
        if len(tr_dunya) > 1000:
            yil = y
            break
    if yil is None:
        return None, None, None, {}, None, None
    tr_ihr = _onbellekli(f"{yil}_tr_ihracat", lambda: cek_fn(tr, [0], "X", yil))
    tr_ortak = _onbellekli(f"{yil}_tr_ortak", lambda: cek_fn(tr, list(cfg["ithalat_ortaklari"]), "M", yil))
    cin_ortak = _onbellekli(f"{yil}_cin_ortak", lambda: cek_fn(156, [276, 380, 792], "X", yil))
    if len(cin_ortak) < 1000:
        cin_ortak = _onbellekli(f"{yil - 1}_cin_ortak", lambda: cek_fn(156, [276, 380, 792], "X", yil - 1))
    kaynak = {}
    for kod in cfg["kaynaklar"]:
        df = _onbellekli(f"{yil}_k{kod}", lambda: cek_fn(kod, [0], "X", yil))
        if len(df) < 1000:   # kaynak ülke o yılı henüz bildirmediyse bir önceki yıl
            df = _onbellekli(f"{yil - 1}_k{kod}", lambda: cek_fn(kod, [0], "X", yil - 1))
        kaynak[int(kod)] = df
    return yil, tr_dunya, tr_ortak, kaynak, cin_ortak, tr_ihr


def _usd(x):
    if x is None or pd.isna(x):
        return "—"
    return f"{x / 1e6:,.1f} milyon $" if abs(x) >= 1e6 else f"{x / 1e3:,.0f} bin $"


def _tr(x, n=0):
    return f"{x:,.{n}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _fiyat(x):
    return _tr(x, 2 if x < 1 else 1 if x < 10 else 0)


def mesaj(yil, K, A, toplam_kod):
    ay = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"][datetime.now().month - 1]
    s = [f"🧾 İthalat Fırsatları · {ay}", "", f"{yil} verisi, {_tr(toplam_kod)} ürün kodu tarandı."]
    if len(A):
        s += ["", "Aynı Çin malına Avrupa'dan fazla ödediğimiz ürünler",
              "(kaynak aynı, kalite seviyesi daha benzer; en güvenilir liste):"]
        for i, (kod, r) in enumerate(A.head(6).iterrows(), 1):
            if r.get("avrupa_birim") == "adet":
                fiyat = f"Türkiye {_fiyat(r['tr_cinden_adet_fiyat'])} $/adet · Avrupa {_fiyat(r['avrupa_cinden_adet_fiyat'])} $/adet"
            else:
                fiyat = f"Türkiye {_fiyat(r['tr_cinden_kg_fiyat'])} $/kg · Avrupa {_fiyat(r['avrupa_cinden_kg_fiyat'])} $/kg"
            s += ["", f"{i}) {'🏗 ' if r.get('insaat') else ''}{r['ad']}", f"   {fiyat}",
                  f"   Türkiye {_tr(r['avrupa_farki'], 1)} katı ödüyor" + (" · damping vergisi olabilir" if r.get("damping_riski") else "")
                  + (" · yerli üretim güçlü" if r.get("yerli_guclu") else "")]
    if len(K):
        s += ["", "Kategori farkları (ürün karışımı ve kalite farkı içerir, sadece bakılacak yer):"]
        for kod, r in K.head(5).iterrows():
            kay = ULKE.get(str(r["en_ucuz_kaynak"]), str(r["en_ucuz_kaynak"]))
            s.append(f"• {'🏗 ' if r.get('insaat') else ''}{r['ad']}: Türkiye {_fiyat(r['tr_bf'])} $/kg · {kay} {_fiyat(r['kaynak_bf'])} $/kg")
    s += ["", "Bunlar aday; aynı model üzerinden tedarikçi teklifi ve gerçek vergiyle doğrulanmalı."]
    return "\n".join(s)


def calistir(cek_fn=comtrade.cek, bildir=True):
    cfg = _cfg()
    try:
        yil, tr_dunya, tr_ortak, kaynak, cin_ortak, tr_ihr = veri_topla(cfg, cek_fn)
    except comtrade.AnahtarYok as e:
        _gonder(f"🧾 TAM MALİYET TARAYICISI çalışmadı: {e}. GitHub'da COMTRADE_KEY gizli değerini kontrol et.")
        raise SystemExit(1)
    if yil is None:
        _gonder("🧾 TAM MALİYET TARAYICISI: Türkiye'nin son iki yıl için ithalat verisi alınamadı.")
        raise SystemExit(1)
    T = analiz.tablo(tr_dunya, tr_ortak, kaynak, cfg, cin_ortak, tr_ihr)
    K = analiz.kisa_liste(T, cfg)
    A = analiz.avrupa_listesi(T)
    RAPOR.mkdir(parents=True, exist_ok=True)
    T.sort_values("potansiyel_fark_usd", ascending=False).to_csv(RAPOR / "tum_kodlar.csv", encoding="utf-8-sig")
    K.to_csv(RAPOR / "kisa_liste.csv", encoding="utf-8-sig")
    kolon = ["ad", "insaat", "yerli_guclu", "ihracat_orani", "damping_riski", "kaynak_payi", "aciklama", "tr_deger", "tr_bf", "en_ucuz_kaynak", "kaynak_bf", "inis", "vergi_payi", "potansiyel_fark_usd",
             "cin_payi", "araci_orani", "irak_payi"]
    rapor = {"zaman": datetime.now().strftime("%Y-%m-%d %H:%M"), "surum": SURUM, "veri_yili": yil, "taranan_kod": int(len(T)),
             "kisa_liste": json.loads(K.reindex(columns=kolon).round(3).to_json(orient="index", force_ascii=False)),
             "avrupa_listesi": json.loads(A.reindex(columns=kolon + ["avrupa_farki", "avrupa_birim", "tr_cinden_adet_fiyat", "avrupa_cinden_adet_fiyat",
                                                                    "tr_cinden_kg_fiyat", "avrupa_cinden_kg_fiyat", "fazla_odeme_usd"]).round(3).to_json(orient="index", force_ascii=False))}
    (RAPOR / "ithalat_rapor.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=1), encoding="utf-8")
    m = mesaj(yil, K, A, len(T))
    if bildir:
        _gonder(m)
    return rapor, m


def _demo_cek(reporter, partners, flow, yil):
    """Sentetik Comtrade cevabı: 3000 kod; bazı kodlarda Türkiye pahalı alıyor."""
    if yil != pd.Timestamp.today().year - 1:
        return pd.DataFrame(columns=comtrade.SUTUNLAR)
    rng = np.random.default_rng(int(reporter) + (7 if flow == "X" else 0))
    kodlar = [f"{i:06d}" for i in range(100000, 103000)]
    temel = np.random.default_rng(1).lognormal(1.5, 1.0, len(kodlar))
    satir = []
    for p in partners:
        carpan = {"X": 0.9, "M": 1.3}[flow] * (0.7 if int(reporter) == 156 else 1.0)
        bf = temel * carpan * rng.lognormal(0, 0.15, len(kodlar))
        if flow == "M":
            bf[:40] *= 3.0                          # Türkiye'nin pahalı aldığı 40 kod
        kg = rng.lognormal(13, 1.5, len(kodlar)) * (1 if int(p) == 0 else 0.2)
        for k, b, w in zip(kodlar, bf, kg):
            satir.append({"reporterCode": reporter, "partnerCode": p, "flowCode": flow, "cmdCode": k,
                          "cmdDesc": f"Ürün grubu {k}", "primaryValue": b * w, "netWgt": w, "qty": w,
                          "qtyUnitAbbr": "kg", "period": yil})
    return pd.DataFrame(satir)


def main():
    mod = sys.argv[1] if len(sys.argv) > 1 else "tara"
    if mod == "demo":
        _, m = calistir(_demo_cek, bildir=False)
    else:
        _, m = calistir()
    print(m)


if __name__ == "__main__":
    main()

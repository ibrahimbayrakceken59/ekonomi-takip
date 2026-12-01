"""Gölge karar defteri + sinyal bozulma alarmı (1 Aralık 2026).

Ne yapar: canlı sistemin kaydettiği her sinyali (ekotakip.db 'sinyal' tablosu) para riske atmadan,
geriye dönük test motoruyla AYNI kurallarla takip eder:
  - sinyal günü kapanışından sonraki iş günü giriş (islem_gecikmesi_gun), ufuk kadar iş günü sonra çıkış
  - getiri TL mevduata göre fazla getiri; tlmevduat için net faiz − kur getirisi
  - işlem maliyeti (alış+satış) düşülür; yön = skorun işareti
Bozulma alarmı: bir varlık-ufuk-sınıf grubunda kapanmış ≥ 20 örtüşmeyen kayıt olunca canlı isabet,
sinyalin kendi geriye dönük isabetiyle (icerik.tarihsel_olasilik) tek yönlü binom testiyle karşılaştırılır;
p < 0,05 ise 'bozulma şüphesi'. Kilitli makro model için yalnız bilgidir: Ocak 2027 ön kayıtlı testine
kadar model ve parametreler DEĞİŞMEZ (config/kilit.json)."""
import json, re, pathlib, datetime as dt
import numpy as np, pandas as pd
from scipy import stats
from ekotakip.depo import Depo
from ekotakip.analiz import analiz_et
from ekotakip.ayarlar import ayarlar
from ekotakip.sinyal import FIYAT
from ekotakip.teknik import _mevduat_getirisi

OUT = pathlib.Path("data/golge"); OUT.mkdir(parents=True, exist_ok=True)
A = ayarlar(); gec = A.get("islem_gecikmesi_gun", 1)
depo = Depo(); sonuc = analiz_et(depo); fiyat = sonuc["fiyat"]; P = sonuc["P"]

sg = pd.read_sql("SELECT zaman, varlik, ufuk, sinif, skor, icerik FROM sinyal", depo.con)
sg["tarih"] = pd.to_datetime(sg["zaman"].str[:10])
sg = sg.sort_values("zaman").groupby(["tarih", "varlik", "ufuk"], as_index=False).first()  # günde bir kayıt

def gecmis_isabet(ic):
    try: m = re.search(r"%(\d+) isabet \((\d+) geçmiş", json.loads(ic).get("tarihsel_olasilik", ""))
    except Exception: m = None
    return (int(m.group(1)) / 100, int(m.group(2))) if m else (np.nan, 0)

satir = []
for _, s in sg.iterrows():
    v, uf = s["varlik"], s["ufuk"]; h = A["ufuklar"][uf]["ileri_gun"]
    seri = fiyat.get("a_usdtry") if v == "tlmevduat" else fiyat.get(FIYAT.get(v, ""))
    if seri is None: continue
    seri = seri.dropna(); idx = seri.index
    i0 = idx.searchsorted(s["tarih"], side="right") - 1          # sinyal günü (veya önceki son kapanış)
    gi, ci = i0 + gec, i0 + gec + h
    yon = int(np.sign(s["skor"]) or 1)
    ge, ce = (idx[gi] if gi < len(idx) else None), (idx[ci] if ci < len(idx) else None)
    kayit = {"tarih": s["tarih"].date(), "varlik": v, "ufuk": uf, "sinif": s["sinif"], "skor": s["skor"], "yon": yon,
             "giris_tarih": ge.date() if ge is not None else None, "giris_fiyat": float(seri.iloc[gi]) if gi < len(idx) else None,
             "cikis_tarih": ce.date() if ce is not None else None, "durum": "kapandi" if ce is not None else "acik"}
    gi_, gn_ = gecmis_isabet(s["icerik"]); kayit["gecmis_isabet"] = gi_; kayit["gecmis_n"] = gn_
    if ce is not None:
        kur = (seri.iloc[ci] / seri.iloc[gi] - 1) * 100
        if v == "tlmevduat":
            faiz = P.get(245)
            if faiz is None or faiz.notna().sum() < 100: faiz = P.get(161)
            nf = float(faiz.reindex([s["tarih"]], method="ffill").iloc[0]) * (1 - A.get("mevduat_stopaj", 0.0))
            ham, mev, mal = nf / 252 * h - kur, 0.0, 0.0
        else:
            ham = kur
            mev = float(_mevduat_getirisi(sonuc, pd.DatetimeIndex([idx[i0]]), h).iloc[0])
            mal = 2 * A["maliyet_yuzde"].get(v, 0.2)
        kayit.update({"cikis_fiyat": float(seri.iloc[ci]), "ham_getiri": round(ham, 3), "mevduat": round(mev, 3),
                      "maliyet": mal, "net": round(yon * (ham - mev) - mal, 3)})
    satir.append(kayit)

df = pd.DataFrame(satir)
df.to_csv(OUT / "defter.csv", index=False)

# Örtüşmeyen alt küme: her grupta bir önceki seçilenin çıkışından sonra açılan ilk sinyal
def ortusmeyen(g):
    sec, son_cikis = [], None
    for _, r in g.sort_values("tarih").iterrows():
        if r["durum"] != "kapandi": continue
        if son_cikis is None or pd.Timestamp(r["giris_tarih"]) > pd.Timestamp(son_cikis):
            sec.append(r); son_cikis = r["cikis_tarih"]
    return pd.DataFrame(sec)

ozet, alarmlar = [], []
for (v, uf, sn), g in df.groupby(["varlik", "ufuk", "sinif"]):
    o = ortusmeyen(g)
    kap = g[g["durum"] == "kapandi"]
    r = {"varlik": v, "ufuk": uf, "sinif": sn, "toplam": int(len(g)), "kapanan": int(len(kap)), "ortusmeyen_kapanan": int(len(o)),
         "canli_isabet": round(float((o["net"] > 0).mean()), 3) if len(o) else None,
         "canli_ort_net_%": round(float(o["net"].mean()), 3) if len(o) else None,
         "gecmis_isabet": float(g["gecmis_isabet"].dropna().iloc[-1]) if g["gecmis_isabet"].notna().any() else None}
    if len(o) >= 20 and r["gecmis_isabet"] is not None:
        k = int((o["net"] > 0).sum())
        p = stats.binomtest(k, len(o), r["gecmis_isabet"], alternative="less").pvalue
        r["bozulma_p"] = round(float(p), 4); r["bozulma_suphesi"] = bool(p < 0.05)
        if p < 0.05: alarmlar.append(r)
    else:
        r["bozulma_p"] = None; r["bozulma_suphesi"] = None; r["not"] = "yetersiz örnek (< 20 örtüşmeyen kapanmış)"
    ozet.append(r)

rapor = {"guncelleme": dt.datetime.now().isoformat(timespec="minutes"), "kayit": int(len(df)),
         "kapanan": int((df["durum"] == "kapandi").sum()) if len(df) else 0,
         "kural": "giriş ertesi iş günü, çıkış ufuk sonunda, TL mevduata göre fazla getiri, maliyet düşülmüş (test_motoru ile aynı)",
         "ozet": ozet, "bozulma_alarmlari": alarmlar}
(OUT / "ozet.json").write_text(json.dumps(rapor, ensure_ascii=False, indent=1, default=str), encoding="utf-8")

# Telegram: yalnız YENİ bozulma alarmı çıkınca (her gün tekrar etmez)
onceki = OUT / "alarm_gecmisi.json"
gor = set(json.loads(onceki.read_text())) if onceki.exists() else set()
yeni = [a for a in alarmlar if f"{a['varlik']}|{a['ufuk']}|{a['sinif']}" not in gor]
if yeni:
    from ekotakip.bildirim import gonder
    metin = "⚠️ Sinyal bozulma şüphesi (gölge defter)\n" + "\n".join(
        f"• {a['varlik']} {a['ufuk']} {a['sinif']}: canlı isabet %{a['canli_isabet']*100:.0f} "
        f"(geçmiş %{a['gecmis_isabet']*100:.0f}, n={a['ortusmeyen_kapanan']}, p={a['bozulma_p']})" for a in yeni
    ) + "\nKilitli model Ocak 2027 testine kadar değişmez; bu bir bilgi notudur. İşlem önerisi değildir."
    gonder(metin)
    gor |= {f"{a['varlik']}|{a['ufuk']}|{a['sinif']}" for a in yeni}
onceki.write_text(json.dumps(sorted(gor)))
print(json.dumps({k: rapor[k] for k in ("guncelleme", "kayit", "kapanan")}, ensure_ascii=False),
      "\n", pd.DataFrame(ozet).to_string())

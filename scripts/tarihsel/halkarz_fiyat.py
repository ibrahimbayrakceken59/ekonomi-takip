"""Halka arz tablosu (önceki taramadan) + Yahoo günlük fiyatlar (ilk 40 işlem günü). -> sonuc/halkarz/tablo.csv, fiyat.csv"""
import json, os, re, time, requests, pandas as pd
os.makedirs("sonuc/halkarz", exist_ok=True)
d = json.load(open("sonuc/halkarz/sayfalar.json"))
AY = {"Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6, "Temmuz": 7, "Ağustos": 8, "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12}
def sayi(s): return float(s.replace(".", "").replace(",", ".")) if s else None
satir = []
for x in d:
    h = x.get("ham", "")
    m_ilk = re.search(r"Bist İlk İşlem Tarihi\s*:\s*(\d{1,2}) (\w+) (\d{4})", h)
    m_kb = re.search(r"([\d.]+) katılım ~ ([\d.,]+) Lot \(([\d.,]+) TL\)", h)
    m_bir = re.search(r"Yurt İçi Bireysel ([\d.]+) ([\d.]+) %(\d+)", h)
    m_kod = re.search(r"Bist Kodu\s*:\s*([A-Z0-9]{3,6})", h)
    m_dag = re.search(r"Dağıtım Yöntemi\s*:\s*([^:]{3,40}?)\s+(?:\*+\s+)?Pay\s*:", h)
    satir.append({"url": x["url"], "yil": x.get("yil"), "kod": m_kod.group(1) if m_kod else None,
                  "fiyat": sayi(x.get("fiyat")), "dagitim": (m_dag.group(1).strip() if m_dag else x.get("dagitim")),
                  "ilk_islem": f"{m_ilk.group(3)}-{AY.get(m_ilk.group(2), 0):02d}-{int(m_ilk.group(1)):02d}" if m_ilk and m_ilk.group(2) in AY else None,
                  "katilimci": sayi(m_kb.group(1)) if m_kb else (sayi(m_bir.group(1)) if m_bir else None),
                  "kisi_lot": sayi(m_kb.group(2)) if m_kb else None, "kisi_tl": sayi(m_kb.group(3)) if m_kb else None})
T = pd.DataFrame(satir); T.to_csv("sonuc/halkarz/tablo.csv", index=False)
print(T.notna().sum().to_dict())
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
F = []; log = []
def isy(kod, bas, son):
    u = "https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil"
    q = requests.get(u, params={"hisse": kod, "startdate": bas.strftime("%d-%m-%Y"), "enddate": son.strftime("%d-%m-%Y")}, headers=UA, timeout=60)
    v = q.json().get("value", [])
    return [{"kod": kod, "tarih": pd.to_datetime(x["HGDG_TARIH"], dayfirst=True).strftime("%Y-%m-%d"), "kapanis": x.get("HG_KAPANIS"),
             "yuksek": x.get("HG_MAX"), "dusuk": x.get("HG_MIN"), "kapanis_duzeltilmis": x.get("HGDG_KAPANIS"), "hacim": x.get("HG_HACIM"), "kaynak": "isyatirim (düzeltilmemiş HG_)"} for x in v]
for _, r in T.dropna(subset=["kod", "ilk_islem"]).iterrows():
    b = pd.Timestamp(r.ilk_islem) - pd.Timedelta(days=3); e = b + pd.Timedelta(days=75)
    try:
        v = isy(r.kod, b, e); F += v; log.append(f"{r.kod}: {len(v)}")
    except Exception as ex:
        log.append(f"{r.kod}: hata {str(ex)[:80]}")
    if len(log) % 20 == 0:
        pd.DataFrame(F).to_csv("sonuc/halkarz/fiyat.csv", index=False); open("sonuc/halkarz/fiyat_log.txt", "w").write("\n".join(log))
    time.sleep(1.0)
pd.DataFrame(F).to_csv("sonuc/halkarz/fiyat.csv", index=False)
open("sonuc/halkarz/fiyat_log.txt", "w").write("\n".join(log)); print(len(F), log[:10])

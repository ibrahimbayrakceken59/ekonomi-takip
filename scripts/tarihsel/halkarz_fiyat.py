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
for _, r in T.dropna(subset=["kod", "ilk_islem"]).iterrows():
    t0 = int(pd.Timestamp(r.ilk_islem).timestamp()) - 86400 * 3; t1 = t0 + 86400 * 75
    for den in range(4):
        try:
            q = requests.get(f"https://query2.finance.yahoo.com/v8/finance/chart/{r.kod}.IS", params={"period1": t0, "period2": t1, "interval": "1d"}, headers=UA, timeout=30)
            if q.status_code == 429: time.sleep(20 * (den + 1)); continue
            j = q.json()["chart"]["result"][0]; ts = j.get("timestamp", [])
            q_ = j["indicators"]["quote"][0]
            for i, t in enumerate(ts):
                F.append({"kod": r.kod, "tarih": pd.Timestamp(t, unit="s").strftime("%Y-%m-%d"), "acilis": q_["open"][i], "yuksek": q_["high"][i], "dusuk": q_["low"][i], "kapanis": q_["close"][i]})
            log.append(f"{r.kod}: {len(ts)}"); break
        except Exception as e:
            log.append(f"{r.kod}: hata {e}"); time.sleep(5)
    time.sleep(1.5)
pd.DataFrame(F).to_csv("sonuc/halkarz/fiyat.csv", index=False)
open("sonuc/halkarz/fiyat_log.txt", "w").write("\n".join(log)); print(len(F), log[:10])

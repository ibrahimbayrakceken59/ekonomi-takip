"""F14: satmama taahhüdü bitişi etrafında fiyatlar (İş Yatırım, düzeltilmiş HGDG_ kapanış — getiri hesabı için uygun) -> sonuc/kilit/"""
import json, os, re, time, requests, pandas as pd
os.makedirs("sonuc/kilit", exist_ok=True)
d = json.load(open("sonuc/halkarz/sayfalar.json")); T = pd.read_csv("sonuc/halkarz/tablo.csv")
ilk = dict(zip(T.url, T.ilk_islem)); kod = dict(zip(T.url, T.kod))
ev = []
for x in d:
    h = x.get("ham", ""); m = re.search(r"Satmama Taahhüdü(.{0,200})", h)
    if not m or not re.search(r"1 Yıl, Ortaklar", m.group(1)): continue
    t = ilk.get(x["url"])
    if not isinstance(t, str): continue
    b = pd.Timestamp(t) + pd.Timedelta(days=365)
    if pd.Timestamp(t).year < 2020 or b > pd.Timestamp("2026-10-31"): continue
    ev.append({"kod": kod[x["url"]], "ilk_islem": t, "bitis": b.strftime("%Y-%m-%d")})
E = pd.DataFrame(ev); E.to_csv("sonuc/kilit/olaylar.csv", index=False); print(len(E))
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
F = []; log = []
for _, r in E.iterrows():
    b = pd.Timestamp(r.bitis)
    try:
        q = requests.get("https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil",
                         params={"hisse": r.kod, "startdate": (b - pd.Timedelta(days=45)).strftime("%d-%m-%Y"), "enddate": (b + pd.Timedelta(days=50)).strftime("%d-%m-%Y")}, headers=UA, timeout=60)
        v = q.json().get("value", [])
        F += [{"kod": r.kod, "tarih": pd.to_datetime(y["HGDG_TARIH"], dayfirst=True).strftime("%Y-%m-%d"), "kapanis": y["HGDG_KAPANIS"], "endeks": y.get("END_DEGER")} for y in v]
        log.append(f"{r.kod}: {len(v)}")
    except Exception as ex:
        log.append(f"{r.kod}: hata {str(ex)[:80]}")
    if len(log) % 20 == 0: pd.DataFrame(F).to_csv("sonuc/kilit/fiyat.csv", index=False)
    time.sleep(1.0)
pd.DataFrame(F).to_csv("sonuc/kilit/fiyat.csv", index=False); open("sonuc/kilit/log.txt", "w").write("\n".join(log)); print(len(F))

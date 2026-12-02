"""F18 hayatta kalma ve eşleştirme verisi (GPT, 2 Aralık 2026).
1) Geçmiş hisse evreni: İş Yatırım "Temel Değerler" sayfasının Wayback Machine arşiv kopyaları (yılda bir, 2015–2025) → o tarihte listelenen kodlar.
   Bugün listede olmayanlar = borsadan çıkan / kod değiştiren adaylar.
2) Tüm kodlar (bugünkü + çıkanlar): İş Yatırım HisseTekil günlük → aylık son değerler (kapanış, düzeltilmiş kapanış, piyasa değeri vb.) ve aylık hacim toplamı.
3) Çıkanlar için mali tablo 3Z (F18 ile aynı) → çıkanlar F18 evrenine eklenebilsin.
Kaldığı yerden devam eder. Çıktılar sonuc/hayatta/."""
import os, re, json, time, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
O = "sonuc/hayatta"; os.makedirs(O, exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
B = "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/"
SAYFA = "www.isyatirim.com.tr/tr-tr/analiz/hisse/Sayfalar/Temel-Degerler-Ve-Oranlar.aspx"
SURE = 270 * 60; t0 = time.time()
# 1) arşiv evreni
if not os.path.exists(f"{O}/evren_arsiv.csv"):
    cdx = requests.get("https://web.archive.org/cdx/search/cdx", params={"url": SAYFA, "output": "json", "from": "2014", "to": "2026",
                       "filter": "statuscode:200", "collapse": "timestamp:6"}, timeout=120).json()
    snaps = [r[1] for r in cdx[1:]]
    print("arşiv kopyası", len(snaps))
    satir = []
    for ts in snaps:
        try:
            h = requests.get(f"https://web.archive.org/web/{ts}id_/https://{SAYFA}", headers=UA, timeout=120).text
            kod = sorted(set(re.findall(r'hisse=([A-Z0-9]{3,6})', h)))
            satir += [{"ts": ts, "kod": k} for k in kod]
            if ts == snaps[0]: open(f"{O}/ornek_arsiv.html", "w").write(h[:400000])
        except Exception as e:
            print("hata", ts, e)
        time.sleep(2)
    pd.DataFrame(satir).to_csv(f"{O}/evren_arsiv.csv", index=False)
    h = requests.get("https://" + SAYFA, headers=UA, timeout=60).text; open(f"{O}/guncel.html", "w").write(h[:600000])
A = pd.read_csv(f"{O}/evren_arsiv.csv")
guncel = set(open("sonuc/sue/kodlar.txt").read().split()) if os.path.exists("sonuc/sue/kodlar.txt") else \
    set(re.findall(r'hisse=([A-Z0-9]{3,6})', requests.get("https://" + SAYFA, headers=UA, timeout=60).text))
cikan = sorted(set(A.kod) - guncel)
json.dump({"arsiv_kopya": int(A.ts.nunique()), "arsiv_kod": int(A.kod.nunique()), "guncel": len(guncel), "cikan_aday": len(cikan),
           "yillik_kod_sayisi": {str(k)[:4]: int(v) for k, v in A.groupby(A.ts.astype(str).str[:4]).kod.nunique().items()}},
          open(f"{O}/ozet.json", "w"), indent=1)
open(f"{O}/cikan.txt", "w").write("\n".join(cikan))
print("çıkan aday", len(cikan))
# 2) aylık fiyat/piyasa değeri/hacim, 3) çıkanların mali tablosu
bitti = set(open(f"{O}/ilerleme.txt").read().split()) if os.path.exists(f"{O}/ilerleme.txt") else set()
def is_(kod):
    try:
        r = requests.get(B + "HisseTekil", params={"hisse": kod, "startdate": "01-01-2014", "enddate": "30-11-2026"}, headers=UA, timeout=120)
        v = r.json().get("value", [])
        ay, kar = [], []
        if v:
            d = pd.DataFrame(v); d["t"] = pd.to_datetime(d["HGDG_TARIH"], dayfirst=True); d = d.sort_values("t").set_index("t")
            num = d.select_dtypes("number")
            m = num.resample("ME").last()
            for c in [c for c in num.columns if "HACIM" in c.upper()]: m[c + "_TOPLAM"] = num[c].resample("ME").sum()
            m["gun"] = num.iloc[:, 0].resample("ME").count(); m = m[m.gun > 0]
            m = m.reset_index().melt(id_vars="t", var_name="alan", value_name="deger").dropna()  # uzun biçim: kodlar arasında sütun farkı sorun olmaz
            m["t"] = m.t.dt.date.astype(str); m.insert(0, "kod", kod); ay = m.to_dict("records")
        if kod in cikan:
            for y in range(2026, 2013, -1):
                q = requests.get(B + "MaliTablo", params={"companyCode": kod, "exchange": "TRY", "financialGroup": "XI_29", "year1": y, "period1": 12,
                                 "year2": y, "period2": 9, "year3": y, "period3": 6, "year4": y, "period4": 3}, headers=UA, timeout=60)
                z = next((x for x in (q.json().get("value", []) if q.ok else []) if x.get("itemCode") == "3Z"), None)
                if z:
                    for i, a in enumerate((12, 9, 6, 3), 1):
                        val = z.get(f"value{i}")
                        if val not in (None, ""): kar.append({"kod": kod, "yil": y, "ay": a, "birikimli": float(val)})
                time.sleep(0.4)
        return kod, ay, kar, None
    except Exception as e:
        return kod, [], [], str(e)[:80]
kalan = [k for k in sorted(guncel | set(cikan)) if k not in bitti]; print("kalan", len(kalan))
AY, KAR, ok = [], [], []
def yaz():
    global AY, KAR, ok
    for ad, L in (("aylik", AY), ("cikan_kar", KAR)):
        if L: pd.DataFrame(L).to_csv(f"{O}/{ad}.csv", mode="a", header=not os.path.exists(f"{O}/{ad}.csv"), index=False)
    if ok:
        with open(f"{O}/ilerleme.txt", "a") as fh: fh.write("\n".join(ok) + "\n")
    AY, KAR, ok = [], [], []
with ThreadPoolExecutor(2) as ex:
    for kod, a, k, hata in ex.map(is_, kalan):
        AY += a; KAR += k
        if hata is None: ok.append(kod)
        if len(ok) >= 25: yaz()
        if time.time() - t0 > SURE: print("süre doldu"); break
yaz()

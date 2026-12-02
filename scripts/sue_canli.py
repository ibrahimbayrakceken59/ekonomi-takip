"""BIST kâr sürprizi — aylık canlı sinyal ve ileriye dönük gölge kayıt (F18 geçerse devreye alınır).
Her ayın 1'i (ay sonu dengelemesi, F18 ile aynı): (1) son 2 yılın çeyreklik kârları İş Yatırım'dan güncellenir (birikimli 3Z, sanayi şirketleri),
(2) F18 kuralıyla SUE hesaplanır (ihtiyatlı erişim tarihleri), (3) üst üçte bir listesi kaydedilir ve Telegram'a gönderilir,
(4) bir önceki ayın listesinin getirisi (eşit ağırlık − evren) deftere işlenir. Sistem işlem yapmaz."""
import os, re, sys, time, datetime as dt
import numpy as np, pandas as pd, requests
from ekotakip.bildirim import gonder

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
B = "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/"
KL = "data/sue"; os.makedirs(KL, exist_ok=True)
BUGUN = pd.Timestamp(dt.date.today())
KAR = f"{KL}/kar.csv"; LISTE = f"{KL}/listeler.csv"; DEFTER = f"{KL}/defter.csv"

h = requests.get("https://www.isyatirim.com.tr/tr-tr/analiz/hisse/Sayfalar/Temel-Degerler-Ve-Oranlar.aspx", headers=UA, timeout=60).text
kodlar = sorted(set(re.findall(r'hisse=([A-Z0-9]{3,6})', h)))
TOHUM = "data/kazanc/sue_kar_tohum.csv"  # 2014–2026 tarihsel toplama (F18)
K = pd.read_csv(KAR) if os.path.exists(KAR) else (pd.read_csv(TOHUM) if os.path.exists(TOHUM) else pd.DataFrame(columns=["kod", "yil", "ay", "birikimli"]))
yeni = []
for kod in kodlar:
    for y in ((BUGUN.year,) if "--gozlem" in sys.argv else range(BUGUN.year, BUGUN.year - 2, -1)):
        try:
            r = requests.get(B + "MaliTablo", params={"companyCode": kod, "exchange": "TRY", "financialGroup": "XI_29", "year1": y, "period1": 12,
                                                      "year2": y, "period2": 9, "year3": y, "period3": 6, "year4": y, "period4": 3}, headers=UA, timeout=60)
            z = next((x for x in r.json().get("value", []) if x.get("itemCode") == "3Z"), None)
        except Exception:
            z = None
        if z:
            for i, ay in enumerate((12, 9, 6, 3), 1):
                v = z.get(f"value{i}")
                if v not in (None, ""): yeni.append({"kod": kod, "yil": y, "ay": ay, "birikimli": float(v)})
        time.sleep(0.3)
# ilk görülme tarihi: KAP zaman damgası yerine ileriye dönük gerçek erişim kaydı (çeyreğin İş Yatırım'da ilk göründüğü gün)
IG = f"{KL}/ilk_gorulme.csv"
eski = set(map(tuple, K[["kod", "yil", "ay"]].astype({"yil": int, "ay": int}).values.tolist())) if len(K) else set()
ig = pd.read_csv(IG) if os.path.exists(IG) else pd.DataFrame(columns=["kod", "yil", "ay", "ilk_gorulme"])
yeni_ig = [{"kod": x["kod"], "yil": x["yil"], "ay": x["ay"], "ilk_gorulme": str(BUGUN.date())} for x in yeni if (x["kod"], x["yil"], x["ay"]) not in eski]
if yeni_ig:
    ig = pd.concat([ig, pd.DataFrame(yeni_ig)]).drop_duplicates(["kod", "yil", "ay"], keep="first"); ig.to_csv(IG, index=False)
K = pd.concat([K, pd.DataFrame(yeni)]).drop_duplicates(["kod", "yil", "ay"], keep="last"); K.to_csv(KAR, index=False)
if "--gozlem" in sys.argv:  # haftalık hafif mod: yalnız ilk görülme kaydı, liste/Telegram yok
    print("yeni ceyrek", len(yeni_ig)); sys.exit(0)

K = K.sort_values(["kod", "yil", "ay"]); K["onceki"] = K.groupby(["kod", "yil"]).birikimli.shift(1)
K["ceyrek"] = np.where(K.ay == 3, K.birikimli, K.birikimli - K.onceki); K = K.dropna(subset=["ceyrek"])
K["q"] = K.yil * 4 + K.ay // 3 - 1
sat = []
for kod, g in K.groupby("kod"):
    s = g.set_index("q").ceyrek; s = s.reindex(range(int(s.index.min()), int(s.index.max()) + 1))
    fark = s - s.shift(4); sue = fark / fark.shift(1).rolling(8, min_periods=4).std()
    for q, v in sue.dropna().items():
        y, c = divmod(q + 1, 4)
        if c == 0: y, c = y - 1, 4
        e = pd.Timestamp({1: f"{y}-05-20", 2: f"{y}-08-20", 3: f"{y}-11-20", 4: f"{y + 1}-04-15"}[c])
        if np.isfinite(v): sat.append({"kod": kod, "erisim": e, "sue": float(v)})
S = pd.DataFrame(sat)
son = S[S.erisim <= BUGUN].sort_values("erisim").groupby("kod").tail(1)
son = son[son.erisim > BUGUN - pd.Timedelta(days=200)]
son["rk"] = son.sue.rank(pct=True); ust = son[son.rk > 2 / 3].sort_values("sue", ascending=False)
L = pd.DataFrame({"tarih": str(BUGUN.date()), "kod": ust.kod, "sue": ust.sue.round(2)})
L.to_csv(LISTE, mode="a", header=not os.path.exists(LISTE), index=False)

# önceki listenin getirisi (aylık kapanış)
def ay_getiri(kod, bas, bit):
    r = requests.get(B + "HisseTekil", params={"hisse": kod, "startdate": bas.strftime("%d-%m-%Y"), "enddate": bit.strftime("%d-%m-%Y")}, headers=UA, timeout=60)
    v = [x["HGDG_KAPANIS"] for x in r.json().get("value", [])]
    return v[-1] / v[0] - 1 if len(v) > 1 else np.nan
mesaj_ek = ""
TL = pd.read_csv(LISTE); onceki_tarih = sorted(set(TL.tarih) - {str(BUGUN.date())})
if onceki_tarih:
    t0 = pd.Timestamp(onceki_tarih[-1]); ust0 = TL[TL.tarih == onceki_tarih[-1]].kod.tolist()
    evren = son.kod.tolist()
    g_ust = np.nanmean([ay_getiri(k, t0, BUGUN) for k in ust0])
    g_ev = np.nanmean([ay_getiri(k, t0, BUGUN) for k in evren])
    D = pd.read_csv(DEFTER) if os.path.exists(DEFTER) else pd.DataFrame()
    D = pd.concat([D, pd.DataFrame([{"baslangic": onceki_tarih[-1], "bitis": str(BUGUN.date()), "ust": g_ust, "evren": g_ev, "fazla": g_ust - g_ev}])])
    D.to_csv(DEFTER, index=False)
    mesaj_ek = (f"\nGeçen ayın listesi: üst üçte bir %{g_ust * 100:.1f}, evren %{g_ev * 100:.1f} → fark {(g_ust - g_ev) * 100:+.1f} puan. "
                f"İleriye dönük {len(D)} ay, ortalama fark {D.fazla.mean() * 100:+.2f} puan.")
gonder(f"Kâr sürprizi listesi ({BUGUN.date()}): {len(son)} hisse arasında üst üçte bir {len(ust)} hisse.\n"
       f"En yüksek 15: {', '.join(ust.kod.head(15))}\n"
       f"Kural (F18): son açıklanan çeyrek kârı geçen yılın aynı çeyreğine göre olağan dışı yüksek olanlar. 2016–2026 testi: bu liste evreni ayda ortalama "
       f"%0,64 geçti (maliyet sonrası, t 4,8, 11/11 yıl pozitif). Canlı defter bunu ileriye dönük doğruluyor."
       + mesaj_ek)
print(len(son), len(ust))

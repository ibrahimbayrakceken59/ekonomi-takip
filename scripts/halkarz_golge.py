"""Halka arz eşit dağıtım — ileriye dönük gölge kayıt (F13'ün canlı doğrulaması).
Her gün: halkarz.com'da son 10 günde güncellenen arz sayfaları okunur (robots.txt'ye uyulur, istekler arası 2 sn).
- İşlem başlamadan görülen eşit dağıtımlı arz 'kayitli' olarak deftere yazılır (zaman damgalı). İşlem başladıktan sonra ilk kez
  görülen arz 'gec_kayit' olur ve ileriye dönük kanıta sayılmaz.
- İşlem başlayan kayıtlı arzların fiyatı İş Yatırım'dan (düzeltilmemiş kapanış) izlenir; tavan serisi bitince R1 işlenir.
Kural (F13 ön kaydı): tavan (günlük ≥ %9,5) sürdükçe tut, tavan olmayan ilk günün kapanışında sat, en fazla 30 gün; maliyet %0,4.
Sistem işlem yapmaz. Bildirimler bilgi amaçlıdır."""
import os, re, time, datetime as dt, urllib.robotparser
import pandas as pd, requests
from ekotakip.bildirim import gonder

UA = "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"; H = {"User-Agent": UA}
KLASOR = "data/halkarz_golge"; DEFTER = f"{KLASOR}/defter.csv"; os.makedirs(KLASOR, exist_ok=True)
AY = {"Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6, "Temmuz": 7, "Ağustos": 8, "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12}
SUTUN = ["kod", "url", "kayit_zamani", "durum", "dagitim", "fiyat", "talep_metin", "ilk_islem", "kisi_lot", "kisi_tl", "tavan_gun", "r1", "sonuc_tarihi",
         "katilimci", "buyukluk_tl", "yogunluk_sinif", "talep_bildirildi"]
# F15 (LORD++ 2. keşif): katılımcı / arz büyüklüğü — sabit eşikler 2023–2026 üçte birliklerinden (katılımcı / milyon TL)
YOG_ESIK = (403.2, 1193.5)
YOG_TARIH = {"düşük": "ort. %29, medyan %17, zararlı %29", "orta": "ort. %52, medyan %42, zararlı %12", "yüksek": "ort. %104, medyan %81, zararlı %10"}
BUGUN = pd.Timestamp(dt.date.today())
MAL = 0.004

rtxt = requests.get("https://halkarz.com/robots.txt", headers=H, timeout=60).text
rp = urllib.robotparser.RobotFileParser(); rp.parse(rtxt.splitlines())


def al(u):
    if not rp.can_fetch(UA, u): return None
    time.sleep(2)
    try:
        r = requests.get(u, headers=H, timeout=60); return r.text if r.ok else None
    except Exception:
        return None


def sayi(s): return float(s.replace(".", "").replace(",", ".")) if s else None


def ayristir(u, t):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
    m = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))
    g = lambda d: (re.search(d, m).group(1).strip() if re.search(d, m) else None)
    ilk = re.search(r"Bist İlk İşlem Tarihi\s*:\s*(\d{1,2}) (\w+) (\d{4})", m)
    kb = re.search(r"([\d.]+) katılım ~ ([\d.,]+) Lot", m)
    bir = re.search(r"Yurt ?[İi]çi (?:Bireysel|Gerçek Kişi) ([\d.]+) ([\d.]+) %", m)
    lot = sayi(kb.group(2)) if kb else (sayi(bir.group(2)) / sayi(bir.group(1)) if bir and sayi(bir.group(1)) else None)
    fiyat = sayi(g(r"Halka Arz Fiyatı/Aralığı\s*:\s*([\d.,]+)"))
    return {"kod": g(r"Bist Kodu\s*:\s*([A-Z0-9]{3,6})"), "url": u, "fiyat": fiyat,
            "dagitim": g(r"Dağıtım Yöntemi\s*:\s*([^:]{3,40}?)\s+(?:\*+\s+)?Pay\s*:"),
            "talep_metin": g(r"Halka Arz Tarihi\s*:\s*(.{3,40}?)\s+Halka Arz Fiyatı"),
            "ilk_islem": (f"{ilk.group(3)}-{AY[ilk.group(2)]:02d}-{int(ilk.group(1)):02d}" if ilk and ilk.group(2) in AY else None),
            "kisi_lot": lot, "kisi_tl": (lot * fiyat if lot and fiyat else None),
            "kilit_1yil": bool(re.search(r"Satmama Taahhüdü.{0,200}?1 Yıl, Ortaklar", m)),
            "katilimci": (sayi(re.search(r"([\d.]+) katılım ~", m).group(1)) if re.search(r"([\d.]+) katılım ~", m) else (sayi(bir.group(1)) if bir else None)),
            "buyukluk_tl": (lambda b: sayi(b.group(1)) * (1e9 if b.group(2) == "Milyar" else 1e6) if b else None)(re.search(r"Halka Arz Büyüklüğü\s*～?\s*([\d.,]+)\s*(Milyar|Milyon)\s*TL", m))}


def fiyatlar(kod, bas):
    u = "https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil"
    q = requests.get(u, params={"hisse": kod, "startdate": (bas - pd.Timedelta(days=3)).strftime("%d-%m-%Y"), "enddate": BUGUN.strftime("%d-%m-%Y")}, headers=H, timeout=60)
    v = q.json().get("value", [])
    s = pd.Series({pd.to_datetime(x["HGDG_TARIH"], dayfirst=True): x["HG_KAPANIS"] for x in v}).sort_index()
    return s[s.index >= bas]


D = (pd.read_csv(DEFTER, dtype=str) if os.path.exists(DEFTER) else pd.DataFrame(columns=SUTUN)).reindex(columns=SUTUN)
# F14 ileriye dönük: satmama taahhüdü bitişleri (bitiş kayıt anından SONRA olanlar kanıta sayılır)
KILIT = f"{KLASOR}/kilit.csv"; KS = ["kod", "ilk_islem", "bitis", "kayit_zamani", "durum", "car_m10_m1", "car_0_5", "car_0_20", "sonuc_tarihi"]
K = pd.read_csv(KILIT, dtype=str) if os.path.exists(KILIT) else pd.DataFrame(columns=KS)
SIMDI = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
def kilit_ekle(kod, ilk):
    global K
    b = pd.Timestamp(ilk) + pd.Timedelta(days=365)
    if kod in set(K.kod) or b <= BUGUN: return
    K = pd.concat([K, pd.DataFrame([{"kod": kod, "ilk_islem": ilk, "bitis": b.strftime("%Y-%m-%d"), "kayit_zamani": SIMDI, "durum": "bekliyor"}])], ignore_index=True)
TOHUM = "data/kazanc/kilit_tohum.csv"
if os.path.exists(TOHUM):
    for _, t_ in pd.read_csv(TOHUM).iterrows(): kilit_ekle(t_.kod, t_.ilk_islem)
sm = al("https://halkarz.com/post-sitemap.xml") or ""
yeni_url = [u for u, lm in re.findall(r"<loc>(https://halkarz\.com/[a-z0-9\-]+-a-s/)</loc>\s*<lastmod>([^<]+)</lastmod>", sm)
            if pd.Timestamp(lm[:10]) >= BUGUN - pd.Timedelta(days=10)]
mesaj = []
for u in yeni_url:
    t = al(u)
    if not t: continue
    a = ayristir(u, t)
    if a["kod"] and a["ilk_islem"] and a["kilit_1yil"]: kilit_ekle(a["kod"], a["ilk_islem"])
    if not a["kod"] or a["kod"] in set(D.kod):
        if a["kod"] in set(D.kod) and a["ilk_islem"]:  # bilgi güncelle (ilk işlem tarihi, tahsis)
            i = D.index[D.kod == a["kod"]][0]
            for k in ("ilk_islem", "kisi_lot", "kisi_tl", "fiyat", "katilimci", "buyukluk_tl"):
                if a[k] is not None and pd.isna(D.at[i, k]): D.at[i, k] = a[k]
        continue
    if "Eşit" not in (a["dagitim"] or ""): continue
    if "Ertelendi" in (a["talep_metin"] or ""): continue
    gec = a["ilk_islem"] is not None and pd.Timestamp(a["ilk_islem"]) <= BUGUN
    satir = {**{k: None for k in SUTUN}, **a, "kayit_zamani": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
             "durum": "gec_kayit" if gec else "kayitli"}
    D = pd.concat([D, pd.DataFrame([satir])], ignore_index=True)
    if not gec:
        mesaj.append(f"Yeni eşit dağıtımlı halka arz kaydı: {a['kod']} — fiyat {a['fiyat']} TL, talep: {a['talep_metin']}.\n"
                     f"Tarihsel (2023–2026, 135 arz): tavan serisi bitince satma kuralında medyan net getiri %44, arzların %10–28'i zararlı (en kötü ≈ −%10).\n"
                     f"Gölge kayıt: sonuç işlem bittikten sonra işlenecek. İşlem önerisi değildir.")
# talep yoğunluğu: katılım sonucu ilan edildi, işlem başlamadı → bir kez bildir
for i, r in D[D.durum == "kayitli"].iterrows():
    if pd.notna(r.get("talep_bildirildi")) or pd.isna(r.get("katilimci")) or pd.isna(r.get("buyukluk_tl")): continue
    yog = float(r.katilimci) / float(r.buyukluk_tl) * 1e6
    sinif = "düşük" if yog < YOG_ESIK[0] else ("orta" if yog < YOG_ESIK[1] else "yüksek")
    D.loc[i, ["yogunluk_sinif", "talep_bildirildi"]] = [sinif, SIMDI]
    mesaj.append(f"Halka arz katılım sonucu: {r.kod} — {float(r.katilimci):,.0f} bireysel katılımcı, milyon TL arz başına {yog:,.0f} kişi → talep yoğunluğu {sinif}.\n"
                 f"Bu sınıfın 2023–2026 geçmişi (tavan bitince sat kuralı): {YOG_TARIH[sinif]}. Yoğunluk düşük olsa da ortalama pozitif; atlamak toplam kazancı azaltır.")
# sonuçlandırma
for i, r in D[D.durum.isin(["kayitli", "izleniyor"])].iterrows():
    if pd.isna(r.ilk_islem) or pd.Timestamp(r.ilk_islem) > BUGUN: continue
    try:
        s = fiyatlar(r.kod, pd.Timestamp(r.ilk_islem))
    except Exception:
        continue
    if s.empty: continue
    fiyat = float(r.fiyat); k = s.values; onceki = [fiyat] + list(k[:-1])
    j = next((n for n, (a_, b_) in enumerate(zip(k, onceki)) if a_ / b_ - 1 < 0.095), None)
    if j is None and len(k) < 30:
        D.at[i, "durum"] = "izleniyor"; continue
    j = 29 if j is None else min(j, 29)
    r1 = k[j] / fiyat - 1 - MAL
    D.loc[i, ["durum", "tavan_gun", "r1", "sonuc_tarihi"]] = ["sonuclandi", j, round(r1, 4), str(s.index[j].date())]
    tl = f", kişi başı ≈ {float(r.kisi_tl) * r1:,.0f} TL" if pd.notna(r.kisi_tl) else ""
    mesaj.append(f"Halka arz gölge sonucu: {r.kod} — tavan {j} gün sürdü, kural sonucu net %{r1 * 100:.1f}{tl}. İşlem önerisi değildir.")
# taahhüt bitişi: 5 gün önce bilgi, +35 takvim günü sonra sonuç
import numpy as np
for i, r in K.iterrows():
    b = pd.Timestamp(r.bitis)
    if r.durum == "bekliyor" and BUGUN >= b - pd.Timedelta(days=5) and BUGUN < b:
        mesaj.append(f"Satmama taahhüdü bitiyor: {r.kod} — {r.bitis}. Tarihsel (93 olay): sonraki 20 işlem gününde piyasaya göre "
                     f"ortalama −%2,1, medyan −%1,9; istatistiksel olarak kararsız (p 0,16). İleriye dönük kayıtta izleniyor.")
        K.at[i, "durum"] = "uyarildi"
    if r.durum in ("bekliyor", "uyarildi") and BUGUN >= b + pd.Timedelta(days=35):
        try:
            q = requests.get("https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil",
                             params={"hisse": r.kod, "startdate": (b - pd.Timedelta(days=45)).strftime("%d-%m-%Y"), "enddate": (b + pd.Timedelta(days=50)).strftime("%d-%m-%Y")}, headers=H, timeout=60)
            f = pd.DataFrame([{"t": pd.to_datetime(x["HGDG_TARIH"], dayfirst=True), "p": x["HGDG_KAPANIS"], "e": x.get("END_DEGER")} for x in q.json().get("value", [])]).dropna().sort_values("t").reset_index(drop=True)
            i0 = f.index[f.t >= b][0]
            ar = np.log(f.p).diff() - np.log(f.e).diff()
            K.loc[i, ["durum", "car_m10_m1", "car_0_5", "car_0_20", "sonuc_tarihi"]] = ["sonuclandi", round(ar.iloc[i0 - 10:i0].sum(), 4), round(ar.iloc[i0:i0 + 6].sum(), 4), round(ar.iloc[i0:i0 + 21].sum(), 4), str(BUGUN.date())]
            kk = K[K.durum == "sonuclandi"].car_0_20.astype(float)
            mesaj.append(f"Taahhüt bitişi sonucu: {r.kod} — piyasaya göre 20 gün %{float(K.at[i, 'car_0_20']) * 100:.1f}. İleriye dönük {len(kk)} olay, ortalama %{kk.mean() * 100:.1f}.")
        except Exception:
            pass
K[KS].to_csv(KILIT, index=False)
D[SUTUN].to_csv(DEFTER, index=False)
s = D[D.durum == "sonuclandi"]
if mesaj:
    ozet = f"\nİleriye dönük kayıt: {len(s)} sonuç, ortalama %{s.r1.astype(float).mean() * 100:.1f}" if len(s) else ""
    gonder("\n\n".join(mesaj) + ozet)
print(f"sayfa {len(yeni_url)}, defter {len(D)}, durumlar {D.durum.value_counts().to_dict()}, kilit {K.durum.value_counts().to_dict()}")

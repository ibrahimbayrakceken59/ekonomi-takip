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
SUTUN = ["kod", "url", "kayit_zamani", "durum", "dagitim", "fiyat", "talep_metin", "ilk_islem", "kisi_lot", "kisi_tl", "tavan_gun", "r1", "sonuc_tarihi"]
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
            "kisi_lot": lot, "kisi_tl": (lot * fiyat if lot and fiyat else None)}


def fiyatlar(kod, bas):
    u = "https://www.isyatirim.com.tr/_layouts/15/Isyatirim.Website/Common/Data.aspx/HisseTekil"
    q = requests.get(u, params={"hisse": kod, "startdate": (bas - pd.Timedelta(days=3)).strftime("%d-%m-%Y"), "enddate": BUGUN.strftime("%d-%m-%Y")}, headers=H, timeout=60)
    v = q.json().get("value", [])
    s = pd.Series({pd.to_datetime(x["HGDG_TARIH"], dayfirst=True): x["HG_KAPANIS"] for x in v}).sort_index()
    return s[s.index >= bas]


D = pd.read_csv(DEFTER, dtype=str) if os.path.exists(DEFTER) else pd.DataFrame(columns=SUTUN)
sm = al("https://halkarz.com/post-sitemap.xml") or ""
yeni_url = [u for u, lm in re.findall(r"<loc>(https://halkarz\.com/[a-z0-9\-]+-a-s/)</loc>\s*<lastmod>([^<]+)</lastmod>", sm)
            if pd.Timestamp(lm[:10]) >= BUGUN - pd.Timedelta(days=10)]
mesaj = []
for u in yeni_url:
    t = al(u)
    if not t: continue
    a = ayristir(u, t)
    if not a["kod"] or a["kod"] in set(D.kod):
        if a["kod"] in set(D.kod) and a["ilk_islem"]:  # bilgi güncelle (ilk işlem tarihi, tahsis)
            i = D.index[D.kod == a["kod"]][0]
            for k in ("ilk_islem", "kisi_lot", "kisi_tl", "fiyat"):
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
D[SUTUN].to_csv(DEFTER, index=False)
s = D[D.durum == "sonuclandi"]
if mesaj:
    ozet = f"\nİleriye dönük kayıt: {len(s)} sonuç, ortalama %{s.r1.astype(float).mean() * 100:.1f}" if len(s) else ""
    gonder("\n\n".join(mesaj) + ozet)
print(f"sayfa {len(yeni_url)}, defter {len(D)}, durumlar {D.durum.value_counts().to_dict()}")

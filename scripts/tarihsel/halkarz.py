"""Halka arz arşivi (halkarz.com): robots.txt'ye uyar, istekler arası 2 sn bekler. -> sonuc/halkarz/"""
import os, re, time, json, urllib.robotparser, requests
UA = "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"; H = {"User-Agent": UA}
os.makedirs("sonuc/halkarz", exist_ok=True); log = []
rtxt = requests.get("https://halkarz.com/robots.txt", headers=H, timeout=60).text
rp = urllib.robotparser.RobotFileParser(); rp.parse(rtxt.splitlines())  # kendi istemcimizle okunur (urllib 403 alıyordu)
log.append("robots: " + rtxt[:600])
def al(u):
    if not rp.can_fetch(UA, u):
        log.append(f"robots izin vermiyor: {u}"); return None
    time.sleep(2); r = requests.get(u, headers=H, timeout=60); return r.text if r.ok else None
ana = al("https://halkarz.com/") or ""
linkler = sorted(set(re.findall(r'href="(https://halkarz\.com/[a-z0-9\-]+-a-s/)"', ana)))
# arşiv sayfaları
for yol in ("https://halkarz.com/k/halka-arz/", "https://halkarz.com/arsiv/", "https://halkarz.com/sitemap.xml", "https://halkarz.com/post-sitemap.xml"):
    t = al(yol)
    log.append(f"{yol}: {'var' if t else 'yok'} {len(t or '')}")
    if t:
        linkler += re.findall(r'(https://halkarz\.com/[a-z0-9\-]+-a-s/)', t)
        for sm in re.findall(r'<loc>(https://halkarz\.com/[^<]*sitemap[^<]*)</loc>', t):
            t2 = al(sm)
            if t2: linkler += re.findall(r'(https://halkarz\.com/[a-z0-9\-]+-a-s/)', t2)
linkler = sorted(set(linkler)); log.append(f"şirket sayfası: {len(linkler)}")
kayit = []
for u in linkler:
    t = al(u)
    if not t: continue
    yil = re.search(r'"keywords":\["(\d{4})"', t)
    if not yil or int(yil.group(1)) < 2020: continue  # yalnız 2020 ve sonrası arzlar
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S)
    metin = re.sub(r"<[^>]+>", " ", t); metin = re.sub(r"\s+", " ", metin)
    def bul(desen):
        m = re.search(desen, metin, re.I); return m.group(1).strip() if m else None
    kayit.append({"url": u, "kod": bul(r"Bist Kodu\s*:?\s*([A-Z]{3,6})"), "fiyat": bul(r"Halka Arz Fiyatı[^0-9]{0,20}([0-9.,]+)\s*TL"),
                  "tarih": bul(r"Halka Arz Tarihi\s*:?\s*([^|]{5,60}?)(?:Dağıtım|Bist|Kodu)"), "bist_tarih": bul(r"Bist İşlem Tarihi\s*:?\s*([0-9]{1,2}[^A-Z]{3,30}20[0-9]{2})"),
                  "dagitim": bul(r"Dağıtım Yöntemi\s*:?\s*([^|]{3,40}?)(?:Pay|Aracı|Fiyat)"), "katilimci": bul(r"([0-9.]{5,})\s*(?:kişi|yatırımcı|katılımcı)"),
                  "kisi_basi_lot": bul(r"(?:Kişi başı|kişi başına)[^0-9]{0,40}([0-9.,]+)\s*lot"), "yil": int(yil.group(1)), "ham": metin[:12000]})
json.dump(kayit, open("sonuc/halkarz/sayfalar.json", "w"), ensure_ascii=False)
open("sonuc/halkarz/log.txt", "w").write("\n".join(log)); print("\n".join(log), len(kayit))

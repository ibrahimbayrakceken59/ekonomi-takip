"""BIST pay endeksleri dönemsel değişiklikleri (katalog 37) — erişim ve METAVERİ yoklaması (7 Aralık 2026 otonom oturumu).
Getiri/fiyat HESAPLANMAZ ve YAZILMAZ (D-veri-korlugu: ön kayıttan önce yalnız metaveri). Fiyat uç noktası için yalnız
durum kodu, satır sayısı, ilk/son tarih yazılır. Olay tanımı (duyuru metni: hangi pay eklendi/çıkarıldı, tarihler) sonuç değişkeni
değildir; yazılır. robots.txt'in kapattığı yol istenmez; 403/429 alınan kaynak yeniden denenmez (otomatik erişime kapalı kaynak aşılmaz).
Çıktı: sonuc/bist_endeks/ (yoklama.txt, duyuru_<id>.txt, literatur.json)"""
import json, os, re, time, urllib.robotparser
import requests

O = "sonuc/bist_endeks"; os.makedirs(O, exist_ok=True)
UA = "ekonomi-takip-arastirma/1.0"
S = requests.Session(); S.headers["User-Agent"] = UA
out = []


def yaz(b, x):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)[:3000]
    out.append(f"### {b}\n{s}\n"); print(b, s[:300], flush=True)


def get(url, **p):
    try:
        r = S.get(url, params=p, timeout=40)
        return r.status_code, r
    except Exception as e:
        return -1, str(e)[:200]


def metin(html):
    html = re.sub(r"(?is)<(script|style).*?</\1>", " ", html)
    t = re.sub(r"(?s)<[^>]+>", " ", html)
    return re.sub(r"\s+", " ", t).strip()


# 1) robots.txt
rp = {}
for kok in ["https://borsaistanbul.com", "https://www.borsaistanbul.com", "https://www.kap.org.tr"]:
    r = urllib.robotparser.RobotFileParser(); r.set_url(kok + "/robots.txt")
    try:
        k, resp = get(kok + "/robots.txt")
        r.parse(resp.text.splitlines() if k == 200 else []); rp[kok] = r
        yaz(f"robots {kok} [{k}]", resp.text[:800] if k == 200 else str(resp)[:200])
    except Exception as e:
        yaz(f"robots {kok} hata", str(e)[:200])


def izinli(url):
    for kok, r in rp.items():
        if url.startswith(kok):
            return r.can_fetch(UA, url)
    return True


# 2) Duyuru listesi ve bilinen dönemsel değişiklik duyuruları
kapali = set()
for url in ["https://borsaistanbul.com/bist-endeksleri/endeks-duyurulari",
            "https://borsaistanbul.com/duyuru/15483/bist-pay-endeksleri-donemsel-degisiklikleri",
            "https://borsaistanbul.com/duyuru/15598/bist-pay-endeksleri-donemsel-degisiklikleri",
            "https://www.borsaistanbul.com/duyuru/15596/bist-pay-endeksleri-donemsel-degisiklikleri",
            "https://borsaistanbul.com/duyuru/14707/2024-yili-dorduncu-uc-aylik-donemi-icin-bist-pay-endeksleri-kapsaminda-yer-alacak-paylar-belirlenmistir",
            "https://borsaistanbul.com/duyuru/14682/2024-yili-ucuncu-uc-aylik-donemi-icin-bist-pay-endeksleri-kapsaminda-yer-alacak-paylar-belirlenmistir"]:
    alan = url.split("/")[2]
    if alan in kapali:
        yaz(f"atlandı (alan kapalı) {url}", ""); continue
    if not izinli(url):
        yaz(f"robots.txt izin vermiyor {url}", ""); continue
    k, r = get(url)
    if k in (401, 403, 429) or k == -1:
        kapali.add(alan); yaz(f"duyuru [{k}] {url}", "erişim yok; yeniden denenmeyecek"); continue
    t = metin(r.text) if k == 200 else ""
    m = re.search(r"/duyuru/(\d+)", url)
    pdf = sorted(set(re.findall(r'href="([^"]+\.(?:pdf|xlsx?))"', r.text, re.I)))[:20] if k == 200 else []
    if m and k == 200:
        open(f"{O}/duyuru_{m.group(1)}.txt", "w").write(t[:20000] + "\n\nEKLER:\n" + "\n".join(pdf))
    linkler = sorted(set(re.findall(r'href="([^"]*duyuru/\d+[^"]*)"', r.text))) if k == 200 else []
    yaz(f"duyuru [{k}] {url}", {"uzunluk": len(t), "ilk_600": t[:600], "ekler": pdf,
                                 "duyuru_linki_sayisi": len(linkler), "donemsel_linkler": [l for l in linkler if "donem" in l][:40]})
    time.sleep(2)

# 3) Fiyat uç noktası: YALNIZ metaveri (satır sayısı, ilk/son tarih). Fiyat yazılmaz.
for sem in ["XU030.IS", "XU100.IS", "THYAO.IS", "SASA.IS"]:
    k, r = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sem}", range="10y", interval="1d")
    if k == 200:
        try:
            ts = r.json()["chart"]["result"][0]["timestamp"]
            yaz(f"yahoo {sem} [{k}]", {"satir": len(ts), "ilk": time.strftime("%Y-%m-%d", time.gmtime(ts[0])),
                                        "son": time.strftime("%Y-%m-%d", time.gmtime(ts[-1]))})
        except Exception as e:
            yaz(f"yahoo {sem} [{k}] biçim", str(e)[:200])
    else:
        yaz(f"yahoo {sem} [{k}]", str(r)[:200] if k == -1 else r.text[:200])
    time.sleep(1)

# 4) Literatür (OpenAlex, başlık+özet filtresi; protokol adım 3)
lit = {}
for ad, q in [("bist_inclusion", "index inclusion Borsa Istanbul"),
              ("bist_constituent", "index changes Istanbul stock exchange"),
              ("em_index_addition", "index addition price pressure emerging market")]:
    k, r = get("https://api.openalex.org/works", filter=f"title_and_abstract.search:{q}", **{"per-page": 15},
               select="title,publication_year,cited_by_count,doi")
    lit[ad] = r.json().get("results", []) if k == 200 else f"[{k}]"
    yaz(f"openalex {ad} [{k}]", lit[ad] if isinstance(lit[ad], str) else [(w["publication_year"], w["cited_by_count"], w["title"]) for w in lit[ad]])
    time.sleep(1)
json.dump(lit, open(f"{O}/literatur.json", "w"), ensure_ascii=False, indent=1)

open(f"{O}/yoklama.txt", "w").write("\n".join(out))

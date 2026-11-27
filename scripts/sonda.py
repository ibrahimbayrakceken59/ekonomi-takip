"""Akakçe kategori adları ve ikinci el pazar erişimi sondası."""
import requests, time, pathlib, re, json
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept-Language": "tr-TR,tr;q=0.9"}
AK = ["cep-telefonu", "laptop-notebook", "monitor", "islemci", "anakart", "power-supply", "tablet", "televizyon",
      "klima", "kombi", "buzdolabi", "camasir-makinesi", "bulasik-makinesi", "otomobil-lastikleri", "lastik",
      "akilli-saat", "oyun-konsolu", "yazici", "harici-disk", "usb-bellek", "bisiklet", "elektrikli-supurge",
      "kahve-makinesi", "matkap", "jenerator", "gunes-paneli", "aku", "zeytinyagi", "ayçiçek-yagi", "bebek-mamasi"]
DIS = {"sahibinden": "https://www.sahibinden.com/ekran-karti", "letgo": "https://www.letgo.com/arama?q=ekran%20karti",
       "dolap": "https://dolap.com/ara?q=ekran", "gittigidiyor": "https://www.gittigidiyor.com/",
       "pazarama": "https://www.pazarama.com/arama?q=ram", "amazon_tr": "https://www.amazon.com.tr/s?k=ddr5+ram",
       "mediamarkt": "https://www.mediamarkt.com.tr/tr/search.html?query=ram", "teknosa": "https://www.teknosa.com/arama/?s=ram"}
out = []
def say(html):
    n = 0
    for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        try:
            d = json.loads(b)
        except ValueError:
            continue
        for g in d.get("@graph", [d]) if isinstance(d, dict) else []:
            if g.get("@type") == "ItemList":
                n += len(g.get("itemListElement", []))
    return n
for k in AK:
    try:
        r = requests.get(f"https://www.akakce.com/{k}.html", headers=UA, timeout=25)
        out.append(f"akakce/{k}\t{r.status_code}\turun={say(r.text) if r.status_code == 200 else 0}")
    except Exception as e:
        out.append(f"akakce/{k}\tHATA {type(e).__name__}")
    time.sleep(2)
for ad, url in DIS.items():
    try:
        r = requests.get(url, headers=UA, timeout=25)
        out.append(f"{ad}\t{r.status_code}\t{len(r.text)}B")
    except Exception as e:
        out.append(f"{ad}\tHATA {type(e).__name__}")
    time.sleep(2)
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True)
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
print("\n".join(out))

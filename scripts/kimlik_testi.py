"""Gizli değer testi: yalnızca var/yok ve HTTP durumu yazar; hiçbir anahtar, token veya veri yazılmaz."""
import os, subprocess, requests, datetime as dt, pathlib
out = []
def var(ad): return "VAR" if os.environ.get(ad) else "YOK"
for ad in ["KAGGLE_API_TOKEN", "EPIAS_KULLANICI", "EPIAS_SIFRE"]:
    out.append(f"{ad}: {var(ad)}")
# Kaggle
if os.environ.get("KAGGLE_API_TOKEN"):
    for ad, cmd in [("olist", ["kaggle", "datasets", "files", "olistbr/brazilian-ecommerce"]),
                    ("m5", ["kaggle", "competitions", "files", "m5-forecasting-accuracy"])]:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        ilk = (r.stdout.strip().splitlines() or [""])[:3]
        hata = r.stderr.strip().splitlines()[-1:] if r.returncode else []
        out.append(f"kaggle {ad}: çıkış {r.returncode} | {ilk} {hata}")
# EPİAŞ: TGT al, sonra dünkü gerçek zamanlı tüketimi iste
if os.environ.get("EPIAS_KULLANICI") and os.environ.get("EPIAS_SIFRE"):
    try:
        r = requests.post("https://giris.epias.com.tr/cas/v1/tickets",
                          data={"username": os.environ["EPIAS_KULLANICI"], "password": os.environ["EPIAS_SIFRE"]},
                          headers={"Accept": "text/plain"}, timeout=40)
        out.append(f"epias giriş: {r.status_code}")
        tgt = r.text.strip() if r.status_code in (200, 201) else ""
        if tgt:
            d = (dt.datetime.utcnow() - dt.timedelta(days=2)).strftime("%Y-%m-%dT00:00:00+03:00")
            q = requests.post("https://seffaflik.epias.com.tr/electricity-service/v1/consumption/data/realtime-consumption",
                              json={"startDate": d, "endDate": d}, headers={"TGT": tgt, "Accept-Language": "tr"}, timeout=60)
            n = len(q.json().get("items", [])) if q.ok else 0
            out.append(f"epias tüketim: {q.status_code}, {n} saatlik satır")
    except Exception as e:
        out.append(f"epias hata: {type(e).__name__}")
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True)
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

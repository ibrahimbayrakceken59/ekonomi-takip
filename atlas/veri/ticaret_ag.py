"""ATLAS küresel ticaret ağı — UN Comtrade (mevcut COMTRADE_KEY), büyük ekonomilerin ortak ülkelere göre TOPLAM mal ihracatı.
Bildiren ülke beyanı (ihracat, FOB, ABD doları), yıllık. Yalnız okuma; hiçbir deneye/dala dokunmaz.
Çıktı: <cikti>/ticaret_ag.json → {yil, akislar:[{r, p, v}], bildirenler, kaynak, kapsam_notu}
Kullanım: COMTRADE_KEY=... python atlas/veri/ticaret_ag.py --cikti /tmp/atlas/veri [--yil 2024]"""
import argparse, json, os, sys, time, datetime as dt
import requests

URL = "https://comtradeapi.un.org/data/v1/get/C/A/HS"
# Comtrade bildiren kodları (M49; Fransa 251, Hindistan 699, İtalya 380, ABD 842, İsviçre 757 Comtrade'e özgüdür)
BILDIRENLER = {842: "USA", 156: "CHN", 276: "DEU", 392: "JPN", 410: "KOR", 699: "IND", 826: "GBR", 251: "FRA", 380: "ITA", 528: "NLD",
               124: "CAN", 484: "MEX", 76: "BRA", 643: "RUS", 682: "SAU", 784: "ARE", 702: "SGP", 724: "ESP", 36: "AUS", 757: "CHE",
               792: "TUR", 360: "IDN", 704: "VNM", 458: "MYS", 764: "THA", 616: "POL", 56: "BEL", 710: "ZAF", 32: "ARG", 818: "EGY"}
ORTAK_SAYISI = 10          # bildiren başına en büyük ortaklar
TOPLULUK = {"EUN", "_X", "X1", "XX", "W00", "WLD", "S19", "R4", "E19"}   # bölge/toplu ortaklar (ülke değil) atılır


def cek(kod, yil, anahtar, s):
    p = {"reporterCode": str(kod), "flowCode": "X", "period": str(yil), "cmdCode": "TOTAL", "partner2Code": "0", "customsCode": "C00", "motCode": "0", "includeDesc": "true"}
    for deneme in range(4):
        try:
            r = s.get(URL, params=p, headers={"Ocp-Apim-Subscription-Key": anahtar}, timeout=90)
            if r.status_code == 200:
                return r.json().get("data") or []
            if r.status_code in (401, 403):
                sys.exit(f"Comtrade anahtarı reddedildi (HTTP {r.status_code})")
            print("Comtrade HTTP", r.status_code, "→ yeniden", flush=True)
        except requests.RequestException as e:
            print("bağlantı hatası", type(e).__name__, flush=True)
        time.sleep(8 * (deneme + 1))
    return []


def main():
    a = argparse.ArgumentParser(); a.add_argument("--cikti", required=True); a.add_argument("--yil", type=int, default=dt.date.today().year - 2); g = a.parse_args()
    anahtar = os.environ.get("COMTRADE_KEY", "").strip()
    if not anahtar: sys.exit("COMTRADE_KEY yok")
    s = requests.Session(); akis, bildiren, eksik = [], [], []
    for kod, a3 in BILDIRENLER.items():
        ham = cek(kod, g.yil, anahtar, s)
        for d in ham: d["partnerISO"] = (d.get("partnerISO") or "").strip()
        # yalnız ülke ortaklar: 3 harfli ISO; bölge/toplu ve "başka yerde belirtilmemiş" kodları (ör. A59, X1, _X) atılır
        satir = [d for d in ham if d.get("partnerCode") not in (0, None) and d["partnerISO"] not in TOPLULUK
                 and len(d["partnerISO"]) == 3 and d["partnerISO"].isalpha() and d["partnerISO"].isupper() and not d["partnerISO"].startswith("X") and d.get("primaryValue")]
        time.sleep(1.2)   # ücretsiz anahtar hız sınırı
        if not satir: eksik.append(a3); continue
        toplam = sum(float(d["primaryValue"]) for d in satir)
        bildiren.append({"a3": a3, "toplam_ihracat": round(toplam)})
        for d in sorted(satir, key=lambda d: -float(d["primaryValue"]))[:ORTAK_SAYISI]:
            akis.append({"r": a3, "p": d["partnerISO"], "v": round(float(d["primaryValue"]))})
        print(a3, len(satir), "ortak", flush=True)
    os.makedirs(g.cikti, exist_ok=True)
    simdi = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    json.dump({"yil": g.yil, "akislar": akis, "bildirenler": bildiren, "eksik_bildiren": eksik, "ortak_sayisi": ORTAK_SAYISI,
               "kapsam_notu": f"{len(bildiren)} büyük ekonominin {g.yil} yılı toplam mal ihracatı, her biri için en büyük {ORTAK_SAYISI} ortak. "
                              "Bildiren ülke beyanı (FOB, ABD doları); hizmet ticareti, küçük ülkeler arası akışlar ve Comtrade'in 'başka yerde belirtilmemiş' ortak kodları dahil değildir."
                              + (f" Verisi olmayan: {', '.join(eksik)}." if eksik else ""),
               "kaynak": {"dal": "atlas-veri", "yol": "veri/ticaret_ag.json", "commit": None, "dal_zamani": simdi, "dosya_zamani": simdi, "tur": "gercek",
                          "aciklama": "UN Comtrade (comtradeapi.un.org), HS TOTAL, ihracat, bildiren beyanı", "gozlem": f"{g.yil} (yıllık dönem)", "gozlem_turu": "dönem"}},
              open(os.path.join(g.cikti, "ticaret_ag.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(len(akis), "akış;", len(bildiren), "bildiren; eksik", eksik)
    if len(bildiren) < 10: sys.exit("çok az bildiren — yazılmadı sayılır")


if __name__ == "__main__":
    main()

"""İhracat aracılığı taraması — ham veri toplama (10 Ara 2026).

Soru: Türkiye'nin rekabetçi olduğu hangi ürünleri, hangi ülkeler çoğunlukla Çin'den alıyor? Bu modül yalnız BM Comtrade'den
ham veriyi çeker (her hedef ülkenin dünya / Çin / Türkiye'den ithalatı + Türkiye'nin dünyaya ihracatı, HS6, yıllık).
Analiz ayrı yapılır. Ekonomi takip motorlarından ve deneylerden bağımsızdır; gerçek işlem yoktur.
"""
import sys
import time
from pathlib import Path

import pandas as pd

from ithalat import comtrade

YIL = 2024
DATA = Path("data/ihracat")
# Hedef ithalatçılar: İspanyolca konuşulan pazarlar + yakın/büyüyen pazarlar
HEDEF = {484: "Meksika", 170: "Kolombiya", 152: "Şili", 604: "Peru", 32: "Arjantin", 218: "Ekvador", 320: "Guatemala",
         214: "Dominik Cum.", 188: "Kosta Rika", 591: "Panama", 858: "Uruguay", 724: "İspanya",
         682: "Suudi Arabistan", 784: "BAE", 818: "Mısır", 504: "Fas", 12: "Cezayir", 616: "Polonya", 642: "Romanya",
         398: "Kazakistan", 860: "Özbekistan", 404: "Kenya", 710: "Güney Afrika", 842: "ABD", 826: "Birleşik Krallık", 276: "Almanya"}


def kaydet(ad, df):
    DATA.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATA / f"{ad}.csv", index=False)


def main():
    yil = int(sys.argv[1]) if len(sys.argv) > 1 else YIL
    eksik = []
    if not (DATA / f"tr_ihracat_{yil}.csv").exists():
        kaydet(f"tr_ihracat_{yil}", comtrade.cek(792, [0], "X", yil))
    for kod, ad in HEDEF.items():
        p = DATA / f"ithalat_{kod}_{yil}.csv"
        if p.exists():
            continue
        df = comtrade.cek(kod, [0, 156, 792], "M", yil)
        if df.empty:
            df = comtrade.cek(kod, [0, 156, 792], "M", yil - 1)
        print(f"{ad} ({kod}): {len(df)} satır", flush=True)
        if df.empty:
            eksik.append(ad)
        else:
            kaydet(f"ithalat_{kod}_{yil}", df)
        time.sleep(2)
    print("eksik:", ", ".join(eksik) or "yok")


if __name__ == "__main__":
    main()

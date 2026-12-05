"""F13 örneklem genişletmesinin yeniden üretimi (eleştiri 2026-12-04 önemli 3).

halkarz/tablo.csv'de kisi_tl boş olan eşit dağıtımlı arzlar için kişi başı tahsis, halkarz/sayfalar.json'daki
"Halka Arz Sonuçları" tablosunun "Yurt İçi Bireysel | Yurtiçi Bireysel | Yurt İçi Gerçek Kişi <kişi> <lot>" satırından türetilir:
    kisi_tl = (bireysel lot / bireysel kişi) × arz fiyatı
Tabloda kisi_tl doluysa (halkarz.com'un kişi başı lot alanından) o değer korunur.

Kullanım:
  python scripts/kazanc/f13_tahsis.py tablo.csv sayfalar.json genis_tablo.csv
  python scripts/kazanc/f13_ipo.py genis_tablo.csv fiyat.csv        # → /tmp/f13_arzlar.csv
Veri: origin/tarihsel-sonuc:halkarz/{tablo.csv,fiyat.csv,sayfalar.json}.
"""
import sys, json, re
import pandas as pd

DESEN = re.compile(r"Yurt\s?[İi]çi\s+(?:Bireysel|Gerçek Kişi)\s+([\d.]+)\s+([\d.]+)")


def sayi(s):
    return float(s.replace(".", ""))


def bireysel(ham):
    m = DESEN.search(ham or "")
    if not m: return None, None
    return sayi(m.group(1)), sayi(m.group(2))


def main(tablo, sayfalar, cikti):
    T = pd.read_csv(tablo)
    S = {x["url"]: x for x in json.load(open(sayfalar))}
    turet = 0
    for i, r in T.iterrows():
        kisi, lot = bireysel(S.get(r.url, {}).get("ham"))
        T.loc[i, "bireysel_kisi"] = kisi; T.loc[i, "bireysel_lot"] = lot
        if pd.isna(r.kisi_tl) and kisi and lot and pd.notna(r.fiyat):
            T.loc[i, "kisi_tl"] = lot / kisi * r.fiyat
            T.loc[i, "kisi_kaynak"] = "turetilen_bireysel"
            turet += 1
        elif pd.notna(r.kisi_tl):
            T.loc[i, "kisi_kaynak"] = "tablo"
    T.to_csv(cikti, index=False)
    print(f"satır {len(T)}, tabloda kisi_tl {int((T.kisi_kaynak == 'tablo').sum())}, türetilen {turet}, "
          f"eşit dağıtım ve kisi_tl dolu {int((T.dagitim.fillna('').str.contains('Eşit') & T.kisi_tl.notna()).sum())}")


if __name__ == "__main__":
    main(*sys.argv[1:4])

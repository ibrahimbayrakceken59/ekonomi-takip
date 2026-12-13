"""B-ENDEKS-1 sonuç raporu — yeniden üretim + betimsel ekler (13 Aralık 2026). Veri çekmez; v6'nın olay.csv çıktısını okur.

Yeniden üretim: v6 `istatistik` fonksiyonu olay.csv'den birincil sonucu (B = 1e6, aynı tohum) yeniden hesaplar; ozet.json ile aynı olmalı.
Betimsel (karar değil, sicile yazılmaz; eleştiri 2026-12-12):
- önemli 2: dönem başına (alınacak brüt AR ortalaması − çıkarılacak brüt AR ortalaması), tek yönlü t. Endeks talebine özgü etki varsa > 0 olmalı.
- küçük 1: yürürlük sonrası 5 gün geri dönüş birincil örneklemle (D: dahil olaylar); v6 betimseli tüm alınacaklarla (A) hesaplıyordu — ikisi yan yana.
- küçük 2: s3 (tek gün < −%10 olan olaylar hariç) tek yönlü kırpmadır; dışlanan olay sayısı ve m kayması yazılır.
Kullanım: python scripts/tarihsel/bist_endeks_rapor.py <olay.csv> [<ozet.json>]"""
import csv, importlib.util, json, pathlib, sys

_d = pathlib.Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("v6", _d / "bist_endeks_v6.py"); v6 = importlib.util.module_from_spec(_s); _s.loader.exec_module(v6)

SAYI = ("net", "ar", "ar_adj", "ar_acilis", "ar_sonra5")
BAYRAK = ("bolunmeli", "dusus10", "uzun_bosluk")


def oku(yol):
    out = []
    for r in csv.DictReader(open(yol, encoding="utf-8")):
        for k in SAYI:
            r[k] = float(r[k]) if r.get(k) not in (None, "") else None
        for k in BAYRAK:
            r[k] = r.get(k) not in (None, "", "0", "False")
        out.append(r)
    return out


def fark(D, C):
    a, c = v6.donem_ort(D, "ar"), v6.donem_ort(C, "ar")
    ortak = sorted(set(a) & set(c))
    x = [a[k] - c[k] for k in ortak]
    m = sum(x) / len(x)
    return {"D": len(x), "m": m, "p_t_tek": v6.p_t_tek(x), "pozitif_donem": sum(1 for v in x if v > 0)}


def rapor(satirlar, B=v6.B_BOOT):
    A = [o for o in satirlar if o["tur"] == "alinacak"]
    D = [o for o in A if o["net"] is not None]
    C = [o for o in satirlar if o["tur"] == "cikarilacak" and o["dislama"] == "" and o["ar"] is not None]
    return {
        "birincil_yeniden": v6.istatistik(D, B=B),
        "fark_alinacak_eksi_cikarilacak": fark(D, C),
        "sonra5_A_eski": v6.istatistik([o for o in A if o["ar_sonra5"] is not None], "ar_sonra5", B=0),
        "sonra5_D_yeni": v6.istatistik([o for o in D if o["ar_sonra5"] is not None], "ar_sonra5", B=0),
        "s3_dislanan_olay": sum(1 for o in D if o["dusus10"]),
        "s3_dusus10_haric": v6.istatistik([o for o in D if not o["dusus10"]], B=0),
    }


if __name__ == "__main__":
    r = rapor(oku(sys.argv[1]))
    if len(sys.argv) > 2:
        b = json.load(open(sys.argv[2], encoding="utf-8"))["birincil"]
        r["yeniden_uretim_esit"] = all(abs(r["birincil_yeniden"][k] - b[k]) < 1e-12 for k in ("m", "p_boot", "p_t", "p")) and r["birincil_yeniden"]["n"] == b["n"]
    print(json.dumps(r, ensure_ascii=False, indent=1))

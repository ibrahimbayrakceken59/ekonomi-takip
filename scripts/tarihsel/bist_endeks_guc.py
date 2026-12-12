"""B-ENDEKS-1 güç ve boyut simülasyonu (12 Aralık 2026 otonom oturumu) — VERİ KULLANMAZ (yalnız metaveri: dönem başına olay sayısı).

Ön kayıt: docs/on_kayit_bist_endeks_2026_12.md. Birincil istatistik: 40 dönemin (BIST 100 yürürlük çeyreği) eşit ağırlıklı
dönem ortalaması m = ort_d( ort_i∈d net_AR_i ); p = dönem bootstrap'ı (merkezlenmiş, B tekrar), tek yönlü (H1: m > 0).
Üretim modeli (D-guc-aylik: boyut + güç): net_AR_i = μ + s_p·z_d + s_i·t3_i/√3 ; z_d ~ N(0,1) dönem ortak şoku, t3 kalın kuyruk.
Varsayım ızgarası (veri değil; BIST orta/küçük ölçekli pay, ~8 işlem günü, günlük özgün oynaklık %2–3,2):
s_i ∈ {0,06; 0,09}, s_p ∈ {0,01; 0,025}. Dönem olay sayıları kapsam_nedeni.csv'den (eksiksiz alınacak, 294 olay / 40 dönem).
Çalıştırma: python scripts/tarihsel/bist_endeks_guc.py  (≈1 dk)"""
import json
import numpy as np

N_DONEM = [3, 3, 2, 3, 2, 5, 5, 5, 4, 6, 5, 6, 4, 4, 4, 5, 6, 22, 5, 4, 6, 6, 11, 10, 17, 9, 10, 7, 8, 9, 5, 9, 8, 7, 9, 10, 10, 10, 3, 27]
ALFA = 0.0006  # tutucu α (sıra 14) ≈ 0,000609; lord_alfa 0,000777


def boot_p(m, B, rng):
    """m: dönem ortalamaları (1-B dizi). Merkezlenmiş dönem bootstrap'ı, tek yönlü p (≥ gözlenen)."""
    x = m - m.mean(); n = len(m); say = 0; kalan = B
    while kalan > 0:
        b = min(kalan, 50_000)
        idx = rng.integers(0, n, size=(b, n))
        say += int((x[idx].mean(axis=1) >= m.mean()).sum()); kalan -= b
    return (1 + say) / (B + 1)


def donem_ort(mu, s_i, s_p, rng):
    return np.array([mu + s_p * rng.standard_normal() + s_i * (rng.standard_t(3, size=k) / np.sqrt(3)).mean() for k in N_DONEM])


def main(sim=400, B=20_000, tohum=20261212):
    rng = np.random.default_rng(tohum)
    sonuc = []
    for s_i in (0.06, 0.09):
        for s_p in (0.01, 0.025):
            boyut = {}
            p0 = np.array([boot_p(donem_ort(0.0, s_i, s_p, rng), 4_000, rng) for _ in range(sim)])
            boyut = {"0.05": float((p0 <= 0.05).mean()), "0.01": float((p0 <= 0.01).mean())}
            guc = {}
            for mu in (0.005, 0.01, 0.02, 0.03):
                p = np.array([boot_p(donem_ort(mu, s_i, s_p, rng), B, rng) for _ in range(sim // 2)])
                guc[str(mu)] = float((p <= ALFA).mean())
            sonuc.append({"s_i": s_i, "s_p": s_p, "boyut_H0": boyut, "guc_alfa_0.0006": guc})
            print(json.dumps(sonuc[-1]), flush=True)
    return sonuc


if __name__ == "__main__":
    main()

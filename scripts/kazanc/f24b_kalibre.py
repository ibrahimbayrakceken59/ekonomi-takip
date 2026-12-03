"""F24b karar istatistiği ve p değerinin sentetik kalibrasyonu (gerçek seri kullanılmaz).
İstatistik (G): u_m = y_m − r_m için NW(6) regresyonu u ~ 1 + z_m + u_{m−1} + z_{m−1}; z_m eğiminin t'si (tek yönlü, > 0).
  u_{m−1} ve z_{m−1} kontrolleri, ortak yavaş rejimin (TL değer kaybı / reel faiz dönemleri) bir ay önceki değerini tutar; böylece test
  "bu ayın maliyet sinyali, geçen ayın durumunun ötesinde bu ayın fiyat değişimini öngörüyor mu" sorusuna daralır (eleştiri 2026-12-03 K1).
p değeri (sup-p): önceden yazılmış H0 senaryo ızgarasının (aylık öngörü yok; kalıcılık ve ortak rejim yükü değişken) her birinde R
  simülasyonla t* dağılımı; p = max_senaryo (1 + #{t* ≥ t_göz}) / (1 + R). Normal yaklaşım kullanılmaz (NW(6) bu uç α'da kalıcı serilerde
  2–5 kat fazla reddediyor: data/kazanc/f24b_boyut.json).
python scripts/kazanc/f24b_kalibre.py [R]  → kritik değer ve güç tablosu (data/kazanc/f24b_kalibre.json)"""
import sys, json
import numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from f24b_boyut import ar, roll_mean, roll_std, nw_batch

ISI, L = 100, 6
# H0 ızgarası (φ_S, φ_u, λ, hata): önceden sabit; veri görülmeden 3 Aralık 2026'da yazıldı
IZGARA = [(fs, fu, lam, "normal") for fs in (0.5, 0.8, 0.9) for fu in (0.3, 0.7) for lam in (0.0, 0.3, 0.45)] + [(0.9, 0.7, 0.45, "t4")]


def _yenilik(rng, R, T, phi, hata):
    if hata == "normal": return ar(rng, R, T, phi)
    e = rng.standard_t(4, (R, T)) / np.sqrt(2.0); x = np.empty_like(e); x[:, 0] = e[:, 0]; s = np.sqrt(1 - phi ** 2)
    for t in range(1, T): x[:, t] = phi * x[:, t - 1] + s * e[:, t]
    return x


def t_G(z, u, z1, u1):
    """Toplu (R,n) diziler → z eğiminin NW(6) t'si. Gerçek veride R=1 ile çağrılır."""
    one = np.ones_like(z)
    return nw_batch(u, np.stack([one, z, u1, z1], 2), L)[:, 1]


def sim_t(rng, n, phi_S, phi_u, lam, hata="normal", beta=0.0, R=50000, parca=10000):
    out = []
    for i in range(0, R, parca):
        r = min(parca, R - i); T = n + ISI + 1
        g = ar(rng, r, T, 0.97)
        S = np.sqrt(1 - lam ** 2) * _yenilik(rng, r, T, phi_S, hata) + lam * g
        z = (S - roll_mean(S, 24, 1)) / roll_std(S, 60, 1)
        zs = np.nan_to_num((z - np.nanmean(z, 1, keepdims=True)) / np.nanstd(z, 1, keepdims=True))
        u = np.sqrt(max(1 - lam ** 2 - beta ** 2, 0)) * _yenilik(rng, r, T, phi_u, hata) + lam * g + beta * zs
        sl, sl1 = slice(T - n, T), slice(T - n - 1, T - 1)
        out.append(t_G(z[:, sl], u[:, sl], z[:, sl1], u[:, sl1]))
    return np.concatenate(out)


def sup_p(t_goz, n, R=50000, tohum=20261203):
    """Kayıtlı karar kuralı: ızgaradaki en elverişsiz H0 senaryosunun simülasyon p'si."""
    rng = np.random.default_rng(tohum); ps = {}
    for sen in IZGARA:
        t = sim_t(rng, n, *sen, R=R); ps[str(sen)] = (1 + int((t >= t_goz).sum())) / (1 + R)
    return max(ps.values()), ps


if __name__ == "__main__":
    R = int(sys.argv[1]) if len(sys.argv) > 1 else 50000
    n, alfa = 150, 0.000863
    rng = np.random.default_rng(1)
    kq = {}
    for sen in IZGARA:
        t = sim_t(rng, n, *sen, R=R); kq[str(sen)] = float(np.quantile(t, 1 - alfa)); print("H0", sen, round(kq[str(sen)], 2), flush=True)
    c = max(kq.values())
    guc = {}
    for fs, fu, lam in ((0.5, 0.3, 0.0), (0.8, 0.5, 0.0), (0.8, 0.5, 0.3)):
        for b in (0.1, 0.2, 0.3, 0.4):
            t = sim_t(rng, n, fs, fu, lam, beta=b, R=4000); guc[f"φS{fs} φu{fu} λ{lam} β{b}"] = round(float((t > c).mean()), 3)
            print("H1", fs, fu, lam, b, guc[f"φS{fs} φu{fu} λ{lam} β{b}"], flush=True)
    json.dump({"R": R, "n": n, "alfa": alfa, "kritik_t_senaryo": kq, "kritik_t_sup": c, "guc": guc},
              open("data/kazanc/f24b_kalibre.json", "w"), ensure_ascii=False, indent=1)

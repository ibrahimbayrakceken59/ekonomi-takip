"""F24b tasarım simülasyonu: H0 altında boyut (yanlış geçme) ve H1 altında güç — SENTETİK veri, gerçek seri kullanılmaz.
Eleştiri 2026-12-03 K1: F24'ün x=z·(y−r) ortalaması, aylık öngörü yokken ortak yavaş rejim bileşeni ve kalıcılık nedeniyle
nominal α'nın çok üstünde geçebilir. Bu betik aday istatistikleri aynı veri üretim süreçlerinde karşılaştırır.

Veri üretimi (n_eff=150 karar ayı + 64 ay ısınma; z, F24 ile aynı yalnız-geçmiş merkezlemeyle S'den hesaplanır):
  g_t  : ortak rejim, AR(φ_g) birim varyans (φ_g 0,97)
  S_t  : maliyet sinyali = √(1−λ²)·AR(φ_S) + λ·g_t
  u_t  : y−r = √(1−λ²−β²)·AR(φ_u) + λ·g_t + β·zstd(S_t)   (β=0 → H0: aylık öngörü yok)
Adaylar (hepsi tek yönlü, normal yaklaşım, NW(L)):
  A  ort(z·u)                                  — F24'ün mühürlü istatistiği
  B  u ~ 1 + z, z eğimi
  C  u ~ 1 + z + ū, ū = u'nun m−25..m−2 ortalaması (yalnız geçmiş)
  D  u ~ 1 + z + ū + ü_z, ü_z = z'nin son 24 ay ortalaması (z'deki kalan yavaş bileşen)
  E  (u − ū) ~ 1 + z  — u'yu da yalnız geçmişle merkezleyip z'ye bağlamak (eleştirinin 2. önerisi)
  F  (u − ū) ~ 1 + (z − z̄)  — iki taraf da yalnız geçmişle merkezli (yavaş bileşen iki yandan çıkarılır)
  G  u ~ 1 + z + u_{m−1} + z_{m−1}  — gecikmeli kontroller (yavaş bileşenin bir ay önceki değeri)
  H  Δu ~ 1 + Δz  — birinci fark (yavaş ortak bileşen farkta neredeyse sıfır)
python scripts/kazanc/f24b_boyut.py [R]"""
import sys, json
import numpy as np
from scipy.stats import norm

R = 20000
N, ISI = 150, 100
ALFA = 0.000863


def ar(rng, R, T, phi):
    e = rng.standard_normal((R, T)); x = np.empty_like(e); x[:, 0] = e[:, 0]
    s = np.sqrt(1 - phi ** 2)
    for t in range(1, T): x[:, t] = phi * x[:, t - 1] + s * e[:, t]
    return x


def roll_mean(x, w, lag):
    """t anında x[t−lag−w+1 .. t−lag] ortalaması (yalnız geçmiş); yetersizse nan."""
    c = np.concatenate([np.zeros((x.shape[0], 1)), np.cumsum(x, 1)], 1)
    out = np.full_like(x, np.nan)
    for t in range(x.shape[1]):
        hi = t - lag + 1; lo = hi - w
        if lo >= 0: out[:, t] = (c[:, hi] - c[:, lo]) / w
    return out


def roll_std(x, w, lag):
    m1 = roll_mean(x, w, lag); m2 = roll_mean(x ** 2, w, lag)
    return np.sqrt(np.maximum(m2 - m1 ** 2, 1e-12) * w / (w - 1))


def nw_batch(y, X, L):
    """Toplu OLS + NW(L); X: (R,n,k) sabit dahil. Dönüş: son sütun dışındaki… → tüm katsayıların t'si."""
    XtX = np.einsum("rnk,rnj->rkj", X, X); b = np.linalg.solve(XtX, np.einsum("rnk,rn->rk", X, y)[:, :, None])[:, :, 0]
    e = y - np.einsum("rnk,rk->rn", X, b); h = X * e[:, :, None]
    S = np.einsum("rnk,rnj->rkj", h, h)
    for l in range(1, L + 1):
        G = np.einsum("rnk,rnj->rkj", h[:, l:], h[:, :-l]); S += (1 - l / (L + 1)) * (G + np.transpose(G, (0, 2, 1)))
    Xi = np.linalg.inv(XtX); V = Xi @ S @ Xi
    return b / np.sqrt(np.einsum("rkk->rk", V))


def simule(rng, phi_S, phi_u, lam, beta, phi_g=0.97, L=6, R=None):
    R = R or globals()['R']
    L = int(__import__('os').environ.get('F24B_L', L))
    T = N + ISI
    g = ar(rng, R, T, phi_g)
    S = np.sqrt(1 - lam ** 2) * ar(rng, R, T, phi_S) + lam * g
    z = (S - roll_mean(S, 24, 1)) / roll_std(S, 60, 1)
    zs = (z - np.nanmean(z, 1, keepdims=True)) / np.nanstd(z, 1, keepdims=True)
    u = np.sqrt(max(1 - lam ** 2 - beta ** 2, 0)) * ar(rng, R, T, phi_u) + lam * g + beta * np.nan_to_num(zs)
    ub = roll_mean(u, 24, 2)           # m−25..m−2
    zb = roll_mean(np.nan_to_num(z), 24, 1)   # pencere ısınma sonrası tamamen geçerli bölgede
    sl = slice(T - N, T); sl1 = slice(T - N - 1, T - 1)
    u1, z1 = u[:, sl1], z[:, sl1]
    z, u, ub, zb = z[:, sl], u[:, sl], ub[:, sl], zb[:, sl]
    one = np.ones_like(z)
    x = z * u; xc = x - x.mean(1, keepdims=True)
    v = (xc ** 2).mean(1)
    for l in range(1, L + 1): v += 2 * (1 - l / (L + 1)) * (xc[:, l:] * xc[:, :-l]).mean(1)
    tA = x.mean(1) / np.sqrt(v / N)
    tB = nw_batch(u, np.stack([one, z], 2), L)[:, 1]
    tC = nw_batch(u, np.stack([one, z, ub], 2), L)[:, 1]
    tD = nw_batch(u, np.stack([one, z, ub, zb], 2), L)[:, 1]
    tE = nw_batch(u - ub, np.stack([one, z], 2), L)[:, 1]
    tF = nw_batch(u - ub, np.stack([one, z - zb], 2), L)[:, 1]
    tG = nw_batch(u, np.stack([one, z, u1, z1], 2), L)[:, 1]
    tH = nw_batch(u - u1, np.stack([one, z - z1], 2), L)[:, 1]
    zc = norm.ppf(1 - ALFA)
    out = {}
    for ad, t in zip("ABCDEFGH", (tA, tB, tC, tD, tE, tF, tG, tH)):
        out[ad] = {"alfa": round(float((t > zc).mean()), 4), "0.01": round(float((t > norm.ppf(0.99)).mean()), 4),
                   "0.05": round(float((t > norm.ppf(0.95)).mean()), 4)}
    return out


if __name__ == "__main__":
    R = int(sys.argv[1]) if len(sys.argv) > 1 else R
    rng = np.random.default_rng(20261203)
    senaryo = {"H0 bağımsız φS.5 φu0": (0.5, 0.0, 0.0, 0.0), "H0 kalıcı φS.9 φu.7": (0.9, 0.7, 0.0, 0.0),
               "H0 rejim λ.3": (0.8, 0.5, 0.3, 0.0), "H0 rejim λ.45": (0.8, 0.5, 0.45, 0.0),
               "H1 β.2 rejim λ.3": (0.8, 0.5, 0.3, 0.2), "H1 β.3 rejim λ.3": (0.8, 0.5, 0.3, 0.3),
               "H1 β.2 λ0 φS.5 φu.3": (0.5, 0.3, 0.0, 0.2), "H1 β.3 λ0 φS.5 φu.3": (0.5, 0.3, 0.0, 0.3)}
    sonuc = {}
    for ad, p in senaryo.items():
        sonuc[ad] = simule(rng, *p); print(ad, json.dumps(sonuc[ad]), flush=True)
    json.dump({"R": R, "alfa": ALFA, "sonuc": sonuc}, open("data/kazanc/f24b_boyut.json", "w"), ensure_ascii=False, indent=1)

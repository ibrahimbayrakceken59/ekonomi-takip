"""Test motoru denetimi: sentetik verilerle yanlış pozitif, güç ve zamanlama kontrolü."""
import numpy as np, pandas as pd
import evren as e

T = 2500; MAL = 0.0015; RF = 0.10 * 0.825 / 252
idx = pd.bdate_range("2005-01-03", periods=T)
W = e.durağan_agirlik(T, 500, 20, 7)


def motor(f, rf=RF):
    r = f.pct_change().fillna(0).values; G = []; ad = []
    for a, poz in e.kurallar(f):
        poz = np.nan_to_num(poz)
        w = np.concatenate([[0, 0], poz[:-2]]); mal = np.abs(np.diff(np.concatenate([[0, 0], poz[:-1]]))) * MAL
        G.append(w * r + (1 - w) * rf - mal - rf); ad.append(a)
    G = np.nan_to_num(np.vstack(G).T); bh = r - rf
    return G, bh, ad


def yol(mu_fn, seed, sig=0.018):
    rng = np.random.default_rng(seed); eps = rng.normal(0, sig, T); r = np.zeros(T); f = np.empty(T); f[0] = 100
    for t in range(1, T):
        r[t] = mu_fn(t, r, f) + eps[t]; f[t] = f[t - 1] * (1 + r[t])
    return pd.Series(f, index=idx)


sat = []
# 1) Boş hipotez: sürüklenme = mevduat, avantaj yok (10 tohum)
for s in range(10):
    f = yol(lambda t, r, f: RF, 100 + s)
    G, bh, ad = motor(f)
    p_a, red_a, _ = e.spa_stepm(G - bh[:, None], W); p_m, red_m, _ = e.spa_stepm(G, W)
    sat.append(("bos", s, round(p_a, 3), int(red_a.sum()), round(p_m, 3), int(red_m.sum())))
# 2) Güç: 50 günlük ortalamanın üstünde günlük +%0,15, altında −%0,15 sürüklenme
for s in range(5):
    def mu(t, r, f):
        if t < 51: return RF
        return RF + (0.0015 if f[t - 1] > f[t - 51:t - 1].mean() else -0.0015)
    f = yol(mu, 200 + s); G, bh, ad = motor(f)
    p_m, red_m, tt = e.spa_stepm(G, W)
    en = [ad[i] for i in np.argsort(-tt)[:3]]
    sat.append(("guc_sma50", s, None, None, round(p_m, 3), int(red_m.sum()), en))
# 3) Zamanlama: getiri, 1 gün önceki getiriye bağlı (motorun 1 gün gecikmesi bunu YAKALAYAMAMALI)
#    ve 2 gün önceki getiriye bağlı (yakalayabilmeli)
for lag in (1, 2):
    for s in range(3):
        f = yol(lambda t, r, f, L=lag: RF + (0.004 if t > L and r[t - L] > 0 else -0.004), 300 + 10 * lag + s)
        G, bh, ad = motor(f); i = ad.index("roc_n1_e0_ust")
        sat.append((f"zaman_lag{lag}", s, None, None, round(float(G[:, i].mean() * 25200), 2), None))
for x in sat:
    print(x)

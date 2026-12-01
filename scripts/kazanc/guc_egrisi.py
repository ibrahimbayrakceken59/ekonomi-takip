"""HAT 8 güç eğrisi. Gerçek XU100 kural evreninin (2.993 kural, keşif dönemi) korelasyon ve kuyruk yapısı
korunarak sıfır hipotezi kurulur (her kural ortalamadan arındırılır), yollar durağan bootstrap ile yeniden
örneklenir, tek bir kurala bilinen büyüklükte avantaj gömülür. Ölçülen: (a) evren içi StepM bu kuralı buluyor mu,
(b) evren SPA p<0,05, (c) önceden kaydedilmiş TEK hipotez testi p<0,05."""
import json, sys, time
import numpy as np, pandas as pd
import kesif as k, evren as e

db = sys.argv[1]; REP = int(sys.argv[2]) if len(sys.argv) > 2 else 40
p, mev = k.yukle(db); P, R, rf = k.hazirla(p, mev)
f = P["xu100"].dropna(); r = R["xu100"].reindex(f.index).fillna(0).values; rff = rf.reindex(f.index).ffill().values
ad, G = [], []
for a, poz in e.kurallar(f):
    poz = np.nan_to_num(poz); w = np.concatenate([[0, 0], poz[:-2]])
    mal = np.abs(np.diff(np.concatenate([[0, 0], poz[:-1]]))) * 0.0015
    G.append((w * r + (1 - w) * rff - mal - rff).astype(np.float32)); ad.append(a)
G = np.vstack(G).T; m = (f.index >= "2005-01-01") & (f.index <= "2014-12-31") & np.isfinite(rff)
G = np.nan_to_num(G[m])
# sıfır hipotezi: hiçbir kuralın avantajı yok. Ortalama yalnız işlem günlerinden çıkarılır; boş günler tam 0 kalır
# (tüm günlerden çıkarmak, seyrek kurallarda sabit sıfır-dışı değer ve sıfır oynaklık üretip testi bozuyordu).
nz = G != 0; G0 = G.copy(); cnt = np.maximum(nz.sum(0), 1)
G0 -= np.where(nz, G.sum(0) / cnt, 0).astype(np.float32)
G0 = G0[:, nz.sum(0) >= 20]; ad = [a for a, ok in zip(ad, nz.sum(0) >= 20) if ok]
J = ad.index("sma_10_200_b0"); sdj = G0[:, J].std()
rng = np.random.default_rng(20261201)
W = {}
def agirlik(T):
    if T not in W: W[T] = e.durağan_agirlik(T, 300, 20, 11)
    return W[T]

def desen(T, ad_):
    if ad_ == "istikrarli": return np.ones(T)
    if ad_ == "seyrek":
        v = np.zeros(T); v[rng.choice(T, max(1, T // 20), replace=False)] = 20.0; return v
    if ad_ == "kosullu":  # yalnız ~%30 zamanı kapsayan rejim blokları
        v = np.zeros(T); s = 0
        while s < T:
            L = rng.integers(60, 250)
            if rng.random() < 0.3: v[s:s + L] = 1.0
            s += L
        return v / max(v.mean(), 1e-9)
    if ad_ == "zayiflayan": return np.linspace(2, 0, T)
    raise ValueError

sonuc = []
t0 = time.time()
for T in (1260, 2511):
    Wt = agirlik(T)
    for sen in ("istikrarli", "seyrek", "kosullu", "zayiflayan"):
        for sh in (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
            bul = spa = tek = 0
            for _ in range(REP):
                # durağan bootstrap ile yeni yol (satırlar), korelasyon ve kalın kuyruk korunur
                idx = np.empty(T, np.int64); i = rng.integers(len(G0))
                for t in range(T):
                    i = rng.integers(len(G0)) if (t == 0 or rng.random() < 0.05) else (i + 1) % len(G0); idx[t] = i
                D = G0[idx].copy()
                D[:, J] += (sh * sdj / np.sqrt(252) * desen(T, sen)).astype(np.float32)
                p_spa, red, _ = e.spa_stepm(D, Wt)
                bul += bool(red[J]); spa += p_spa < 0.05
                x = D[:, J]; mb = Wt @ (x - x.mean()); tek += (mb >= x.mean()).mean() < 0.05
            sonuc.append({"T_yil": round(T / 252), "senaryo": sen, "sharpe": sh, "stepm_buldu": bul / REP, "spa_p<.05": spa / REP, "tek_hipotez": tek / REP})
            print(sonuc[-1], f"{time.time()-t0:.0f}s", flush=True)
# bağımsız kurallar: aynı oynaklıkta birbirinden bağımsız 2.993 kural (10 yıl, istikrarlı)
T = 2511; Wt = agirlik(T); sd = G0.std(0)
for sh in (0.5, 1.0, 1.5, 2.0):
    bul = 0
    for _ in range(REP // 2):
        D = (rng.standard_normal((T, len(sd))).astype(np.float32) * sd)
        D[:, J] += sh * sdj / np.sqrt(252)
        bul += bool(e.spa_stepm(D, Wt)[1][J])
    sonuc.append({"T_yil": 10, "senaryo": "bagimsiz_kurallar", "sharpe": sh, "stepm_buldu": bul / (REP // 2)}); print(sonuc[-1], flush=True)
json.dump(sonuc, open("/tmp/guc_egrisi.json", "w"), ensure_ascii=False, indent=0)

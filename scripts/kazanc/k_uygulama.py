"""K-BOYUT-1 ek (keşif): UYGULANABİLİR ÇIKIŞ. Orijinal trend çıkışı her 4 s mumda 3×ATR(o anki) chandelier stop günceller → elle uygulanamaz.
Varyant: girişte borsaya verilebilen emirler — STOP_MARKET (2×ATR, değişmez) + TRAILING_STOP_MARKET (geri çekilme oranı = 3×ATR_giriş/E,
%0,1–%10 aralığına kırpılır; borsa sınırı). Tepe fiyattan oran kadar geri çekilince çıkar. Sinyaller, rejim modeli, maliyetler, portföy aynı.
Ayrıca orijinal çıkışla aynı motor. Çıktı: /tmp/uygulama/rapor.txt"""
import os, numpy as np, pandas as pd
OUT = "/tmp/uygulama"; os.makedirs(OUT, exist_ok=True)
b = open("/home/claude/repo/scripts/kazanc/k_boyut.py").read(); b = b[:b.index("KURAL = [")]
r1b = open("/home/claude/repo/scripts/kazanc/k_rejim_1b.py").read()
eski = "uc = max(uc, h[k]); st = max(st, uc - 3.0 * at[k])"; yeni = "uc = max(uc, h[k]); st = max(st, uc * (1 - min(0.10, max(0.001, 3.0 * at[i] / e))))"
eski2 = "uc = min(uc, l[k]); st = min(st, uc + 3.0 * at[k])"; yeni2 = "uc = min(uc, l[k]); st = min(st, uc * (1 + min(0.10, max(0.001, 3.0 * at[i] / e))))"
assert eski in r1b and eski2 in r1b
SON_ = {}
for ad, kaynak in (("orijinal (ATR chandelier, 4 s güncelleme)", r1b), ("uygulanabilir (borsa trailing stop, girişte sabit oran)", r1b.replace(eski, yeni).replace(eski2, yeni2))):
    bb = b.replace('src = open("/home/claude/repo/scripts/kazanc/k_rejim_1b.py").read()', "src = KAYNAK").replace('OUT = "/tmp/boyut"', 'OUT = "/tmp/uygulama"')
    g = {"__name__": "uyg", "KAYNAK": kaynak}; exec(compile(bb, "k_boyut", "exec"), g)
    sat = [f"{ad}: sinyal {len(g['X']):,}"]
    for kad, kf in (("sabit 1×", g["k_sabit"](1.0)), ("oynaklık %30 üst 1.4×", g["k_oyn"](0.30, 1.4))):
        for m in (1.0, 1.5, 2.0):
            son, A, E = g["portfoy_k"](g["X"], kf, m); e = E.kap; yil = (e.index[-1] - e.index[0]).days / 365.25
            yg = e.resample("YE").last(); yg = yg / np.r_[1000.0, yg.values[:-1]] - 1
            sat.append(f"  {kad}, maliyet ×{m}: {e.iloc[-1]:,.0f} $ (yıllık %{((e.iloc[-1]/1000)**(1/yil)-1)*100:+.1f}), düşüş %{g['dd'](e)*100:.0f}, işlem {len(A):,}, "
                       f"isabet %{(A.net>0).mean()*100:.0f}, ort. süre {((A.tc-A.tg)/3600).median():.0f} s; yıllar " + " ".join(f"{i.year}:{v*100:+.0f}%" for i, v in yg.items()))
    X_ = g["X"]; sat.append(f"  sinyal düzeyi ort R {X_.R.mean():+.3f}, ort net %{X_.net.mean()*100:+.3f}")
    print("\n".join(sat), flush=True); SON_[ad] = sat
open(f"{OUT}/rapor.txt", "w").write(__doc__ + "\n\n" + "\n".join(sum(SON_.values(), [])))

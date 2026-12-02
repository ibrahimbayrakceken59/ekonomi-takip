"""F13 satış kuralı gerçekleştirilebilirlik duyarlılığı (GPT VIII; F13 sicil kaydı değişmez). Kurallar veriye bakmadan:
R0  ilk gün kapanışı (ilk gün getirisi, ayrı raporlanır)
R1  orijinal: tavan olmayan ilk günün kapanışı (aynı gün kapanışta satılabildiği varsayımı)
R1b ertesi işlem günü kapanışı; o gün taban kilidiyse (≤ −%9,5) taban bitene kadar beklenir
R5 / R10  sabit 5. / 10. işlem günü kapanışı (tavanda olsa bile)
python f13_cikis.py tablo.csv fiyat.csv"""
import sys, json
import numpy as np, pandas as pd
MAL = 0.004
T = pd.read_csv(sys.argv[1]); F = pd.read_csv(sys.argv[2], parse_dates=["tarih"])
T = T[T.dagitim.fillna("").str.contains("Eşit", case=False) & T.kisi_tl.notna() & T.kod.notna()].copy()
out = []
for _, r in T.iterrows():
    f = F[(F.kod == r.kod) & (F.tarih >= pd.Timestamp(r.ilk_islem))].dropna(subset=["kapanis"]).sort_values("tarih")
    if len(f) < 2: continue
    k = f.kapanis.values; onceki = np.concatenate([[r.fiyat], k[:-1]]); d = k / onceki - 1
    tavan = d >= 0.095; taban = d <= -0.095
    j = next((i for i, t in enumerate(tavan[:30]) if not t), min(29, len(k) - 1))
    jb = j + 1
    while jb < len(k) - 1 and taban[jb]: jb += 1
    out.append({"kod": r.kod, "ilk_islem": str(r.ilk_islem)[:10], "R0": k[0] / r.fiyat - 1 - MAL, "R1": k[j] / r.fiyat - 1 - MAL,
                "R1b": k[min(jb, len(k) - 1)] / r.fiyat - 1 - MAL, "R5": k[4] / r.fiyat - 1 - MAL if len(k) > 4 else np.nan, "R10": k[9] / r.fiyat - 1 - MAL if len(k) > 9 else np.nan,
                "taban_bekleme": int(jb - j - 1), "tavan_gun": j})
D = pd.DataFrame(out); D = D[(D.ilk_islem >= "2023-01-01") & (D.ilk_islem <= "2026-11-30")]
rap = {"n": len(D)}
for c in ("R0", "R1", "R1b", "R5", "R10"):
    rap[c] = {"n": int(D[c].notna().sum()), "ort_%": round(D[c].mean() * 100, 1), "medyan_%": round(D[c].median() * 100, 1), "zararli_%": round((D[c].dropna() < 0).mean() * 100, 1)}
rap["R1b_taban_kilidine_takilan_arz"] = int((D.taban_bekleme > 0).sum())
rap["R1_eksi_R1b_ort_puan"] = round((D.R1 - D.R1b).mean() * 100, 2)
print(json.dumps(rap, ensure_ascii=False, indent=0)); json.dump(rap, open("data/kazanc/f13_cikis.json", "w"), ensure_ascii=False, indent=1)

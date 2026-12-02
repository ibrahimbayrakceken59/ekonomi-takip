"""Nakit yönetimi: mevduat (≤6 ay) ile para piyasası fonu arasındaki STOPAJ farkının değeri (bireysel yatırımcı).
Brüt getiri her iki araçta aynı kabul edilir (EVDS TP.TRY.MT01 mevduat faizi); yalnız vergi kaması ölçülür.
Stopaj tarihçesi kaynakları: docs/on_kayit_kazanc_2026_12.md (Nakit bölümü)."""
import sqlite3, sys
import pandas as pd
MEV = [("2006-01-01", 0.15), ("2020-09-30", 0.05), ("2024-05-01", 0.075), ("2024-11-01", 0.10), ("2025-02-01", 0.15), ("2025-07-09", 0.175)]
PPF = [("2006-01-01", 0.10), ("2020-12-23", 0.00), ("2024-05-01", 0.075), ("2024-11-01", 0.10), ("2025-02-01", 0.15), ("2025-07-09", 0.175)]
def seri(t, idx):
    s = pd.Series({pd.Timestamp(a): b for a, b in t}).reindex(idx.union(pd.DatetimeIndex([pd.Timestamp(a) for a, _ in t]))).sort_index().ffill()
    return s.reindex(idx)
if __name__ == "__main__":
    c = sqlite3.connect(sys.argv[1])
    r = pd.read_sql("select tarih,deger from gozlem where seri='v245'", c, parse_dates=["tarih"]).groupby("tarih").deger.last()
    idx = pd.date_range("2015-01-01", "2026-11-30", freq="D"); brut = r.reindex(idx.union(r.index)).ffill().reindex(idx) / 100
    kama = brut * (seri(MEV, idx) - seri(PPF, idx))  # pozitif: fon avantajlı (yıllık oran farkı)
    y = pd.DataFrame({"brut_%": brut.resample("YE").mean() * 100, "fon_avantaji_puan": kama.resample("YE").mean() * 100})
    for t in (100_000, 1_000_000, 10_000_000):
        y[f"{t:,} TL için yıllık TL"] = (kama.resample("YE").mean() * t).round(-1)
    y.index = y.index.year
    print(y.round(2).to_string())

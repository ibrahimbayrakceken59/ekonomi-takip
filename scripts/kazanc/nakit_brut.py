"""Nakit: para piyasası fonu vekili (TLREF, günlük bileşik, − yönetim ücreti) ile 1 aya kadar vadeli mevduat (aylık bileşik),
her ikisi kendi stopajıyla. python nakit_brut.py /tmp/nakit"""
import sys, pandas as pd, numpy as np
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from nakit_stopaj import MEV, PPF, seri
D = sys.argv[1]; UCRET = 0.010  # varsayım: yıllık %1,0 toplam gider (para piyasası fonu)
def oku(k): s = pd.read_csv(f"{D}/{k}.csv", index_col=0, parse_dates=True).iloc[:, 0]; return s
idx = pd.date_range("2019-03-01", "2026-11-30", freq="D")
tl = oku("TP.BISTTLREF.ORAN").reindex(idx.union(oku("TP.BISTTLREF.ORAN").index)).ffill().reindex(idx) / 100
mv = oku("TP.TRY.MT01").reindex(idx.union(oku("TP.TRY.MT01").index)).ffill().reindex(idx) / 100
fon_brut = (1 + tl / 365) ** 365 - 1 - UCRET; mev_brut = (1 + mv / 12) ** 12 - 1
fon_net = fon_brut * (1 - seri(PPF, idx)); mev_net = mev_brut * (1 - seri(MEV, idx))
y = pd.DataFrame({"TLREF_%": tl.resample("YE").mean() * 100, "mevduat_1ay_%": mv.resample("YE").mean() * 100,
                  "fon_net_%": fon_net.resample("YE").mean() * 100, "mevduat_net_%": mev_net.resample("YE").mean() * 100})
y["fon_eksi_mevduat_puan"] = y.fon_net_ - y.mevduat_net_ if False else y["fon_net_%"] - y["mevduat_net_%"]
y["1M_TL_icin_fark"] = (y.fon_eksi_mevduat_puan / 100 * 1e6).round(-2)
y.index = y.index.year
print(y.round(2).to_string())
son = idx[-1]; print("Kasım 2026 son:", {"TLREF": round(tl[son] * 100, 2), "mevduat_1ay": round(mv[son] * 100, 2),
      "fon_net": round(fon_net[son] * 100, 2), "mevduat_net": round(mev_net[son] * 100, 2)})
be = (fon_brut + UCRET) * (1 - seri(PPF, idx)) - mev_net
print("Başa baş ücret (fon=mevduat) Kasım 2026 ≈ %", round(be[son] / (1 - seri(PPF, idx)[son]) * 100, 2))

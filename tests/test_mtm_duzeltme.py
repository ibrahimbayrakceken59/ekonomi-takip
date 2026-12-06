import sys
import numpy as np
import pandas as pd

sys.path.insert(0, "scripts/kazanc")
from mtm_duzeltme import mtm_cift_sayimsiz, haftalik_log_getiri  # noqa: E402

H = 3600
SAAT = np.arange(0, 12 * H, H)
TI = np.arange(0, 12 * H, H)                     # mum açılışları
CC = np.array([100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 110, 111], float)
CL = {"X": (TI, CC)}


def _eski(A, E, yon_mal):
    """Dondurulmuş 1b motorunun MTM döngüsünün kopyası (karşılaştırma için)."""
    gercek = np.zeros(len(SAAT)); acikd = np.zeros(len(SAAT))
    for r in A.itertuples():
        ti, cc = CL[r.sembol]
        gercek[np.searchsorted(SAAT, r.tc):] += r.nom * r.net
        a, b = np.searchsorted(ti, r.tg), np.searchsorted(ti, r.tc)
        u = r.nom * (r.yon * (cc[a:b] / E[r.j] - 1) - yon_mal)
        k = np.searchsorted(SAAT, ti[a:b] + H); m = k < len(SAAT)
        np.add.at(acikd, k[m], u[m])
    return 1000 + gercek + acikd


def test_saat_basi_cikis_cift_sayim_yok():
    # giriş 1. saat açılışı (E=101), çıkış 5. saat başı; net %3
    A = pd.DataFrame([dict(j=0, tg=1 * H, tc=5 * H, sembol="X", yon=1, nom=500.0, net=0.03)])
    e = mtm_cift_sayimsiz(A, {0: 101.0}, CL, SAAT, yon_mal=0.0).to_numpy()
    assert np.isclose(e[5], 1000 + 15.0)                       # yalnız gerçekleşen
    assert np.isclose(e[4], 1000 + 500 * (103 / 101 - 1))      # 3. mumun kapanışıyla açık işaretleme
    assert np.isclose(e[1], 1000)                              # girişte açık değer yok
    eski = _eski(A, {0: 101.0}, 0.0)
    assert np.isclose(eski[5], e[5] + 500 * (104 / 101 - 1))   # eski motor çıkış diliminde çift sayıyordu
    assert np.allclose(np.delete(eski, 5), np.delete(e, 5))    # diğer dilimler aynı


def test_saat_ici_cikis():
    # çıkış 5,5. saatte (stop): çıkışı içeren 5. mumun işaretlemesi (6. dilim) atılır; gerçekleşen 6. dilimden
    A = pd.DataFrame([dict(j=0, tg=1 * H, tc=5 * H + 1800, sembol="X", yon=-1, nom=200.0, net=-0.02)])
    e = mtm_cift_sayimsiz(A, {0: 101.0}, CL, SAAT, yon_mal=0.001).to_numpy()
    assert np.isclose(e[6], 1000 - 4.0)
    assert np.isclose(e[5], 1000 + 200 * (-(104 / 101 - 1) - 0.001))


def test_haftalik_log_getiri():
    idx = pd.date_range("2026-12-07", periods=24 * 14, freq="h")
    e = pd.Series(1000.0, index=idx); e[idx >= pd.Timestamp("2026-12-14")] = 1100.0
    g = haftalik_log_getiri(e, pd.Timestamp("2026-12-07"), pd.Timestamp("2026-12-20 23:00"))
    assert len(g) == 2 and np.isclose(g.iloc[0], 0.0) and np.isclose(g.iloc[1], np.log(1.1))

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import pandas as pd
import hiz3 as H

M = 60_000


def test_gecen_hacim_esit_sayilmaz():
    isl = [(1, 101.0, 5), (2, 101.01, 3), (3, 102, 2), (4, 100, 9)]
    V, ilk, son = H.gecen_hacim(isl, 101.0)
    assert V == 5 and ilk == 2 and son == 3


def test_aday_yalniz_yapici_ve_onceki_endeks():
    ix = {0: (100, 100, 100, 100, 0), M: (100, 100, 100, 100, 0), 2 * M: (100, 100, 100, 100, 0)}
    sw = {0: (100, 100, 100, 100, 0), M: (100, 101.5, 100, 101.2, 0), 2 * M: (101.2, 101.6, 101, 101, 0)}
    ad = H.adaylar(sw, ix, M, 3 * M, 0.01, 0.1)
    # dakika 1: L=101.0, önceki kapanış 100 < L → konur, yüksek 101.5 > L; dakika 2: önceki kapanış 101.2 ≥ L → konmaz
    assert [a[0] for a in ad] == [M] and ad[0][1] == 101.0 and ad[0][3]


def _olay(coin, t, dolum, cikis, V=1e9, L=100.0, perp_c=99.0, spot_g=100.0, spot_c=100.0):
    return dict(pencere=0, theta=0.01, coin=coin, t=t, L=L, ctVal=1.0, lot=0.001, minSz=0.001, V=V, senaryo="temel",
                dolum_ts=dolum, d=60, korumasiz=False, cikis_ts=cikis, perp_cikis=perp_c, spot_cikis=spot_c, fon=0.0,
                neden="prim", koruma=spot_g, koruma_sig=spot_g, spot_dk_hacim=1e12, spot_isl_tam=True)


def _sira(coins):
    return pd.DataFrame([dict(pencere=0, theta=0.01, coin=c, sayi=10 - i, maxprim=0.02, korunabilir=True, spot_med=1e9)
                         for i, c in enumerate(coins)])


def test_sermaye_tekrar_kullanilmaz_ve_slot():
    coins = [f"C{i}" for i in range(25)]
    olay = pd.DataFrame([_olay(c, M, M + i, 10 * M) for i, c in enumerate(coins)])
    o, isl = H.simule(olay, _sira(coins), [0], 0.01, "temel", 60)
    assert o["n"] == 20                                   # 20 slot; ilk 20 sıradaki coin
    assert 0 <= 20 * 1000 / 24 - sum(x["N"] for x in isl) <= 20 * 0.1  # her biri q = 1000/24, lot aşağı yuvarlanır


def test_ayni_coin_pozisyon_kapanmadan_yeni_islem_yok():
    olay = pd.DataFrame([_olay("A", M, M, 5 * M), _olay("A", 3 * M, 3 * M, 8 * M), _olay("A", 6 * M, 6 * M, 9 * M)])
    o, isl = H.simule(olay, _sira(["A"]), [0], 0.01, "temel", 60)
    assert [x["dolum_ts"] for x in isl] == [M, 6 * M]


def test_kotumser_kismi_dolum_ve_pnl():
    olay = pd.DataFrame([dict(_olay("A", M, M, 5 * M, V=0.4), senaryo="kotumser")])
    o, isl = H.simule(olay, _sira(["A"]), [0], 0.01, "kotumser", 60)
    assert o["n"] == 1 and isl[0]["kismi"] and abs(isl[0]["N"] - 0.1 * 100) < 1e-9
    r = olay.iloc[0].to_dict(); pnl, N = H.islem_pnl(r, 1.0, False)
    beklenen = 1.0 + 0 - (100 * 0.0002 + 99 * 0.0005 + 200 * 0.001)
    assert abs(pnl - beklenen) < 1e-9

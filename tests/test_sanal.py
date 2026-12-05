import numpy as np
from sanal import motor as M


def test_defter_yuru_agirlikli():
    v, d = M.defter_yuru([(100, 1), (101, 1)], 150)  # 1 @100 + 0.495 @101
    assert abs(v - 150 / (1 + 50 / 101)) < 1e-9 and d == 1.0
    v, d = M.defter_yuru([(100, 0.5)], 100)
    assert v == 100 and abs(d - 0.5) < 1e-12


def test_stop_tara_bosluk_ve_temas():
    dk = [(0, 100, 101, 99.5, 100), (60, 100, 100, 97, 98), (120, 95, 96, 94, 95)]
    assert M.stop_tara(98, 1, dk) == (60, 98, False, 97)
    assert M.stop_tara(96, 1, dk) == (120, 95, True, 94)       # boşluk: stoptan garantili dolum YOK
    assert M.stop_tara(102, -1, [(0, 100, 101, 99, 100), (60, 103, 104, 102, 103)]) == (60, 103, True, 104)
    assert M.stop_tara(90, 1, dk) is None
    # eksik dakika sonrası açılış stopun ötesindeyse boşluk sayılır
    assert M.stop_tara(99, 1, [(0, 100, 100.5, 99.5, 100), (300, 98, 99, 97.5, 98)])[2] is True


def test_kapsama_ve_etki():
    dk = [(t, 1, 1, 1, 1) for t in range(0, 3600, 60) if t not in (600, 1200)]
    assert abs(M.kapsama(dk, 0, 3600) - 58 / 60) < 1e-12
    g = [(300, 1.0), (1000, 2.0), (3000, 3.0), (10000, 6.0)]
    assert M.etki_tahmini(g, 1000) == 2.0 and M.etki_tahmini(g, 100) == 1.0 and M.etki_tahmini(g, 50000) == 6.0
    assert 2.0 < M.etki_tahmini(g, 2000) < 3.0


def test_kume_se_esit_olmayan_haftalar():
    import pandas as pd
    rng = np.random.default_rng(1)
    R = rng.normal(0.1, 1, 57); g = np.r_[np.zeros(30), np.ones(2), np.full(10, 2), np.full(15, 3)]
    # bağımsız referans: OLS sabit terim, küme-sağlam (CR1, statsmodels'in küçük örneklem düzeltmesiyle karşılaştırılabilir biçimde elle)
    e = R - R.mean(); G = 4; n = len(R)
    ref = np.sqrt(G / (G - 1) * sum(e[g == k].sum() ** 2 for k in range(4))) / n
    assert abs(M.kume_se(R, g) - ref) < 1e-12
    # eski (hatalı) formül farklı sonuç verir: haftalık toplamların varyansı
    ws = pd.Series(R).groupby(g).sum(); eski = np.sqrt(ws.var() * len(ws)) / n
    assert abs(eski - ref) > 1e-3
    # tek gözlemli kümelerde bağımsız se'ye yakın
    R2 = rng.normal(0, 1, 400); assert abs(M.kume_se(R2, np.arange(400)) / (R2.std(ddof=1) / 20) - 1) < 0.01


def test_iz_guncelle_yalniz_lehte():
    uc, st = M.iz_guncelle(100, 95, 1, 110, 99, 2)
    assert (uc, st) == (110, 104)
    uc, st = M.iz_guncelle(uc, st, 1, 105, 100, 5)   # uç 110 kalır, 110−15=95 < 104 → stop düşmez
    assert (uc, st) == (110, 104)
    uc, st = M.iz_guncelle(100, 105, -1, 101, 90, 2)
    assert (uc, st) == (90, 96)


def test_portfoy_kabul_kurallari():
    acik = [{"sembol": "BTC", "yon": 1, "risk": 20, "nominal": 500}]
    assert M.portfoy_kabul(acik, "BTC", -1, 10, 100, 1000) == (False, "sembolde_acik_pozisyon")
    assert M.portfoy_kabul(acik, "ETH", 1, 10.0001, 100, 1000)[1] == "yon_riski"
    assert M.portfoy_kabul(acik, "ETH", -1, 10, 100, 1000) == (True, "alindi")
    assert M.portfoy_kabul(acik, "ETH", -1, 10, 2600, 1000)[1] == "nominal"


def test_miktar_ve_net():
    assert M.miktar_yuvarla(0.01234, 0.001, 0.001) == 0.012
    assert M.miktar_yuvarla(0.0009, 0.001, 0.001) == 0.0
    assert abs(M.net_getiri(1, 100, 110, 0.0005, 0.001) - (0.10 - 0.001 - 0.001)) < 1e-12
    assert abs(M.net_getiri(-1, 100, 90, 0.0005, 0.001) - (0.10 - 0.001 + 0.001)) < 1e-12


def test_isaret_v3_ile_ayni():
    import ast, pandas as pd
    kaynak = open("scripts/kripto_uyari_v3.py").read(); agac = ast.parse(kaynak)
    fn = {n.name: ast.get_source_segment(kaynak, n) for n in agac.body if isinstance(n, ast.FunctionDef) and n.name in ("isaret", "ema")}
    g = {"np": np, "pd": pd}; exec(fn["ema"], g); exec(fn["isaret"], g)
    rng = np.random.default_rng(5)
    for _ in range(300):
        c = 100 * np.exp(np.cumsum(rng.normal(0, 0.02, 130))); h = c * (1 + rng.uniform(0, 0.02, 130)); l = c * (1 - rng.uniform(0, 0.02, 130))
        assert M.isaret(c, h, l) == g["isaret"](pd.DataFrame({"c": c, "h": h, "l": l}))


def test_backtest_cikis_sim_tek_ile_ayni():
    import re, numpy as np
    kaynak = open("scripts/kazanc/k_rejim_1b.py").read()
    fn = kaynak[kaynak.index("def sim_tek"):kaynak.index("def fon(")]
    g = {"np": np}; exec(fn, g)
    rng = np.random.default_rng(9)
    for _ in range(200):
        n = 80; c = 100 * np.exp(np.cumsum(rng.normal(0, 0.03, n))); o = np.r_[100, c[:-1]] * (1 + rng.normal(0, 0.003, n))
        h = np.maximum(o, c) * (1 + rng.uniform(0, 0.02, n)); l = np.minimum(o, c) * (1 - rng.uniform(0, 0.02, n)); at = np.full(n, 2.0) + rng.uniform(0, 1, n)
        yon = int(rng.choice([1, -1])); i = 5
        ci, E, X, D, ND = g["sim_tek"](o, h, l, c, at, np.array([i]), np.array([yon]), 1, 0.0, 1, 0, np.zeros(n, bool), np.zeros(n, bool), np.zeros(1))
        if ci[0] < 0: continue
        e = o[i + 1]; z = M.backtest_cikis(yon, e, e - yon * 2 * at[i], [(k, o[k], h[k], l[k], c[k]) for k in range(i + 1, n)], at[i + 1:])
        assert z is not None and z[0] == ci[0] and abs(z[1] - X[0]) < 1e-9


def test_posterior():
    m, sd, p = M.posterior(0.0, 1e6, 0.044, 0.087)
    assert abs(m - 0.044) < 1e-6 and abs(p - 0.6935) < 0.01


def test_onsel_duyarlilik():
    d = M.onsel_duyarlilik(0.0, 0.17)
    assert d[("duz", None)] == 0.5 and d[(0.0, 0.087)] == 0.5 and d[(0.087, 0.05)] > d[(0.087, 0.20)] > 0.5


def _dk(t0, fiyatlar):
    """fiyatlar: [(o,h,l,c)] t0'dan dakikalık"""
    return [(t0 + 60 * i, *p) for i, p in enumerate(fiyatlar)]


def test_giris_dakikasi_stop_tetiklemez():
    tb = 14400 * 100; gt = tb + 600 + 30        # giriş 10. dakikanın 30. saniyesi
    dk = _dk(tb, [(100, 100.5, 99.5, 100)] * 10 + [(100, 100.2, 90.0, 100)] + [(100, 100.3, 99.8, 100)] * 50)  # 10. dk (giriş dakikası) dibi 90
    z = M.pozisyon_adim(1, gt, 95.0, 100.0, tb, gt // 60 * 60, [], [], dk, tb + 3600)
    assert z["cikis"] is None and z["tamam"]              # giriş dakikasının 90'lık dibi (işlem öncesi olabilir) tetiklemedi
    dk2 = dk[:12] + [(tb + 720, 100, 100, 94.0, 95)] + dk[13:]
    z = M.pozisyon_adim(1, gt, 95.0, 100.0, tb, gt // 60 * 60, [], [], dk2, tb + 3600)
    assert z["cikis"][0] == tb + 720 and z["cikis"][1] == 95.0    # giriş sonrası dakika tetikler


def test_kismen_taranmis_giris_mumu_iz_suren():
    tb = 14400 * 100; gt = tb + 60 * 5
    # giriş sonrası ilk 100 dakikada tepe 110 (önceki çalışmada tarandı), sonraki dakikalarda en fazla 104
    dk = _dk(tb, [(100, 100, 100, 100)] * 6 + [(105, 110, 104, 106)] + [(103, 104, 102, 103)] * 233)
    m4 = [(tb, 100, 110, 99, 103)]; atr = [2.0]
    onceki = tb + 60 * 120                                  # önceki çalışma 120. dakikaya kadar taradı
    z = M.pozisyon_adim(1, gt, 90.0, 100.0, tb, onceki, m4, atr, dk, tb + 14400 + 600)
    assert z["uc"] == 110 and z["stop"] == 104 and z["son4"] == tb + 14400   # taranmış kısmın tepesi de iz süren hesaba girdi
    # giriş öncesi dakikalardaki tepe (120) iz süren hesaba GİRMEZ
    dk3 = _dk(tb, [(100, 120, 100, 100)] * 5 + [(100, 100, 100, 100)] + [(103, 104, 102, 103)] * 234)
    z = M.pozisyon_adim(1, gt, 90.0, 100.0, tb, gt // 60 * 60, [(tb, 100, 120, 99, 103)], atr, dk3, tb + 14400 + 600)
    assert z["uc"] == 104 and z["stop"] == 98


def test_kismen_taranmis_normal_mum_tum_mum_ucunu_kullanir_ve_tekrar_taramaz():
    tb0 = 14400 * 100; gt = tb0 + 60; tb = tb0 + 14400
    dk = _dk(tb0, [(100, 101, 99, 100)] * 480)
    dk[240 + 10] = (tb + 600, 100, 100, 93.0, 100)          # 2. mumun 10. dakikasında 93 (önceki çalışmada tarandı; stop 92 iken tetiklenmedi)
    m4 = [(tb0, 100, 101, 99, 100), (tb, 100, 101, 93, 100)]; atr = [2.0, 2.0]
    z = M.pozisyon_adim(1, gt, 92.0, 100.0, tb, tb + 60 * 120, m4, atr, dk, tb + 14400 + 300)
    assert z["cikis"] is None and z["uc"] == 101 and z["stop"] == 95.0 and z["son4"] == tb + 14400


def test_eksik_dakika_bekler_ve_olusan_mum_bitisik():
    tb = 14400 * 100; gt = tb + 60
    dk = [x for x in _dk(tb, [(100, 101, 99, 100)] * 240) if not (tb + 3000 <= x[0] < tb + 4200)]  # 20 dk eksik (%8)
    z = M.pozisyon_adim(1, gt, 90.0, 100.0, tb, gt // 60 * 60, [(tb, 100, 101, 99, 100)], [2.0], dk, tb + 14400 + 600)
    assert not z["tamam"] and z["son4"] == tb and z["stop"] == 90.0      # mum işlenmedi, iz süren güncellenmedi
    z = M.pozisyon_adim(1, gt, 90.0, 100.0, tb, gt // 60 * 60, [(tb, 100, 101, 99, 100)], [2.0], dk, tb + 14400 + 90000)
    assert z["tamam"] and z["yedek"] and z["son4"] == tb + 14400           # 24 s sonra 4 s yedek
    olusan = [x for x in _dk(tb, [(100, 101, 99, 100)] * 30) if x[0] != tb + 600]
    z = M.pozisyon_adim(1, gt, 90.0, 100.0, tb, gt // 60 * 60, [], [], olusan, tb + 1800)
    assert z["bas"] == tb + 600                                            # eksik dakikada durdu, sonrası atlanmadı


def test_eksik_dakikadaki_stop_kacmaz():
    tb0 = 14400 * 100; gt = tb0 + 60; tb = tb0 + 14400
    dk = _dk(tb0, [(100, 101, 99, 100)] * 480)
    dk = [x for x in dk if x[0] != tb + 1200]               # 2. mumda 1 dakika eksik (kapsama %99,6) — fiyat o dakikada stopa (95) inmiş
    m4 = [(tb0, 100, 101, 99, 100), (tb, 100, 101, 94.0, 100)]; atr = [2.0, 2.0]
    z = M.pozisyon_adim(1, gt, 95.0, 100.0, tb, tb, m4, atr, dk, tb + 14400 + 300)
    assert z["cikis"] is not None and z["cikis"][0] == tb + 1200 and z["cikis"][1] == 95.0 and z["cikis"][3] == 94.0
    assert z["eksik_tetik"]


def test_giris_mumunda_yedek_cikis_girisi_gecmez():
    tb = 14400 * 100; gt = tb + 3600                        # giriş mumun 60. dakikasında
    dk = [x for x in _dk(tb, [(100, 101, 99, 100)] * 240) if x[0] < tb + 3700]   # giriş sonrası dakikaların çoğu eksik
    m4 = [(tb, 100, 101, 90.0, 100)]                         # mum dibi 90 (girişten önce mi sonra mı bilinmiyor)
    z = M.pozisyon_adim(1, gt, 95.0, 100.0, tb, gt // 60 * 60, m4, [2.0], dk, tb + 14400 + 90000)
    assert z["cikis"] is not None and z["cikis"][0] >= gt // 60 * 60 + 60 and z["yedek"]

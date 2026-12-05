"""Değerlendirme betiğinin karar mantığı: sahte defterle (ağ yok; arşiv indirmesi taklit)."""
import json, os, sys, types, importlib.util, numpy as np, pandas as pd


def _calistir(tmp_path, fon_bekliyor=0, mtm_nan=False, n=100, R=0.3, monkey=None, arsiv_var=True, zorla=True, yeni=True):
    d = tmp_path / "s"; d.mkdir(exist_ok=True); t0 = 1_790_000_000
    rows = []
    for i in range(n):
        g = t0 + i * 20000
        rows.append(dict(durum="kapandi", sembol="BTC", aday="D20-4s-A-TR", yon=1, sinyal_ts=g // 14400 * 14400, giris_ts=g, cikis_ts=g + 30000, giris=100.0,
                         cikis=101.0, cikis_temel=101.0, cikis_etki_bp=1.0, giris_etki_bp=1.0, stop_son=101.0, R=R + (0.5 if i % 2 else -0.5),
                         R_kotumser=R - 0.6, stop_pct=0.05, cikis_tip="stop", fon_durum="bekliyor" if i < fon_bekliyor else "tamam", maliyet_usd=0.2, risk_usd=10.0))
    pd.DataFrame(rows).to_csv(d / "defter.csv", index=False)
    if yeni: json.dump({"baslangic_ts": t0, "cuzdan": 1100.0, "raporlanan": []}, open(d / "durum.json", "w"))
    a = pd.DataFrame({"ts": np.arange(t0, t0 + n * 20000 + 1, 14400), "cuzdan": 1100.0})
    a["mtm"] = 1100.0; a["mtm_uc"] = 1100.0
    if mtm_nan: a.loc[a.index[-2], "mtm"] = np.nan
    a.to_csv(d / "anlik.csv", index=False)
    v3 = tmp_path / "v3.csv"; pd.DataFrame([dict(aday="D20-4s-A-TR", sembol="BTC", sinyal_ts=r["sinyal_ts"], yon=1) for r in rows]).to_csv(v3, index=False)
    os.environ.update(SANAL_DIZIN=str(d), V3_DEFTER=str(v3), SANAL_DEGERLENDIR_ZORLA="1" if zorla else "0")
    spec = importlib.util.spec_from_file_location("sd", "scripts/sanal_degerlendir.py"); mod = importlib.util.module_from_spec(spec)
    # arşiv: her sinyal mumunda D20 long tetiği veren yapay seri + sanal R ile aynı backtest sonucu için düz seri
    import sanal.motor as M
    orj_isaret = M.isaret; orj_bc = M.backtest_cikis
    M.isaret = lambda c, h, l: {"D20": 1 if c[-1] == 105.0 else 0, "D55": 0, "EMAX": 0, "PB": 0}
    M.backtest_cikis = lambda yon, E, st0, mum, atr: (mum[1][0], E, "stop")
    sys.modules.pop("sd", None)
    import requests
    class _R:
        status_code = 404
    orj_get = requests.Session.get; requests.Session.get = lambda self, *a, **k: _R()
    try:
        src = open("scripts/sanal_degerlendir.py").read()
        sahte = '''
def arsiv_4s(sem, t0, t1):
    if not ARSIV_VAR: return None
    t = np.arange(t0 // 14400 * 14400, t1, 14400)
    return pd.DataFrame({"t": t, "o": 100.0, "h": 101.0, "l": 99.0, "c": [105.0 if x + 14400 in SINYAL else 100.0 for x in t]})
'''
        g = {"__name__": "sd_test", "SINYAL": {r["sinyal_ts"] for r in rows}, "ARSIV_VAR": arsiv_var}
        kod = src[:src.index("for _ad, _d in")] + sahte + f"\ndegerlendir('P1', {str(d)!r})\n"
        exec(compile(kod, "sd", "exec"), g)
    finally:
        M.isaret = orj_isaret; M.backtest_cikis = orj_bc; requests.Session.get = orj_get
    f = d / "raporlar" / f"degerlendirme_{n}.txt"
    return (open(f).read() if f.exists() else None), json.load(open(d / "durum.json"))


def test_eksik_fonlama_pilotu_engeller(tmp_path):
    t, _ = _calistir(tmp_path, fon_bekliyor=3)
    assert "VERİ EKSİK" in t and "fonlaması bekleyen 3" in t and "PİLOT ÖNERİLİR" not in t


def test_eksik_mtm_pilotu_engeller(tmp_path):
    t, _ = _calistir(tmp_path, mtm_nan=True)
    assert "VERİ EKSİK" in t and "eksik MTM" in t


def test_tam_veride_guclu_sonuc_pilot(tmp_path):
    t, _ = _calistir(tmp_path)
    assert "veri tamlığı: TAM" in t and "PİLOT ÖNERİLİR" in t
    assert "stop kayması" in t


def test_arsiv_gecikmesinde_esik_bekler_ve_otomatik_tekrarlanir(tmp_path):
    t, dur = _calistir(tmp_path, arsiv_var=False, zorla=False)
    assert t is None and "100" in dur["bekleyen"] and 30 not in dur["raporlanan"] or "30" in dur["bekleyen"]
    assert dur["raporlanan"] == [] and set(dur["bekleyen"]) == {"30", "100"}
    t, dur = _calistir(tmp_path, arsiv_var=True, zorla=False, yeni=False)      # veri geldi → otomatik tekrar
    assert t is not None and "veri tamlığı: TAM" in t and dur["bekleyen"] == {} and sorted(dur["raporlanan"]) == [30, 100]
    t30 = open(tmp_path / "s" / "raporlar" / "degerlendirme_30.txt").read()
    assert "30 kapanan işlem" in t30                                          # eşik değerlendirmesi ilk 30 işlemle

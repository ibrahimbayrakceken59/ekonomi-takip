import importlib.util, pathlib

_p = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "tarihsel" / "bist_endeks_rapor.py"
_s = importlib.util.spec_from_file_location("rapor", _p); R = importlib.util.module_from_spec(_s); _s.loader.exec_module(R)


def _o(tur, d, ar, dislama="", dusus=False, sonra5=0.0):
    net = ar - 0.003 if (tur == "alinacak" and dislama == "") else None
    return {"tur": tur, "yururluk_bas": d, "dislama": dislama, "ar": ar if dislama == "" else None, "net": net,
            "ar_sonra5": sonra5, "dusus10": dusus}


def test_fark_ve_sonra5_ornekleri():
    s = [_o("alinacak", "2020-01-01", 0.02), _o("alinacak", "2020-01-01", 0.00), _o("cikarilacak", "2020-01-01", 0.03),
         _o("alinacak", "2020-04-01", 0.01, dusus=True), _o("cikarilacak", "2020-04-01", -0.01),
         _o("alinacak", "2020-07-01", 0.04), _o("cikarilacak", "2020-07-01", 0.00),
         _o("alinacak", "2020-07-01", 0.0, dislama="kayitsiz_sicrama", sonra5=0.5)]
    r = R.rapor(s, B=0)
    # dönem farkları: (0,01−0,03), (0,01+0,01), (0,04−0) → m = (−0,02+0,02+0,04)/3
    assert abs(r["fark_alinacak_eksi_cikarilacak"]["m"] - 0.04 / 3) < 1e-12
    assert r["sonra5_A_eski"]["n"] == 5 and r["sonra5_D_yeni"]["n"] == 4  # dışlanan olay yalnız eski kolda
    assert r["s3_dislanan_olay"] == 1 and r["s3_dusus10_haric"]["n"] == 3

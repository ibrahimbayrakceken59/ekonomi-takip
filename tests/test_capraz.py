"""K-CAPRAZ-1 v1.1 kötümser hesap testleri (eleştiri 2026-12-05 kritik 1)."""
import importlib.util, os, sys, numpy as np


def _yukle():
    os.environ["CAPRAZ_YEREL"] = ""  # modül gövdesi çalışmasın diye boş; yalnız fonksiyonu alırız
    yol = os.path.join(os.path.dirname(__file__), "..", "scripts", "tarihsel", "capraz_btcturk.py")
    kaynak = open(yol, encoding="utf-8").read()
    kaynak = kaynak[:kaynak.index("if os.environ.get(\"CAPRAZ_YEREL\")")].replace('O = "sonuc/capraz"; os.makedirs(O, exist_ok=True)', 'O = "/tmp"')
    g = {}; exec(compile(kaynak, yol, "exec"), g); return g["kotumser"]


def test_btcturk_ucuz_ornegi():
    k = _yukle()
    # eleştirideki örnek: açılış BtcTurk h 99,1 / Binance l 99,9; kapanışta iki borsa 100 ± 0,1
    v = k(-1, lb_a=99.0, hb_a=99.1, ln_a=99.9, hn_a=100.0, lb_k=99.9, hb_k=100.1, ln_k=99.9, hn_k=100.1)
    beklenen = (np.log(99.9) - np.log(99.1)) + (np.log(99.9) - np.log(100.1))
    assert abs(v - beklenen) < 1e-12 and abs(v - 0.0060) < 0.0003


def test_btcturk_pahali_simetrik():
    k = _yukle()
    v = k(1, lb_a=100.9, hb_a=101.0, ln_a=100.0, hn_a=100.1, lb_k=99.9, hb_k=100.1, ln_k=99.9, hn_k=100.1)
    beklenen = (np.log(100.9) - np.log(100.1)) + (np.log(99.9) - np.log(100.1))
    assert abs(v - beklenen) < 1e-12

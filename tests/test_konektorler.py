"""Konektörlerin yanıt ayrıştırmasını sahte yanıtlarla sınar (internet gerekmez)."""
import pandas as pd
from unittest import mock
from ekotakip.connectors import fred, evds, gdelt, usgs


class Yanit:
    def __init__(self, text="", js=None, code=200):
        self.text, self._js, self.status_code = text, js, code
    def json(self): return self._js
    def raise_for_status(self): assert self.status_code == 200


def test_fred_csv():
    t = "observation_date,DGS2\n2026-11-18,3.55\n2026-11-19,.\n2026-11-20,3.60\n"
    with mock.patch("requests.get", return_value=Yanit(t)):
        s = fred.fred_cek("DGS2", "2026-11-01")
    assert list(s.values) == [3.55, 3.60]


def test_evds_json(monkeypatch):
    monkeypatch.setenv("EVDS_API_KEY", "x")
    js = {"items": [{"Tarih": "18-11-2026", "TP_DK_USD_A_YTL": "49,80"}, {"Tarih": "19-11-2026", "TP_DK_USD_A_YTL": None},
                    {"Tarih": "2026-10", "TP_DK_USD_A_YTL": "49.1"}]}
    with mock.patch("requests.get", return_value=Yanit(js=js)), mock.patch("time.sleep"):
        s = evds.evds_cek("TP.DK.USD.A.YTL", "2026-11-10")
    assert s.loc["2026-11-18"] == 49.80 and s.loc["2026-10-01"] == 49.1


def test_gdelt_json():
    js = {"timeline": [{"data": [{"date": "20261120T000000Z", "value": 1.5}, {"date": "20261121T000000Z", "value": -0.5}]}]}
    with mock.patch("requests.get", return_value=Yanit(js=js)), mock.patch("time.sleep"):
        s = gdelt.gdelt_cek("Turkey economy", "tone")
    assert len(s) == 2 and s.iloc[1] == -0.5


def test_usgs_sayim():
    t0 = int(pd.Timestamp("2026-11-20").timestamp() * 1000)
    js = {"features": [{"properties": {"time": t0}}, {"properties": {"time": t0 + 3600_000}}]}
    with mock.patch("requests.get", return_value=Yanit(js=js)):
        s = usgs.usgs_cek("2026-11-15")
    assert s.loc["2026-11-20"] == 2

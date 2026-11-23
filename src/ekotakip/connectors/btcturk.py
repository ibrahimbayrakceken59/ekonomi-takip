"""BtcTurk halka açık ticker (anahtarsız). Geçmiş vermez; sistem her çalışmada bir gözlem biriktirir."""
import requests, pandas as pd

def btcturk_cek(cift):
    r = requests.get("https://api.btcturk.com/api/v2/ticker", params={"pairSymbol": cift}, timeout=30)
    r.raise_for_status()
    d = r.json()["data"][0]
    return pd.Series({pd.Timestamp.utcnow().normalize().tz_localize(None): float(d["last"])})

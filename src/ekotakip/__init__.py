"""Türkiye ekonomisi günlük/haftalık takip, erken uyarı ve fırsat tespit sistemi."""
from pathlib import Path
KOK = Path(__file__).resolve().parents[2]
CONFIG = KOK / "config"
DATA = KOK / "data"
RAPOR = KOK / "rapor"

# Klasörler yoksa oluştur (boş klasörler git deposunda saklanmaz)
for _k in (DATA, RAPOR):
    _k.mkdir(parents=True, exist_ok=True)

SURUM = "3.4"   # model/veri tanımı sürümü: değişince geçmiş test yeniden hesaplanır

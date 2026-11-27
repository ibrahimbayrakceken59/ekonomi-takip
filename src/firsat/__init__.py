"""FIRSAT RADARI: ekonomi takip sisteminden bağımsız, fiyat zinciri izleme modülü.

Mantık: bir malın fiyat zinciri sırayla hareket eder. Önce üretici kararları ve üretici hisseleri,
sonra toptan / sözleşme fiyatları, en son mağaza fiyatı. Radar zincirin başını izler ve sonu
henüz hareket etmemişken haber verir. Alım-satım önerisi değildir; zamanlama için erken uyarıdır.
"""
from pathlib import Path

SURUM = "1.5"
KOK = Path(__file__).resolve().parents[2]
CONFIG = KOK / "config"
DATA = KOK / "data" / "firsat"
RAPOR = KOK / "rapor" / "firsat"

"""TAM MALİYET TARAYICISI: ithalat farkı fırsatlarını kategori düzeyinde tarar (katman 1).

Ekonomi takip sisteminden ve Fırsat Radarı'ndan bağımsızdır. Alım-satım ya da ithalat önerisi değildir:
öne çıkan kategoriler, gümrük müşaviri ve gerçek tedarikçi teklifleriyle doğrulanmak üzere listelenir.
"""
from pathlib import Path

SURUM = "1.0"
KOK = Path(__file__).resolve().parents[2]
CONFIG = KOK / "config"
DATA = KOK / "data" / "ithalat"
RAPOR = KOK / "rapor" / "ithalat"

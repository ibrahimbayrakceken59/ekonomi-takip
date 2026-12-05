# Araştırma yönü denetimi (otomatik)

- Son 10 testin %100'i tek ülkede (GLOBAL); tüm geçmişte bu pay %2.
- Alan yoğunlaşması arttı (HHI 0.209 → son 10: 1.0).
- Katalogda hiç test edilmemiş gruplar: K.
- 'finansal piyasa zamanlama' alanında 10 denemenin hiçbiri geçmedi → ölü bölge adayı; yeni test öncesi gerekçe şart.

```json
{
 "test_sayisi": 52,
 "etiketsiz": [
  "F24-INSAAT-IPTAL",
  "K-KISA-1-P",
  "K-KISA-1-TL",
  "K-KISA-1-P1H",
  "K-TREND-1",
  "K-TREND-2",
  "K-TREND-3",
  "K-REJIM-1",
  "K-REJIM-1-ILERI"
 ],
 "ulke_pay_tumu": {
  "TR": 0.58,
  "KURESEL": 0.12,
  "AU": 0.09,
  "FR": 0.07,
  "US": 0.05,
  "EM": 0.05,
  "TR+EM": 0.02,
  "GLOBAL": 0.02
 },
 "ulke_pay_son10": {
  "GLOBAL": 1.0
 },
 "alan_pay_tumu": {
  "hisse kesiti": 0.28,
  "fiziksel urun fiyati": 0.26,
  "finansal piyasa zamanlama": 0.23,
  "coklu varlik kesiti": 0.07,
  "piyasa yapisi": 0.07,
  "makro tahmin": 0.02,
  "tuketici talebi": 0.02,
  "mevzuat": 0.02,
  "arastirma meta": 0.02
 },
 "alan_pay_son10": {
  "finansal piyasa zamanlama": 1.0
 },
 "hhi_alan_tumu": 0.209,
 "hhi_alan_son10": 1.0,
 "veri_hazir_pay_tumu": 0.67,
 "veri_hazir_pay_son10": 0.0,
 "alan_basari": {
  "arastirma meta": {
   "n": 1,
   "gecti": 0
  },
  "coklu varlik kesiti": {
   "n": 3,
   "gecti": 0
  },
  "finansal piyasa zamanlama": {
   "n": 10,
   "gecti": 0
  },
  "fiziksel urun fiyati": {
   "n": 11,
   "gecti": 7
  },
  "hisse kesiti": {
   "n": 12,
   "gecti": 3
  },
  "makro tahmin": {
   "n": 1,
   "gecti": 0
  },
  "mevzuat": {
   "n": 1,
   "gecti": 0
  },
  "piyasa yapisi": {
   "n": 3,
   "gecti": 2
  },
  "tuketici talebi": {
   "n": 1,
   "gecti": 0
  }
 },
 "katalog_grup": {
  "A": {
   "n": 19,
   "test_edilen": 16
  },
  "B": {
   "n": 23,
   "test_edilen": 6
  },
  "C": {
   "n": 16,
   "test_edilen": 5
  },
  "D": {
   "n": 16,
   "test_edilen": 2
  },
  "E": {
   "n": 16,
   "test_edilen": 2
  },
  "F": {
   "n": 10,
   "test_edilen": 6
  },
  "G": {
   "n": 10,
   "test_edilen": 1
  },
  "H": {
   "n": 14,
   "test_edilen": 10
  },
  "I": {
   "n": 14,
   "test_edilen": 2
  },
  "J": {
   "n": 14,
   "test_edilen": 1
  },
  "K": {
   "n": 12,
   "test_edilen": 0
  },
  "L": {
   "n": 14,
   "test_edilen": 2
  },
  "M": {
   "n": 10,
   "test_edilen": 1
  },
  "N": {
   "n": 16,
   "test_edilen": 2
  },
  "O": {
   "n": 12,
   "test_edilen": 2
  }
 },
 "uyarilar": [
  "Son 10 testin %100'i tek ülkede (GLOBAL); tüm geçmişte bu pay %2.",
  "Alan yoğunlaşması arttı (HHI 0.209 → son 10: 1.0).",
  "Katalogda hiç test edilmemiş gruplar: K.",
  "'finansal piyasa zamanlama' alanında 10 denemenin hiçbiri geçmedi → ölü bölge adayı; yeni test öncesi gerekçe şart."
 ]
}
```

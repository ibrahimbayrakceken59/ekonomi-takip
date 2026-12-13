# Araştırma yönü denetimi (otomatik)

- Son 10 testin %86'i tek ülkede (GLOBAL); tüm geçmişte bu pay %37.
- Alan yoğunlaşması arttı (HHI 0.187 → son 10: 0.755).
- Katalogda hiç test edilmemiş gruplar: K.
- 'finansal piyasa zamanlama' alanında 20 denemenin hiçbiri geçmedi → ölü bölge adayı; yeni test öncesi gerekçe şart.

```json
{
 "test_sayisi": 75,
 "etiketsiz": [
  "F24-INSAAT-IPTAL",
  "K-REJIM-1c-ILERI-IPTAL",
  "K-KESIT-1-M4-ILERI-IPTAL",
  "K-SIKLIK-1-D1"
 ],
 "ulke_pay_tumu": {
  "TR": 0.39,
  "GLOBAL": 0.37,
  "KURESEL": 0.07,
  "AU": 0.06,
  "FR": 0.04,
  "US": 0.03,
  "EM": 0.03,
  "TR+EM": 0.01
 },
 "ulke_pay_son10": {
  "GLOBAL": 0.86,
  "TR": 0.14
 },
 "alan_pay_tumu": {
  "finansal piyasa zamanlama": 0.28,
  "piyasa yapisi": 0.23,
  "hisse kesiti": 0.17,
  "fiziksel urun fiyati": 0.15,
  "coklu varlik kesiti": 0.04,
  "kesit faktor": 0.04,
  "makro tahmin": 0.01,
  "tuketici talebi": 0.01,
  "mevzuat": 0.01,
  "arastirma meta": 0.01,
  "opsiyon volatilite primi": 0.01,
  "zorunlu akis": 0.01
 },
 "alan_pay_son10": {
  "piyasa yapisi": 0.86,
  "zorunlu akis": 0.14
 },
 "hhi_alan_tumu": 0.187,
 "hhi_alan_son10": 0.755,
 "veri_hazir_pay_tumu": 0.58,
 "veri_hazir_pay_son10": 0.43,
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
   "n": 20,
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
  "kesit faktor": {
   "n": 3,
   "gecti": 0
  },
  "makro tahmin": {
   "n": 1,
   "gecti": 0
  },
  "mevzuat": {
   "n": 1,
   "gecti": 0
  },
  "opsiyon volatilite primi": {
   "n": 1,
   "gecti": 0
  },
  "piyasa yapisi": {
   "n": 16,
   "gecti": 2
  },
  "tuketici talebi": {
   "n": 1,
   "gecti": 0
  },
  "zorunlu akis": {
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
  "Son 10 testin %86'i tek ülkede (GLOBAL); tüm geçmişte bu pay %37.",
  "Alan yoğunlaşması arttı (HHI 0.187 → son 10: 0.755).",
  "Katalogda hiç test edilmemiş gruplar: K.",
  "'finansal piyasa zamanlama' alanında 20 denemenin hiçbiri geçmedi → ölü bölge adayı; yeni test öncesi gerekçe şart."
 ]
}
```

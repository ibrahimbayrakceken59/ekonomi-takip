# Tarihsel mekanizma testleri — sonuçlar (1 Aralık 2026)

Ön kayıt: docs/on_kayit_tarihsel_2026_12.md (commit 10102f3, 03:46 TSİ; analizlerden önce).
Ham sonuçlar: tarihsel-sonuc dalı (akaryakit_sonuc.json, a3_sinyaller_*.csv, *_gunluk.csv, elektrik_*.csv).
Kural: ölçüt, ön kayıttaki metne göre uygulanır. Betikteki otomatik "gecti" bayrağı metinden gevşekse metin geçerlidir (A1'de durum bu; aşağıda belirtildi).

## Özet

| Test | Soru | Sonuç |
|---|---|---|
| A3 Fransa | Maliyet şoku sinyali sonrası "şimdi al" kazancı | **GEÇTİ**: +1,46 puan (GA 0,73–2,18), 34 sinyal, iki yarıda da pozitif |
| A3 Batı Avustralya | Aynı | **GEÇTİ**: +1,19 puan (GA 0,51–1,90), 39 sinyal, iki yarıda da pozitif |
| A1 Fransa | Tepkinin yarısından fazlası gecikmeli mi | **GEÇMEDİ**: nokta tahmin 0,39 ama GA 0,14–0,80 (0,5'i içeriyor); ikinci yarıda 0,50 |
| A1 Batı Avustralya | Aynı | **GEÇTİ**: 0,16 (GA −0,15–0,43); iki yarıda 0,08 ve 0,20 |
| A2 Fransa / WA | Artışlar düşüşlerden hızlı mı (roket-tüy) | **GEÇMEDİ** (ikisi de): fark pozitif (0,16 / 0,08) ama GA sıfırı içeriyor |
| E Türkiye | Elektrik tüketimi, TÜİK sanayi üretimini açıklanmadan önce tahmin ediyor mu | **GEÇMEDİ**: hata oranı 0,71 (eşik < 0,90 sağlandı) ama Diebold-Mariano p = 0,105 (eşik < 0,10 sağlanmadı); 2023'ten beri taban modelden kötü |
| B Batı Avustralya | İlan edilen fiyatla zamanlamanın tavan değeri | Tanımlayıcı: haftanın en ucuz günü ortalamadan **%8 civarı** ucuz (2025: %8,1); en ucuz gün çoğunlukla salı/pazartesi |

## Ne anlama geliyor

1. **Raf modülünün temel varsayımı, onlarca bin istasyonluk 12 yıllık veride doğrulandı.** Girdi maliyeti iki haftada ≥ %5 artıp perakende fiyat henüz yükselmemişken alım yapmak, sonraki iki haftadaki ortalama fiyat eğiliminin 1,2–1,5 puan üstünde kazanç sağladı. İki farklı kıtada, iki ayrı vergi ve rekabet düzeninde aynı sonuç. Etki yıllara yayılı; 2022 çıkarıldığında da sürüyor (keşif: Fransa %1,34, WA %1,24).
2. **Ama etki küçük ve seyrek.** Yılda ~3 sinyal, sinyal başına ~%1,3. Bir depo yakıtta birkaç lira. Mekanizma gerçek; tek başına para kazandıran bir strateji değil. Değeri, aynı mekanizmanın daha pahalı ve depolanabilir ürünlere (elektronik, beyaz eşya, inşaat malzemesi) taşınıp taşınmadığında.
3. **"Roket ve tüy" asimetrisi sağlam çıkmadı.** Nokta tahmin beklenen yönde ama istatistiksel olarak ayırt edilemiyor. Pencere, artışlarda daha uzun olduğu için değil, genel geçiş gecikmesi nedeniyle var.
4. **Bilgiyle zamanlamanın tavanı, tahminle zamanlamadan çok büyük.** WA'da yalnızca "haftanın hangi günü ucuz" bilgisi %8 kazandırıyor; maliyet şoku sinyali %1,3. Fiyat döngüsü (rekabet yapısından gelen düzenli dalga), maliyet şokundan daha değerli bir sinyal olabilir. Bu, Akakçe verisinde "haftalık/aylık fiyat döngüsü var mı" sorusunu öne çıkarıyor.

5. **Türkiye'de elektrik tüketimi sinyali eskidi.** 2019–2022'de sanayi üretimi tahmin hatasını yarıya indirdi (oran 0,64 ve 0,48). 2023'ten beri ise basit "iki ay önceki değer" tahmininden kötü (oran 1,50 ve 1,41). TCMB notunun 2021 sonrası ayrışma bulgusuyla uyumlu (sanayicinin kendi elektriğini üretmesi toplam tüketime yansımıyor). Ders: Google Flu Trends'teki gibi, bir zamanlar çalışan sinyal kendiliğinden bozulabiliyor. Toplam yerine sanayi tüketimi (EPİAŞ'ta OSB/serbest tüketici kırılımı) ayrı bir ön kayıtla denenebilir.

## Doğrulama
- A3 sinyal dosyalarından bağımsız yeniden hesap: Fransa ortalama ileri değişim %1,549 (34 sinyal), WA %1,271 (39 sinyal) — betikle aynı.
- Fransa yıllık ortalama motorin fiyatları gerçek değerlerle uyumlu (2016: 1,10; 2022: 1,86; 2025: 1,62 €/l).
- Ortalama günde 7.200–8.900 Fransız istasyonu; WA Perth metro günlük medyanı.

- Elektrik: kaydedilen tahminlerden bağımsız RMSE oranı 0,713 (n=93), dönem oranları 2019–20: 0,64; 2021–22: 0,48; 2023–24: 1,50; 2025–26: 1,41. Aylık tüketim 25–30 TWh, gerçekle uyumlu.
- Elektrik verisinin ilk denemesi EPİAŞ zaman aşımı nedeniyle düştü; istek boyutu değiştirildi, ölçütler değişmedi (commit geçmişinde).

## Test C (M5 / Walmart) — çalışmadı
Kaggle indirmesi 403 verdi: yarışma kuralları hesapta kabul edilmemiş. İbrahim'in M5 yarışma sayfasında kuralları kabul etmesi gerekiyor; ardından ön kayıt değişmeden çalıştırılacak.

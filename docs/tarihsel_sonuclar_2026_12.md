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
| **A3 Türkiye (motorin)** | Aynı kural, İstanbul Opet pompa fiyatı, 2010–2025 (ek ön kayıt ae72880) | **GEÇTİ**: +1,07 puan (GA 0,09–2,10), 53 sinyal, iki yarıda pozitif (1,58 / 0,57) |
| **A1 Türkiye (motorin)** | Gecikme | **GEÇTİ**: ilk hafta payı 0,34 (GA 0,22–0,44); yarılar 0,17 / 0,39 |
| **A2 Türkiye (motorin)** | Roket-tüy asimetrisi | **GEÇTİ — ilk ülke**: 2 hafta fark 0,32 (GA 0,06–0,54). 2 haftada zamların ~%52'si, indirimlerin ~%20'si pompaya yansıyor |
| C M5 / Walmart | Fiyat düşüşü → satış | Ön kayıt ölçütleri biçimsel olarak **geçti** (DiD 0,34; oran 0,43) ama **geçersiz sayılmalı**: fiyat artışlarında da satış "arttı" (+0,24), keşif kontrolünde (stok kesintisiz haftalar) düşüş etkisi −0,06'ya döndü. Sonucu stok kesintisi ve tasfiye indirimleri üretiyor |
| B Batı Avustralya | İlan edilen fiyatla zamanlamanın tavan değeri | Tanımlayıcı: haftanın en ucuz günü ortalamadan **%8 civarı** ucuz (2025: %8,1); en ucuz gün çoğunlukla salı/pazartesi |

## Ne anlama geliyor

1. **Raf modülünün temel varsayımı, onlarca bin istasyonluk 12 yıllık veride doğrulandı.** Girdi maliyeti iki haftada ≥ %5 artıp perakende fiyat henüz yükselmemişken alım yapmak, sonraki iki haftadaki ortalama fiyat eğiliminin 1,2–1,5 puan üstünde kazanç sağladı. İki farklı kıtada, iki ayrı vergi ve rekabet düzeninde aynı sonuç. Etki yıllara yayılı; 2022 çıkarıldığında da sürüyor (keşif: Fransa %1,34, WA %1,24).
2. **Ama etki küçük ve seyrek.** Yılda ~3 sinyal, sinyal başına ~%1,3. Bir depo yakıtta birkaç lira. Mekanizma gerçek; tek başına para kazandıran bir strateji değil. Değeri, aynı mekanizmanın daha pahalı ve depolanabilir ürünlere (elektronik, beyaz eşya, inşaat malzemesi) taşınıp taşınmadığında.
3. **"Roket ve tüy" asimetrisi sağlam çıkmadı.** Nokta tahmin beklenen yönde ama istatistiksel olarak ayırt edilemiyor. Pencere, artışlarda daha uzun olduğu için değil, genel geçiş gecikmesi nedeniyle var.
4. **Bilgiyle zamanlamanın tavanı, tahminle zamanlamadan çok büyük.** WA'da yalnızca "haftanın hangi günü ucuz" bilgisi %8 kazandırıyor; maliyet şoku sinyali %1,3. Fiyat döngüsü (rekabet yapısından gelen düzenli dalga), maliyet şokundan daha değerli bir sinyal olabilir. Bu, Akakçe verisinde "haftalık/aylık fiyat döngüsü var mı" sorusunu öne çıkarıyor.

5. **Türkiye'de elektrik tüketimi sinyali eskidi.** 2019–2022'de sanayi üretimi tahmin hatasını yarıya indirdi (oran 0,64 ve 0,48). 2023'ten beri ise basit "iki ay önceki değer" tahmininden kötü (oran 1,50 ve 1,41). TCMB notunun 2021 sonrası ayrışma bulgusuyla uyumlu (sanayicinin kendi elektriğini üretmesi toplam tüketime yansımıyor). Ders: Google Flu Trends'teki gibi, bir zamanlar çalışan sinyal kendiliğinden bozulabiliyor. Toplam yerine sanayi tüketimi (EPİAŞ'ta OSB/serbest tüketici kırılımı) ayrı bir ön kayıtla denenebilir.

6. **Türkiye'de pencere Fransa ve Avustralya'dakiyle aynı büyüklükte ve ayrıca asimetrik.** Brent'in TL karşılığı iki haftada ≥ %5 artıp pompa henüz değişmemişken, sonraki iki haftada pompa ortalama %1,85 arttı; normal eğilim %0,78. Ek olarak Türkiye, zamların indirimlerden belirgin hızlı yansıdığı tek ülke çıktı. Kurşunsuz 95'te (ikincil, ölçüt değil) A3 etkisi daha büyük: +1,51 puan (GA 0,67–2,39). Keşif: eşel mobil dönemi (Mayıs 2018–2019) çıkarılınca motorinde etki benzer (+1,14) ama GA sıfırı içeriyor (daha az sinyal); benzinde sağlam (+1,57).
7. **M5 dersi Akakçe için doğrudan geçerli.** Fiyat değişimini satış değişimine bağlamaya çalışırken stoğun bitip geri gelmesi sonucu tersine çevirebiliyor. Akakçe stok vekilinde de aynı karışıklık olacak; stok sıfıra düşen ve geri gelen ürün-satıcı çiftleri ayrı ele alınmalı.

## Doğrulama
- Türkiye: 53 motorin sinyalinin dosyadan yeniden hesabı %1,851 ortalama (betikle aynı), %72'si pozitif; 16 yılın 13'ünde ortalama pozitif. Opet arşivinden motorin yıllık aralıkları gerçekle uyumlu (2022: 12,78–30,01; 2025: 44,08–59,34 TL).
- A3 sinyal dosyalarından bağımsız yeniden hesap: Fransa ortalama ileri değişim %1,549 (34 sinyal), WA %1,271 (39 sinyal) — betikle aynı.
- Fransa yıllık ortalama motorin fiyatları gerçek değerlerle uyumlu (2016: 1,10; 2022: 1,86; 2025: 1,62 €/l).
- Ortalama günde 7.200–8.900 Fransız istasyonu; WA Perth metro günlük medyanı.

- Elektrik: kaydedilen tahminlerden bağımsız RMSE oranı 0,713 (n=93), dönem oranları 2019–20: 0,64; 2021–22: 0,48; 2023–24: 1,50; 2025–26: 1,41. Aylık tüketim 25–30 TWh, gerçekle uyumlu.
- Elektrik verisinin ilk denemesi EPİAŞ zaman aşımı nedeniyle düştü; istek boyutu değiştirildi, ölçütler değişmedi (commit geçmişinde).

## Test C (M5) ayrıntı
Ön kayıt: düşüşte DiD 0,344 (GA 0,325–0,362), 2 hafta/olay oranı 0,43, örtük esneklik −1,21; artışta DiD +0,239 (beklenenin tersi).
Keşif (stok kesintisiz, |Δfiyat| ≤ %50): düşüşte −0,062 (GA −0,083 – −0,041), artışta −0,083 (GA −0,098 – −0,068).
Yorum: artış sonucu iktisadi beklentiyle uyumlu hale geldi, düşüş sonucu ise ters döndü; M5'te fiyat düşüşleri büyük ölçüde talebi zaten azalan ürünlerin tasfiyesi. Bu veri setiyle nedensel esneklik ölçülemez; satış vekili kalibrasyonu Reverb (sold/ended ayrımı) üzerinden yürütülecek.

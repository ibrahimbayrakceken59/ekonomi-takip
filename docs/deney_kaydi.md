# Deney kaydı

Başarısız ve başarılı bütün deneyler burada tutulur. Silinmez. Amaç: aynı hipotezi farkında olmadan tekrar tekrar denemek (veri gözetleme) yerine neyin, hangi veride, hangi sonuçla denendiğini görünür kılmak.

**Ortamlar:**
- **Üretim:** `src/ekotakip`, `src/firsat`, `src/ithalat`. Kilitli parametreler, değişmez kayıtlar.
- **Araştırma:** `arastirma/`. Prototipler, keşifsel analizler. Buradaki olumlu sonuç üretime **otomatik taşınmaz.** Önce ön kayıt, sonra bağımsız (ileriye dönük ya da görülmemiş) veriyle doğrulama gerekir.

---

## D1. Trend katmanı (Sürüm 3, Kasım 2026)

- **Hipotez:** Zaman serisi trend/momentum skoru, 20 iş günü ufukta mevduatı aşan getiri sağlar; makro skorla birleşince makroyu iyileştirir.
- **Yöntem:** `teknik.py`. Bileşik trend skoru (r252, r63, SMA200 uzaklığı, Donchian 55/20 kırılımı, ATR tabanlı stop, en az %2). Alış ve satış iki yönlü. Ertesi gün uygulama, maliyet düşülmüş, mevduatı aşan getiri.
- **Varlıklar ve dönem:** USD/TRY, BIST 100, XBANK, gram altın. 2003/2006 → 2021 (geliştirme dönemi).
- **Sonuç** (işlem başına ortalama net fazla getiri, %; trend / makro / al-tut):

  | Varlık | Trend | Makro | Al-tut |
  |---|---|---|---|
  | USD/TRY | 0,17 | 0,52 | 0,49 |
  | Gram altın | −0,45 | 0,13 | 1,15 |
  | BIST 100 | 0,09 | 0,85 | 0,54 |
  | XBANK | 0,30 | 1,26 | 0,49 |

  - Trend skoru dört varlıkta da hem al-tut stratejisinin hem de makronun gerisinde kaldı.
  - Birleşik model, işlem başına getiride makronun gerisinde. USD/TRY ve XBANK'ta toplam net getiri daha yüksek, ama bu daha fazla işlem sayısından geliyor.
- **Yanlışlanan:** "Bu bileşik zaman serisi trend skoru, bu dört Türk varlığında, 20 günlük ufukta, iki yönlü işlemle değer katar."
- **Yanlışlanmayan, hiç sınanmayanlar:**
  - Kesitsel göreli güç / rotasyon. Not: fırsat radarı zaten BIST hisselerinde XU100'e göre göreli momentum kullanıyor, ama bu bir sinyal girdisi olarak; ayrı bir strateji olarak sınanmadı.
  - Teknik ölçülerin rejim ve risk tespiti amacıyla kullanımı (oynaklık genişlemesi, korelasyon kırılması).
  - Temel gerekçesi olan bir fırsatta yalnızca giriş zamanlaması amacıyla kullanım.
  - Uzun ufuklar (60–250 gün).
  - Yalnızca alış yönlü trend.
  - Piyasalar arası sapma.
- **Karar:** Karar motorundan çıkarıldı. 27 Kasım 2026'dan itibaren `teknik_ileri` ile ileriye dönük kayıt tutuluyor. Aynı veri üzerinde yeni gösterge veya parametre denenmeyecek.

## D2. Makro yön modeli: günlük ufuk

- **Sonuç** (geliştirme, düzeltilmiş motor, GÜÇLÜ+): isabet %26–57, ortalama net ≤ 0 (BIST 100 yaklaşık 0).
- **Karar:** Günlük sinyal bildirimleri kapatıldı (27 Kasım 2026).

## D3. İthalat birinci katman: HS6 kilogram bazlı fiyat farkı

- **Sonuç:** Ürün düzeyine inildiğinde farkların çoğu, ürün karışımından kaynaklandığı için ortadan kalktı (örnek: priz). 1/2" küresel vanada sınırlı bir fark kaldı.
- **Karar:** Aynı kaynak ülke ve adet bazlı karşılaştırma ile yerli üretim filtresi eklendi. Modül donduruldu: aylık tarama sürüyor, yeni geliştirme yok.

## D4. Perakende ve ikinci el veri erişimi (sonda, 27 Kasım 2026)

- **Erişim açık:** Akakçe kategori sayfaları; 27 kategoride, kategori başına 32 ürün.
- **403 veya erişim yok:** Cimri, Hepsiburada, Trendyol, n11, Vatan, itopya, incehesap, epey, PCPartPicker, camelcamelcamel, sahibinden, dolap, pazarama, MediaMarkt, Teknosa, Amazon TR (503). Letgo yalnızca bir JS kabuğu döndürüyor.
- **Sonuç:** İkinci el (Y7) ve çok mağazalı karşılaştırma (Y5) için otomatik veri yok.

## D5. Yalnızca alış yönlü 12 aylık momentum (ÖN KAYIT: 2026-11-27, çalıştırmadan önce yazıldı)

- **Etiket:** Keşifsel. Literatürden (12 aylık zaman serisi momentumu) esinlenen yerel uyarlama; literatürün tekrarı değildir. Aynı geliştirme verisi D1'de kullanıldı (r252 o bileşiğin parçasıydı).
- **Kural:**
  - Her ayın son işlem gününde sinyal: geçmiş 252 iş günü varlık getirisi > aynı 252 günün bileşik net mevduat getirisi (günlük faiz × (1 − stopaj) / 252) → varlık; değilse → TL mevduat.
  - Uygulama ertesi işlem günü kapanışında. Pozisyon bir sonraki yeniden dengelemeye kadar tutulur.
- **Maliyet:** Yalnızca pozisyon değişince, `maliyet_yuzde` tek yön. Varlığa girişte ve varlıktan çıkışta ayrı ayrı uygulanır.
- **Varlıklar:** USD/TRY (dolar tutmak; dolar faizi yok sayılır, aleyhte bir varsayım), BIST 100, XBANK, gram altın.
  - Endeks performansı gerçekleştirilebilir yatırım performansı değildir: temettü, fon gideri, takip hatası ve tarihsel erişim farkları var.
- **Dönem:** Her varlığın ilk 252 günlük ısınmasından 2021-12-31'e kadar (geliştirme dönemi). Saklı döneme dokunulmaz.
- **Karşılaştırma:**
  - Sürekli TL mevduat.
  - Sürekli varlık (al-tut).
  - Aynı başlangıç, aynı maliyet.
- **Metrikler:**
  - Bileşik toplam ve yıllıklandırılmış getiri (CAGR).
  - Mevduata göre bileşik fazla getiri.
  - Maksimum düşüş (bileşik, nominal TL).
  - En kötü takvim yılı.
  - Pozisyon değişimi sayısı.
  - Varlıkta geçen süre oranı.
  - Toplam maliyet etkisi.
- **Önceden yazılan değerlendirme ölçütü:** D5 bir varlıkta **"değer katar"** sayılır, şu iki koşuldan biri sağlanırsa:
  - (a) CAGR(D5) > CAGR(al-tut) ve CAGR(D5) > CAGR(mevduat).
  - (b) CAGR(D5) ≥ CAGR(al-tut) − 1 puan ve MaksDüşüş(D5) ≤ 0,7 × MaksDüşüş(al-tut) ve CAGR(D5) > CAGR(mevduat).
- **Sonuçlara göre:**
  - Olumsuzsa parametre araması yapılmaz.
  - Olumluysa yalnızca ileriye dönük gözleme alınır.
  - Her iki durumda da doğrulanmış yatırım avantajı iddiası yoktur.

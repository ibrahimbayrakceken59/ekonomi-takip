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

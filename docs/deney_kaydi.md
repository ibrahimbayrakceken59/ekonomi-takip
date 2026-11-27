# Deney kaydı

Başarısız ve başarılı bütün deneyler burada tutulur. Silinmez. Amaç: aynı hipotezi farkında olmadan tekrar tekrar denemek (veri gözetleme) yerine neyin, hangi veride, hangi sonuçla denendiğini görünür kılmak.

**Ortamlar:**
- **Üretim:** `src/ekotakip`, `src/firsat`, `src/ithalat`. Kilitli parametreler, değişmez kayıtlar.
- **Araştırma:** `arastirma/`. Prototipler, keşifsel analizler. Buradaki olumlu sonuç üretime **otomatik taşınmaz.** Önce ön kayıt, sonra bağımsız (ileriye dönük ya da görülmemiş) veriyle doğrulama gerekir.

**Mekanizma aileleri:**
- **A1.** Önceden açıklanan ekonomik değişiklikler.
- **A2.** Gerçekleşmiş fiyat ve maliyet uyumsuzlukları.
- **A3.** Arz kıtlığı ve ürün yaşam döngüsü.
- **A4.** Doğrulanabilir talep ve tedarik eşleştirmesi.
- **A5.** Finansal piyasa araştırmaları.

**Kod yazılmadan önce zorunlu dört soru** (cevapsız fikrin kodu yazılmaz):
1. Ekonomik kazanç nereden geliyor?
2. Neden henüz başkaları tarafından ortadan kaldırılmamış?
3. Hangi somut işlemle gerçekleştirilir?
4. En ucuz yanlışlama yolu ne?

**Fırsat kaydı ayrımı:** Bir ürün için birden fazla mekanizma aynı anda işaret verebilir (örneğin Y1, Y5, Y8, Y10). Bunlar bağımsız kanıt gibi toplanmaz ve puanlanmaz; tek bir kayıtta ilişkilendirilir. Kayıtta şu başlıklar ayrı tutulur:
- Doğrudan gözlenen gerçekler
- Mekanizma
- Doğrulanmamış beklentiler
- Alış koşulları
- Başabaş satış koşulları
- Engelleyiciler
- Ortak şok kimliği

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

### D5 sonuç (2026-11-27, `arastirma/d5_momentum.py`, `arastirma/d5_sonuc.csv`)

| | USD/TRY | BIST 100 | XBANK | Gram altın |
|---|---|---|---|---|
| CAGR D5 / al-tut / mevduat | %13,6 / %15,3 / %10,4 | %12,9 / %16,4 / %12,6 | %14,4 / %13,7 / %12,6 | %16,7 / %24,8 / %10,4 |
| Maks. düşüş D5 / al-tut | −%34,9 / −%34,9 | −%33,1 / −%63,4 | −%38,0 / −%67,3 | −%34,4 / −%34,4 |
| En kötü yıl D5 / al-tut | −%3,8 / −%17,5 | −%16,7 / −%51,6 | −%14,5 / −%53,3 | −%13,8 / −%14,9 |
| Pozisyon değişimi / varlıkta geçen süre | 21 / %57 | 27 / %56 | 30 / %47 | 25 / %75 |
| Ön kayıtlı ölçüt | ✗ | ✗ | ✓ | ✗ |

- **Hüküm:** Ölçüt dört varlığın yalnızca birinde (XBANK) sağlandı. Bu sonradan seçilmemeli: dört denemeden birinin tutması şansla uyumlu. **D5 bütün olarak olumsuz ya da kararsız.**
- **Betimleyici gözlem:** Hisse endekslerinde maksimum düşüş yarıya iniyor, getiri kaybı 0–3,5 puan. Döviz ve altında düşüşü azaltmıyor; altında ciddi getiri kaybı var (CAGR farkı 8 puan).
- **Karar:** Üretime girmez. Parametre araması yapılmaz. XBANK tek başına ileriye dönük gözleme alınmaz (sonradan seçim olur).

### D5.1 (2026-11-27): uygulama düzeltmesi, tek seferlik yeniden hesap (`arastirma/d5_1_sonuc.csv`; D5 dosyası korunuyor)

- **Düzeltmeler:** İşlem ertesi gün kapanışında yapılıyor, getiri bir sonraki günden başlıyor. Maksimum düşüşte başlangıç sermayesi hesaba katılıyor. Eksik gün raporu eklendi. Maliyet etkisi bileşik hesaplanıyor. Mevduat "teorik endeks" olarak etiketlendi. Strateji değişmedi.
- **Eksik gün:** fiyatta 0, mevduatta 0.
- **Sonuçta değişen:**
  - XBANK: CAGR %14,4 → %15,2.
  - Diğer varlıklarda fark ±0,1 puandan az.
  - Ölçüt yine yalnızca XBANK'ta sağlanıyor (1/4).
- **Eşit maksimum düşüş teşhisi** (USD/TRY ve altın): Düşüş, 20–27 Aralık 2021 haftasındaki kur sert dönüşü (Kur Korumalı Mevduat açıklaması). Zirve ve dip tarihleri iki stratejide aynı; D5 bu dönemde %100 varlıkta, pozisyon değişimi 0. Hata yok.
- **Maliyet etkisi (bileşik):** CAGR'den 0,2–1,9 puan. Altında 1,9 puan, çünkü tek yön maliyet %1.
- **Kapanış:** D5 deneyi kapatıldı. Momentum varyantı aranmayacak. Ekonomik gerekçesi farklı teknik analiz hipotezleri ileride bağımsız olarak değerlendirilebilir.


## D6. Y5 alım anomalisi (ÖN KAYIT: 2026-11-27; sinyal üretimi ancak 30 günlük geçmiş dolunca başlar)

- **Aile:** A2. Kazanç alım anındaki fiyattan gelir; gelecekteki fiyat artışı gerekmez.
- **Dört soru:**
  1. **Kazanç:** Geçici satıcı indirimi veya stok eritme.
  2. **Neden kalıcı değil:** Küçük ve kısa süreli, profesyonel alıcı için ölçeği yetersiz.
  3. **İşlem:** Anomali gününde sepetteki ürünü almak, normal fiyata dönünce satmak ya da kendi ihtiyacı için kullanmak.
  4. **Yanlışlama:** 90 gün içinde fiyat eski medyana dönmüyorsa mekanizma yok demektir; ucuzlama kalıcı değer kaybıdır.
- **Veri:** Sabit sepet (`sepet.csv`). Gözlem `en_dusuk` (kargo dahil en ucuz teklif).
- **İki ayrı sinyal** (aynı ürün ve gün için ikisi birden tetiklenirse tek olay sayılır):
  - **Y5-A (TL alım anomalisi):** bugünkü TL fiyatı / önceki 30 takvim gününün TL medyanı − 1 ≤ −%10.
  - **Y5-B (dolar fiyat ayrışması):** aynı oran dolar cinsinden ≤ −%10. **Kampanya olarak etiketlenmez.** Kur katkısı ayrıca raporlanır: dolar değişimi − TL değişimi. Y5-B tek başına tetiklenirse olay Y1 (kur geçişi) ailesine yazılır.
- **Medyan hesabı:** Bugün dahil edilmez. Önceki 30 takvim günü kullanılır.
- **Geçerlilik koşulları** (başlangıç veri kalitesi kuralı, optimize edilmemiş):
  - O 30 günde en az 25 geçerli gözlem (`ayristirma = tamam` ve `en_dusuk` dolu).
  - Aynı Akakçe kimliği.
  - Bugünkü gözlemin HTTP durumu 200.
  - En ucuz teklifin stok metni "Stokta" içeriyor.
- **Tek satıcı kontrolü:** En ucuz satıcı, stok ve teslim bilgisi ile ikinci en ucuz teklif kaydedilir. İkinci en ucuz teklif de eşiğin altında değilse olay "tek satıcı, doğrulama gereken aday" olarak işaretlenir. Bu bir sinyal şartı değildir.
- **Olay tekilleştirme:**
  - Olay ilk eşik geçişinde açılır; sonraki günlerde aynı olay güncellenir.
  - Yeni olay açılması için fiyatın önce eşik bölgesinden çıkıp sonra yeniden girmesi gerekir.
  - Aynı gün tetiklenen ve aynı kur hareketine bağlı olaylar, ortak bir şok kimliği altında gruplanır: o gün USD/TRY'nin 5 günlük değişimi ≥ +%3 ise kimlik `kur-<tarih>`, değilse `yok`.
- **Ölçüm:**
  - **Birincil:** 90. gün.
  - **Ara gözlem:** 30. ve 60. gün.
  - **Mekanizma:** O günkü fiyat, olay öncesi medyanın en az %95'ine dönmüş mü?
  - **Ekonomik:** Alış fiyatı ve mevduat (giriş günü faiziyle) üzerinden azami satış iskontosu (başabaş) hesaplanır. Dönem içindeki en yüksek fiyat seçilmez. Gelecekteki medyanın başabaşı aşması da gerçekleşmiş satış sayılmaz.
- **Eşik:** %10. Başka eşik denenmeyecek, sonuç ne olursa olsun kaydedilecek.
- **Bilinen yanlış alarm kaynakları:** Kalıcı ucuzlama (yeni nesil ürün çıkışı, Y6), yanlış fiyat girişi, farklı varyant, stoksuz teklif.

## D7. Y2: önceden ilan edilen vergi değişiklikleri (2026-11-28, G1 / G16)

- **Veri:**
  - Resmî Gazete fihristi, 2023-01-01 → 2026-11-26 (1.426/1.426 gün; mükerrer sayılar ayrıca çekildi).
  - 514 aday belgenin tam metni: 387 doğrudan metin, 109 OCR, 18 OCR başarısız.
  - Madde düzeyinde yürürlük çıkarımı: `arastirma/rg_yururluk.py`.
- **Ölçüm:** Metni okunan 18 doğrudan vergi kararında (ÖTV, KDV oranı, maktu harç, MTV) yayımdan yürürlüğe geçen süre:
  - 0 gün: 12 karar
  - 1 gün: 4 karar
  - 3 gün: 1 karar (7346, KDV %18 → %20)
  - 4 gün: 1 karar (8001)
  - 7 gün ve üzeri pencere: 0. Okunamayan 6 karar en iyimser varsayımla bile oranı en fazla %25'e çıkarabilir.
- **Statüler (GPT ile uzlaşılan):**
  - En az 7 günlük önceden ilana dayanan sistematik ticari fırsat: **OLUMSUZ KANIT.**
  - Y16-A (önceden ilan edilen matrah değişikliği): 6885 ve 7803 yayım gününde yürürlüğe girdi → olumsuz.
  - Kısa süreli kişisel maliyetten kaçınma (ör. 3 günlük KDV penceresi): **açık hipotez.** Ticari kâr sayılmaz.
  - Vergi sonrası raf gecikmesi: **ölçülmemiş.** İleriye dönük ölçülecek. Birincil birim sabit sepet ürünü; ölçüm noktaları T0 (yayım), T1 (yürürlük), sistemin kararı ilk gördüğü an, +1/3/7/14 gün; geçiş oranı = gözlenen / teorik ((1+yeni)/(1+eski) − 1); kontrol grubu varsa kullanılacak, yoksa sonuç betimleyici kalacak.
  - İthalat önlemlerinin (İGV, korunma, kontenjan, gözetim) gecikmeli perakende etkisi: **ölçülmemiş.** Bu önlemlerde yürürlük gecikmesi çoğunlukla 30 gün. İncelenen 11 belgenin hiçbiri sepetteki ürünlerle eşleşmiyor.
- **Ekonomik not:** Vergi artışı tam doğru tahmin edilse bile (ör. %1,69), satış iskontosu %5 olduğunda stoklama zarar eder. Kişisel tasarruf ticari kâr olarak kaydedilmez.
- **Üretim kararı:** `src/firsat/mevzuat.py` her gün Resmî Gazete'yi (mükerrer dahil) kaydeder; yalnızca kayıt, bildirim yok. Günde yaklaşık 2 istek.

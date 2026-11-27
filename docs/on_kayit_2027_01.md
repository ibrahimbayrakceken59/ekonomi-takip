# Ön kayıt: 2022–2026 tarihsel yeniden değerlendirme (kısmen görülmüş dönem)

*Yazım: 27 Kasım 2026. Hazırlayanlar: Claude ve GPT (bağımsız denetçi). Bu belgenin parmak izi `config/kilit.json` içinde kayıtlıdır. Değiştirilmesi, gerekçesi yazılmış yeni bir kilit kaydı gerektirir.*

## 0. Adlandırma ve statü

Bu bir "saklı test" **değildir.**

2022-01-01 sonrası dönemin toplu istatistikleri 27 Kasım 2026'ya kadar panelde gösterildi ve bildirim filtresinde kullanıldı (bkz. bölüm 6). "Saklı test" ifadesi, gerçekten görülmemiş gelecek veriye ayrılmıştır.

Bu değerlendirme **kayıt ve teşhis amaçlıdır.** Sonuç ne olursa olsun:

- Yön sinyalleri (al/sat) otomatik olarak yeniden etkinleşmez.
- Gerçek sermaye kullanımı tek başına bu sonuca dayandırılamaz.

## 1. Amaç

Makro modelin önceden tanımlanmış GÜÇLÜ+ alış sinyallerinin, işlem maliyeti ve net TL mevduat getirisi düşüldükten sonra pozitif fazla getiri üretip üretmediğini betimlemek.

## 2. Veri ve sürüm

- **Dönem:** 2022-01-01 → `bitis`. `bitis` = açılış günündeki son veri tarihinden 20 iş günü + işlem gecikmesi kadar önce. Son işlemin çıkış getirisi veri dışına taşmaz.
- **Kod sürümü:** açılıştan önce `sakli-test-v1` git etiketiyle sabitlenir.
- **Kilit:** `config/kilit.json` parmak izi açılış anında kayda geçer.
- **Veri manifesti:** açılış anında `data/ekotakip.db` dosyasının SHA-256 değeri ve her fiyat serisinin son tarihi kaydedilir.
- **Açılış:** `teknik.sakli_test_ac` true yapılır. Açılış tek seferliktir. Açılış tarihi, sürüm ve manifest `docs/sakli_acilis_kaydi.md` dosyasına yazılır.

## 3. Birincil değerlendirme

| Öğe | Tanım |
|---|---|
| Ufuk | **20 iş günü** (`ufuklar.haftalik.ileri_gun`). "Haftalık" adı sinyalin 5 günlük yumuşatmasını anlatır, ufku değil. |
| Örnekleme | 20 iş günlük düzenli değerlendirme takvimi (`S.index[isinma::20]`) |
| Varlıklar | USD/TRY, BIST 100, XBANK, gram altın |
| Sınıf | `nihai_sinif()` sonucu GÜÇLÜ FIRSAT veya ÇOK GÜÇLÜ FIRSAT |
| Yön | Yalnızca alış (skor > 0) |
| Giriş / çıkış | Sinyal günü + 1 iş günü kapanışında giriş; giriş + 20 iş günü kapanışında çıkış |
| Ölçüm | `net = ham_getiri − mevduat − 2 × maliyet_yuzde` (`test_motoru` kaydındaki `net`, yön = +1) |
| Havuzlama | Takvim tarihi başına, o tarihte sinyal veren varlıkların eşit ağırlıklı ortalaması. Bir ortak şok tek gözlemdir. |
| Sıfır hipotezi | Tarih başına ortalama net ≤ 0 |
| Güven aralığı | Hareketli blok bootstrap, **düzenli 20 iş günlük takvim** üzerinde (sinyal olmayan dönemler sıfır ağırlıkla takvimde kalır; aynı tarihteki varlıklar birlikte taşınır). Blok = 3 dönem (~3 ay); duyarlılık için 2 ve 6. 10.000 tekrar, tohum 20270115. |
| Kriter | Tek taraflı %95 alt sınır > 0 |
| Asgari değerlendirme şartı | En az 15 bağımsız sinyal tarihi. Altındaysa sonuç **KANITLANMAMIŞ.** Bu şart yeterli istatistiksel güç anlamına gelmez; yalnızca raporlama şartıdır. |

## 4. Güç beyanı

Geliştirme dönemine ait girdiler (2003–2021, aynı tanımlarla):

- 37 sinyal tarihi
- Ortalama +%1,94
- Standart sapma %8,28 (d ≈ 0,23)
- Yılda ~2,05 sinyal tarihi

Bu değerlerle beklenen örneklem yaklaşık 10 tarih. Gerçek etki geliştirme dönemindeki kadar olsa bile kriteri geçme olasılığı yaklaşık %18. Bu hesap iyimserdir: bağımsızlık ve normallik varsayımlarına dayanır ve geliştirme dönemindeki etki muhtemelen olduğundan yüksek tahmin edilmiştir. Etkiyi %80 güçle görmek için yaklaşık 113 bağımsız gözlem gerekir.

**Sonuç:** Kriterin geçilememesi etkinin yokluğunu kanıtlamaz. Geçilmesi de bölüm 6 nedeniyle tek başına yeterli değildir.

## 5. İkincil ve keşifsel analizler

**İkincil** (Holm düzeltmesiyle, yalnızca bilgi amaçlı):

- Dört varlığın ayrı ayrı alış performansı.

**Karşılaştırmalar:**

1. Sürekli TL mevduat (fazla getiri = 0).
2. Varlığı alıp tutmak, aynı tarih kümesinde.
3. Rastgele alış: aynı varlık dağılımı, aynı uygun tarih kümesi, aynı sinyal sayısı, 10.000 tekrar.
4. Momentum kuralı: `r63 > 0` ise al, ufuk 20 iş günü, aynı maliyetler.

**Keşifsel** (karar üretmez, ayrı başlıkta raporlanır):

- Satış sinyalleri.
- Günlük ufuk.
- Sürekli skor ile fazla getiri arasındaki sıra korelasyonu.
- Büyük hareket yakalama oranı.
- Öncülük süresi.

Raporlanacak ek metrikler:

- Sinyal sayısı ve bağımsız tarih sayısı.
- Ortalama ve medyan net getiri.
- İsabet oranı.
- Ortalama kazanç / ortalama kayıp.
- En kötü sonuç.
- Piyasada kalma süresi.
- Yıllara göre dağılım.

## 6. Kirlenme beyanı

1. **Parametreler:** W ağırlıkları, sinyal eşikleri, ufuklar ve yayın gecikmeleri, 2022 sonrası sonuçlara bakılarak değiştirilmedi. Kanıt: depo geçmişi. Kod Claude ile yazıldı ve ağırlıklar ilk sürümden beri sabit. Bu iddia depo kayıtlarıyla sınırlıdır.
2. **Bildirim politikası:** **Kesin kirlenme.** `sinyal.bildirim_min_isabet: 0.5` filtresi, 2022 sonrasını da içeren tüm dönem isabetiyle çalıştı. Filtreden geçmiş bildirimlerin bu dönemdeki başarısı bağımsız kanıt sayılmaz ve raporlanmaz.
3. **Karar etkisi:** 2022 sonrası toplu sonuçlar görüldü. Sonraki şu seçimlerin bundan etkilenmediği kanıtlanamaz:
   - Birincil ufkun 20 gün seçilmesi
   - Varlık kümesi
   - Günlük sinyallerin kapatılması
   - Makro modüle emek verilmemesi kararı
4. **27 Kasım 2026 düzeltmesi:** Bu tarihten itibaren `test_motoru` saklı dönemi hesaplamıyor (`tests/test_sistem.py` ile korunuyor).

## 7. Sonuçlara göre yapılacaklar

| Sonuç | Eylem |
|---|---|
| KANITLANMAMIŞ ya da kriter geçilemedi | Yön sinyalleri kapalı kalır. Makro modül alarm sistemi olarak sürer. Yön modeline emek verilmez. |
| Kriter geçildi | Yön sinyalleri **yine kapalı kalır.** Sonuç "destekleyici, kirlenmiş" olarak kaydedilir. Karar, ileriye dönük kayıtlarla verilir (bölüm 8). |
| Her durumda | Aynı veri üzerinde yeniden optimizasyon yapılmaz ve yeni bir doğrulama iddiası üretilmez. |

## 8. İleriye dönük doğrulama (temiz kanıt)

- **Başlangıç:** 2026-11-27, ekotakip sürüm 3.5, kilit parmak izi `kilit.json` son kaydında.
- **Kaynaklar:**
  - `sinyal` tablosu: GÜÇLÜ+ ve RİSK sinyalleri, zaman damgalı.
  - `teknik_ileri` kaydı: trend katmanı.
- **Kural:** Bu kayıtlar silinmez ve düzenlenmez. Ufku dolan kayıtlar bölüm 3'teki ölçümle değerlendirilir.
- **Beklenti:** Yılda ~2 bağımsız tarih. Anlamlı bir karar yıllar alır; bu kabul edilmiştir.

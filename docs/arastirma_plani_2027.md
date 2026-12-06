# Araştırma katmanı planı (R1–R7) — 28 Aralık sonrası

Kaynak: Claude–GPT tartışması, 29 Kasım 2026. Durum: **yalnızca plan.** Hiçbiri uygulanmadı ya da doğrulanmadı.
Bu belge kilit kapsamında değildir; üretim sistemini, sepeti, eşikleri ve ön kaydı değiştirmez.

## Kapsam kuralları
- 28 Aralık'a kadar: yeni kod, otomasyon, veri toplama görevi ya da parametre değişikliği yok. Erken tetikleyiciler geçerli.
- Dondurulmuş makro yön modeli, D5 ve Resmî Gazete olumsuz sonuçları yeniden açılmaz.
- Araştırma → doğrulama → üretim. Araştırma bulgusu, bağımsız ileriye dönük doğrulama olmadan üretime geçmez.
- Her hipotez, İbrahim'in tahmin ufku içinde gerçekten karşılaşabileceği bir kararı nasıl iyileştireceğini yazmalı.
  İki amaç ayrı tutulur: (A) zaten gereken bir ürünü daha ucuza almak, (B) gerçekleştirilebilir net kazanç.
- Fikir havuzu serbest; aktif araştırma sınırlı. Kısıt fikir sayısı değil, aynı veriyle doğrulama iddiası sayısı.
- Sistem çıktıları arasında "belirlenemiyor" geçerli bir sonuçtur.

## Evrenler
- E1: belirli ürünlerde gerçekleşen fiyat olayları.
- E2: olaydan önce eldeki bilgiyle öngörülebilir olaylar.
- E3: bireyin koşullarında gerçekleştirilebilir, değer taşıyan fırsatlar.
E1 yakalama oranı E3 başarısı olarak sunulmaz. Gözlem başarısı ile erken uyarı başarısı ayrı ölçülür.

## Sıra (her adım bir öncekinin yeterli sonucuna bağlı)
R1–R7 bir uygulama taahhüdü değil, araştırma önceliğidir. Her aşamadan önce beklenen bilgi değeri ve veri yeterliliği yeniden değerlendirilir.

- **R1** Veri kalitesi ve gözlem kapsamı denetimi (kaynak başına: gözlenen/gözlenmeyen değişkenler, seçilim, gecikme, eksik veri).
- **R2** Yapay olay enjeksiyonu: ani sıçrama, kademeli artış, kampanya, kur şoku, en ucuz satıcının çekilmesi, stok kaybı, eksik veri, hatalı eşleştirme. Ölçüt: yakalama, yanlış alarm, gecikme, en küçük saptanabilir etki, eksik veriye dayanıklılık.
- **R3** Mevcut raf verisinde kaçırılmış olayların keşifsel analizi. Olay tanımı (aday: 30 günde ≥%15, aynı SKU, satın alınabilir fiyat, örtüşen hareketler tek sayılır, kur/ürün kaynaklı ayrımı, ortak şok bağımsız sayılmaz, alarm olaydan önce mi sonra mı) analizden **önce** kaydedilir. Sonuç keşifsel etiketlidir.
  - R3 ön adımı (29 Kasım ekleme): tek bir sondayla Akakçe'nin sepet ürünleri için geçmiş fiyat serisi verip vermediği kontrol edilir. Veriyorsa R3 yıllık geçmişte E1 düzeyinde yapılabilir (yalnızca bugün listelenen ürünler, satıcı ve stok bilgisi yok, hayatta kalan yanlılığı belirtilir). Vermiyorsa R3 toplanan veriyle sınırlı kalır.
- **R4** Gerçek alışveriş kayıtları (oluşursa): yalnızca işlem doğrulaması (ödenebilir fiyat, bulunabilirlik, teslimat). Model doğrulaması ya da karşıolgusal kazanç olarak sunulmaz. Veri için alışveriş yapılmaz.
- **R5** Farklı gözlem kanalı kullanan ikinci dedektör pilotu; birincinin sinyallerini görmeden çalışır. Amacı doğrulamak değil, yanlışlamak.
- **R6** Varsayımlar savunulabilirse sınırlı olay evreninde yakalama oranı tahmini (yakala-tekrar yakala; küçük örneklemde Chapman: N̂ = (n1+1)(n2+1)/(m+1) − 1). Ortak olay sayısı sıfır ya da çok düşükse toplam tahmini üretilmez. Heterojen görünürlük ve dedektör bağımlılığı belirtilir. Üç ya da daha fazla dedektör de görünürlük yanlılığını kendiliğinden çözmez; R6 koşullu kalır.
- **R7** Yeterli ileriye dönük sonuç varsa: tahmin hatalarının yapısından aday değişken. Karşılaştırma: A mevcut model, B rastgele değişken, C teoriye göre seçilmiş değişken, D hata yapısından seçilmiş değişken. D'nin seçim verisi doğrulamada kullanılmaz. Başarı ölçütü tahmin değil, karar kalitesi (karne, başabaş iskonto, mevduat).

## Sessiz radar için olası sonuçlar
1. Algılama mantığı yetersiz. 2. Gözlem kanalı yetersiz. 3. Fırsat tanımı yetersiz.
4. Tanımlı ve yeterince gözlenen evrende fırsat yok. 5. Mevcut bilgiyle belirlenemiyor.

## Kayıtlı öngörüler (kontrol: 5 Aralık 2026 23:59 TSİ, Gumroad kayıtları)
- Claude: veri seti ürünü 0 satış (%90). Ek: ≥30 görüntülenme olur ve satış 0 kalırsa darboğaz yalnızca erişim değildir.
- GPT-P01: 0 satış (%95), yeni tanıtım/fiyat değişikliği/müşteri teması yapılmaması koşuluyla.
- Kontrol (6 Aralık 2026 10:00 TSİ, zamanlanmış görev):
  - **Sonuç (İbrahim, 6 Aralık 15:43 TSİ): 0 satış.** Üç öngörü de doğru çıktı. Hata puanları (0 satış için, küçük olan iyi): GPT 0,0025; Claude 0,01; Gemini 0,0225.
  - Görüntülenme sayısı bildirilmedi. Bu yüzden "≥30 görüntülenme ve 0 satış → darboğaz yalnız erişim değil" ayrımı **değerlendirilemedi**.
  - Hüküm: sonuç beklenen yönde ve öngörüler bu gözlemden yeni bir şey öğrenmedi. Ürün kendi başına satış üretmiyor. Ürüne yeni emek harcanmaz; tanıtım yapılmadıkça 0 satış varsayılır.
  - AgentMail (turkotel-ceviri@agentmail.to): Big Sky (28 Kas) ve Lonca (28 Kas) e-postalarına cevap yok. İki iş parçacığında da yalnız giden mesaj var; spam dahil gelen kutusu boş.

## Tarihsel yeniden oynatma değerlendirmesi (29 Kasım)
- Makro ve Resmî Gazete için kronolojik yeniden oynatma zaten yapıldı (test_motoru: ısınma, t anındaki bilgi, saklı dönem sınırı; D1, D2, D5/D5.1, D7). Yeni bir simülatör kurulmaz.
- Bilinen eksik: makro yeniden oynatma bugünkü revize edilmiş verilerle yapıldı; revizyon tablosu yalnızca toplamanın başladığı günden itibaren kayıt tutuyor.
- Raf modülü için geçmiş satıcı, stok ve teslimat koşulları yeniden kurulamaz; yeniden oynatma en fazla E1 düzeyinde olabilir.
- Ekonomik üstünlük, karar kalitesi, E3 ve işlem doğrulaması için ileriye dönük veri zorunluluğu kalkmaz.

## Geçmiş fiyat kaynakları sondası (29 Kasım, sonuç: `sonda-sonuc` dalı)
- Akakçe ürün sayfası HTML'inde fiyat geçmişi verisi bulunamadı.
- Wayback Machine: akakce.com/ram ve /ssd için 0, /ekran-karti için yalnızca 2008–2012 arası 10 görüntü. Kullanılamaz.
- Cimri, geizhals.de, PCPartPicker: sunucudan (GitHub Actions) 403. Kullanıcının tarayıcısından okunabilir olabilir; denenmedi.
- ~~Karar: yurt dışı veri yalnızca R2 için~~ — geri çekildi (GPT itirazı, 29 Kasım). Düzeltme:
  - Cimri sunucudan 403 verse de kullanıcının tarayıcısından açılıyor; ürün sayfasında `miniPriceHistory` (30 nokta) ve 1 yıla kadar "Fiyat Analizi" bileşeni var (Claude tarayıcıdan doğruladı). Akakçe'de grafik var (GPT); HTML'de değil, sonradan yükleniyor. 403 ve HTML'de yokluk, verinin yokluğu değildir.
  - Yurt dışı veri üç ayrı hipotez için kullanılır: H1 küresel şok perakendeye gecikmeli yansır; H2 Türkiye gecikmesi farklıdır; H3 Türkiye gecikmesi bireysel kazanç sağlar (yerel işlem koşulu gerekir).
  - Sistemli toplama öncesi Cimri/Akakçe kullanım koşulları kontrol edilir; tarayıcı yolu kullanıcının bilgisayarı açıkken çalışır.
- Kapsam genişletme (GPT, 29 Kasım): coğrafi sınır yok; sınırlar sermaye, Türkiye'den erişilebilirlik, hukuki uygulanabilirlik, işlem maliyeti, net kazanç, risk, kanıt kalitesi. Aday pilot: aynı üretici parça numarasında Türkiye (Cimri/Akakçe) ile ABD/AB fiyatı; iki yönlü (ithal ve ihraç); mümkünse liste fiyatı yerine gerçekleşmiş satış fiyatı (ör. eBay satılmış ilanlar).

## Küresel veri kaynakları karşılaştırması (29 Kasım; doğrulama durumu belirtilmiştir)
| Kaynak | Veri türü | Geçmiş | Erişim / maliyet | Durum |
|---|---|---|---|---|
| eBay Product Research | Gerçekleşmiş satış fiyatı (Best Offer dahil), satış oranı, kargo; tüm eBay pazarları | 3 yıl | Ücretsiz, ama Seller Hub gerekir; masaüstünde en az bir satış şartı | Doğrulandı. Verilere hak tanınmaz; sistemli dışa aktarım için uygun değil, elle araştırma için |
| Keepa (Amazon) | Fiyat, teklif, satış sırası, stok | Uzun | API en az €49/ay, ücretsiz katman yok | Doğrulandı (ikincil kaynak). Şimdilik abonelik yok |
| Cimri / Akakçe (TR) | Liste fiyatı geçmişi | 30 gün – 1 yıl | Tarayıcıdan; sunucudan 403 | Cimri doğrulandı; kullanım koşulları kontrol edilecek |
| idealo MCP (DE, AT, UK, FR, IT, ES) | Teklifler, 30 günlük fiyat geçmişi | 30 gün | MCP | Doğrulanmadı |
| geizhals, PCPartPicker, Kakaku | Liste fiyatı geçmişi | Değişken | Sunucudan 403 (geizhals, PCPP); tarayıcı gerekir | Kısmen |
| DRAMeXchange / TrendForce | DRAM–NAND spot ve sözleşme | Uzun (üyelik) | Kısmi ücretsiz | Doğrulanmadı |
| UN Comtrade | HS düzeyinde ticaret | Uzun | API | HS6 dersi (D3) geçerli: SKU kanıtı değil |
| Ek öneri: Google Trends | Ülkelere göre talep ilgisi | 2004– | Ücretsiz | Talep tarafı gözlem kanalı; doğrulanacak |
| Ek öneri: ALFRED (FRED arşivi) | ABD serilerinin yayım anı değerleri | Uzun | Ücretsiz | Makro revizyon sorununa ABD tarafında çözüm; doğrulanacak |

İlke: Finansal piyasalar araştırma kapsamında olabilir, ancak mevcut kanıt (D1, D2, D5 olumsuz; makro dondurulmuş) dikkate alınır ve yeni bir mekanizma olmadan yeniden açılmaz. Bildirimler "işlem önerisi değildir" kuralına bağlı kalır.

## Rol seviyeleri ve kapılar (29 Kasım mutabakatı)
- A: pasif gözlem (mevcut sistem). B: aktif keşif, işlem adayı üretir, taahhüt yok. C: insan onaylı piyasa katılımı.
- Kapılar: G1 gözlemlenebilirlik, G2 Türkiye'den erişim, G3 avantaj neden rekabetle kapanmıyor, G4 doğrulanabilirlik, G5 ölçek (net değer > insan zamanı + operasyon).
- 28 Aralık sorusu: "Sistem piyasaya doğrudan katılmadan, ekonomik değeri olan işlem adaylarını ne ölçüde keşfedip doğrulayabilir?"
- Sınır: B arz ve maliyet tarafını doğrulayabilir; ödeme isteğini yalnızca karşılaştırılabilir D4 verisiyle (eBay, BrickLink vb.) dolaylı tahmin edebilir.
- Pilot tasarımı: sabit dönemde B adayları üretilir; her biri için D4 benzerlerinden ödeme isteği aralığı önceden kaydedilir; yalnızca insan onayıyla, küçük C testleri sonuçla karşılaştırılır. Ölçüt: B tahminlerinin kalibrasyonu.
- B çıktısı dört ayrı tahmin: belirli sürede alıcı bulunma olasılığı, satış olursa fiyat, gereken süre ve insan emeği, satış olmazsa maliyet; teklif koşulları ve ufuk önceden tanımlı. Veri yetmiyorsa sayısal olasılık üretilmez.
- Kalibrasyonda seçilim yanlılığına karşı dört grup izlenir: B'nin yüksek puan verdikleri, eşiğe yakınlar, reddettikleri ve basit bir kuralın seçtiği referans adaylar. İşlem gerektirmeyen sonuçlar sonraki piyasa gözlemiyle izlenir.
- B başarısı ayrıca: alternatiflere göre karar üstünlüğü, kaçırılan fırsat, yanlış aday, insan zamanı, araştırma maliyeti, gerçekleşebilir net değer.
- G3 notu: yapay zekânın düşürdüğü eşleştirme maliyeti herkese açıksa avantaj kalıcı değildir; kalıcı avantaj ticarileşmemiş bir girdiden gelmeli (veri erişimi, dil, yerel bilgi, güven).

## Gemini değerlendirmesi (29 Kasım)
- Gemini, sonuçlarımızı görmeden önerdiği 5 mekanizmanın 4'ünde bizim denediğimiz aileye düştü; ikinci aşamada da kendi ifadesiyle "çerçevenize yaklaştı". Model yakınsamasına dair ilk veri noktası; nedeni (eğitim kalıbı / gerçek uygunluk / normatif dar alan) henüz ayrılamadı.
- Eklenen kapı **G0 — Talep sinyali:** ürün veya veri hazırlanmadan önce hedef alıcıdan somut bir ödeme ya da ihtiyaç sinyali gerekir.
- R6 ve R7 düşük öncelikte; veri birikmeden başlatılmaz.
- Türkiye D4 için yeni ipucu: stok farkından satış tahmini. Emparator ve benzeri araçlar Trendyol, Hepsiburada, N11 ve Amazon TR için bu yöntemle tahmini satış gösteriyor (tahmin, kayıt değil). Sistem Akakçe sepetinde zaten `stok_adet_alt_sinir` ve `en_dusuk_stok` topluyor; ancak satıcı bazında değil ve "100+" gibi sansürlü değerler var. 28 Aralık sonrası R1'de: satıcı bazında günlük stok kaydının değeri değerlendirilir (yeniden stoklama farkı karıştırır).
- Gemini öngörüsü (5 Aralık): 0 satış %85, 1 satış %12, ≥2 satış %3.

## Üçlü tartışma kapanışı (29 Kasım: Claude, GPT, Gemini)
- **Eksen eklendi:** "Değer nerede kazanılır?" yanında "Değer nerede sessizce eriyor?" (Gemini). Kişinin kendi kararlarındaki kayıp önleme, müşteri edinme ve güven maliyeti taşımaz. Raf modülünün satın alma zamanlaması sorusu bu eksene zaten aittir; bu eksen yan kol değil, merkez olarak değerlendirilecek.
- **G0 mekanizmaya göre:** satış/hizmet için ödeme niyeti veya açık talep; kişisel alım/zamanlama için olası kaybın büyüklüğü, zamanlama hassasiyeti ve alternatife göre net fayda.
- **Kapanma süresi kuralı:** bir aday ancak (ödeme + teslimat + insan onayı süresi) < (fırsat penceresinin ömrü) ve (keşif + onay maliyeti) < (beklenen net fayda) ise değerlendirilir. Raf pencereleri (~30 gün) uyar; dakikalar ya da saatler içinde kapanan fiyat farkları kapsam dışı.
- **Stok farkı:** satış adedi olarak yorumlanmaz (tedarik, iade, başka kanal, düzeltme karıştırır). Yalnızca sıralama hipotezi: fiyat düşmeden eriyen stok, yeniden stoklama sıklığı, birden çok satıcıda eşzamanlı hareket. Doğrulama: sonraki fiyat direnci ve gerçek işlem örnekleriyle karşılaştırma.
- **Ortak kör nokta kaydı:** "Daha çok analiz ve daha sıkı filtre daha iyi fırsat getirir" varsayımı sorgulanmadı. Bu tartışma boyunca çerçeve büyüdü, ekonomik sonuç 0 kaldı.
- **28 Aralık sonrası tek pilot:** İbrahim'in zaten vereceği gerçek bir satın alma kararında, sistemin zamanlama önerisi kayda geçirilir ve sonuçla karşılaştırılır. Yeni veri toplama ya da hesap açma gerektirmez.
- Tartışma bu turla kapatıldı. Yeni turu ancak yeni gözlem (5 Aralık Gumroad kaydı, 28 Aralık verisi) açar.
- Kapanış notları (GPT): gelir ve tasarruf ayrı başarı ölçütleridir; tek başarılı satın alma kararı genel üstünlüğü kanıtlamaz; kişisel pilot küresel araştırmadan vazgeçmek değildir; hızlı kapanan fırsatlar değersiz değil, yalnızca operasyonel kapasite nedeniyle dışarıda. Her bileşen ekonomik katkısıyla değerlendirilir; karmaşıklık kendi başına gerekçe değildir. Üçlü mutabakat bilimsel doğrulama değil, neyin nasıl sınanacağına dair anlaşmadır.

## 30 Kasım 2026 — ABD D4 kaynakları: erişim sondası ve Reverb kalibrasyonu

İbrahim'in sorusu: "ABD'de gerçekleşmiş işlem verisi varsa neden kullanmıyoruz?" Sunucudan (GitHub Actions) ölçülen sonuç:

| Kaynak | Sonuç | Not |
|---|---|---|
| eBay satılmış ilanlar (HTML) | 403 | Satış geçmişi API'si (Marketplace Insights) sınırlı sürüm, yalnızca onaylı ortaklar |
| BrickLink satış rehberi (HTML) | 202, boş gövde (bot kontrolü) | API'si hesap + kayıtlı sabit IP ister; Actions IP'leri değişken |
| Keepa | denenmedi | API ücretli, giriş planı €49/ay; ücretsiz katman yok |
| Discogs | pazar istatistiği ve sürüm detayı anahtarsız 200 (ilan sayısı, en düşük fiyat, have/want) | satış geçmişi sayfası 403 |
| **Reverb** | **anahtarsız 200; `show_only_sold=true` satılmış ilanları ve toplamını veriyor; ilan detayında live/sold durumu** | satış tarihi alanı yok → günlük gözlemle bulunur |
| Census perakende | FRED zaten bağlı (anahtarlı API) | toplam düzey, ürün düzeyi değil |

Karar: Reverb, "stok/ilan düşüşü → satış" vekilinin doğrulanabildiği ilk ücretsiz pazar. Akakçe'de stok düşüşünün satış mı ilan kaldırma mı olduğu ayrılamıyor; Reverb ikisini ayrı gösteriyor.

Kurulum (30 Kasım): `scripts/reverb_kalibrasyon.py`, `.github/workflows/reverb.yml` (günlük 09:10 TSİ), veri `reverb-veri` dalında. 10 sorgu (pedal, gitar, mikrofon, ses kartı, davul makinesi), 500 ilanlık kohort.
- vekil = canlı ilan toplamının günlük değişimi
- gerçek = satılmış toplamının günlük artışı + kohortta kaybolan ilanların sold/ended/silindi ayrımı

Ön kayıtlı soru (30 gün veri sonrası, ~1 Ocak 2027): Kohortta kaybolan ilanların yüzde kaçı gerçekten "sold"? Canlı ilan değişimi ile günlük satış artışı arasındaki ilişki sorgu bazında ne kadar güçlü? Oran düşükse (çoğu kayıp satış değilse) Akakçe stok vekili ham haliyle satış ölçüsü sayılamaz; düzeltme katsayısı gerekir.

Kapsam notu: 28 Aralık duraklaması kilitli makro/raf modülleri için geçerli kalır; bu toplayıcı ayrı ve salt okuma. İbrahim'in açık talebiyle başlatıldı.

## 30 Kasım 2026 — Küreselleştirme: kaynak taraması ve küresel gözlem katmanı

İbrahim'in yönlendirmesi: sistem Türkiye'ye (sonra ABD'ye) gereğinden dar bağlıydı; gözlem küresel olmalı. Sunucudan taranan 24 kaynak:

**Çalışan ve bağlanan (anahtarsız):**
| Katman | Kaynak | Ne veriyor |
|---|---|---|
| D4 | PriceCharting | eBay tamamlanmış satışları (tarih, fiyat), 2017'den aylık fiyat, günlük satış hızı. eBay'in kapalı API'sine dolaylı erişim |
| D4 | Reverb | canlı/satılmış ayrımı (ayrı toplayıcı, bkz. üst bölüm) |
| D4 | Polymarket | 24 saatlik işlem hacmi (küresel dikkat/risk iştahı) |
| D4 | CoinGecko | küresel kripto değeri ve 24s hacim |
| D1 | Wikipedia | 6 dilde (en, de, es, fr, ja, tr) enflasyon/resesyon/işsizlik ilgisi |
| M | ECB, BIS (12 ülke politika faizi), OECD öncü göstergeler (8 ülke), NY Fed GSCPI, IMF WEO tahmin anlık görüntüsü | küresel makro bağlam; WEO haftalık anlık görüntüyle tahmin revizyonu izlenir |

**Çalışıyor ama bağlanmadı:** Bandcamp canlı satış akışı (ülke ve tutar içeriyor ama 10 dakikalık pencere; sürekli dinleme ister), Bring a Trailer (sonuçlar JS ile yükleniyor), Kakaku (fiyat geçmişi arama sayfasında yok), Discogs (ilan sayısı var, satış yok), Kalshi (hacim alanları sıfır döndü), World Bank (yıllık, düşük frekans), UN Comtrade (önizleme boş döndü).

**Kapalı (sunucudan):** eBay doğrudan, Mercado Libre API, Steam (429), Vinted, Cardmarket, idealo, PriceSpy, PriceRunner, Cimri, geizhals, PCPartPicker.

Kurulum: `scripts/kuresel.py`, `.github/workflows/kuresel.yml` (günlük 07:40 TSİ), veri `kuresel-veri` dalında. İlk çekişte 12 üründe 1.794 eBay satışı.

Ayrım (değişmedi): kilitli makro model (Ocak 2027 ön kayıt) ve raf modülü bu veriyi kullanmaz. Küresel katman ayrı bir hipotez evreni (E2/E3) olarak değerlendirilecek; yeni seriler eski teste sonradan eklenmez, aksi halde ön kayıt bozulur.

İlk sorulacak sorular (veri biriktikçe):
1. PriceCharting günlük satış sayısı ile canlı ilan/stok vekili ilişkisi (Reverb kalibrasyonuyla aynı soru, ikinci pazar).
2. Küresel ikinci el fiyatlarının (USD) Akakçe'deki aynı kategori TL fiyatlarına kur düzeltmeli yansıma gecikmesi var mı?
3. Çok dilli Wikipedia ilgisi, ilgili ülkenin resmi verisinden önce mi hareket ediyor (D1 → makro öncülük)?

## 30 Kasım 2026 (2) — Literatür taraması ve yeni mekanizmalar

Başkalarının ne bulduğuna bakıldı (IMF, ECB, NBER/MIT, Sırbistan MB, TCMB, BBVA Research, Google Flu Trends eleştirileri).

**Bağlanan (küresel toplayıcıya eklendi):**
- **IMF PortWatch** — uydu AIS tabanlı, 28 boğaz/kanal (İstanbul Boğazı, Süveyş, Hürmüz, Panama…) günlük gemi geçişi ve kapasite; 12 liman (İstanbul, Ambarlı, Mersin, Nemrut, Yarımca, Dilovası + Şanghay, Singapur, Rotterdam, LA-Long Beach, Jebel Ali, Pire) günlük geliş ve ithalat/ihracat tonaj tahmini. ~1 hafta gecikmeli. IMF bununla ülke düzeyinde aylık ticareti resmi veriden önce tahmin ediyor (WP/26/99).
- **Indeed Hiring Lab** — 10 ülkede günlük iş ilanı endeksi (CC BY 4.0, GitHub). Türkiye yok.

**Kimlik bilgisi gerektiren, eklenmesi gereken:**
- **EPİAŞ Şeffaflık** — Türkiye saatlik elektrik tüketimi. Ağustos 2024'ten beri ücretsiz kayıt istiyor (sunucudan 401). TCMB araştırma notu (2502): sanayi elektrik tüketimi sanayi üretimiyle toplam tüketimden daha yüksek korelasyonlu. BBVA Türkiye nowcast modelinde elektrik tüketimi korelasyonu 0.80. Karar: eklenmeli. İbrahim EPİAŞ Kayıt Platformu'ndan kayıt olup kullanıcı adı/şifreyi kendisi GitHub gizli değerlerine (EPIAS_KULLANICI, EPIAS_SIFRE) ekler; kod sonra yazılır.

**Kapalı:** OpenSky (anonim 403), Eurocontrol DDR2 (yalnızca hava seyrüsefer kurumları), Indeed API (anahtar başvurusu).

**Literatürden alınan dersler (sistem tasarımına etkisi):**
1. Google Flu Trends: başlangıçta başarılı görünen arama verisi sinyali zamanla bozuldu ve basit "son iki ölçümden doğrusal uzatma" modelini her zaman geçemedi. → Her yeni küresel sinyal, en basit taban modele (son değer / mevsimsel naif) karşı ön kayıtlı test edilir; "ilişki var" yetmez, "tabanı geçiyor" gerekir. Mevcut holdout disiplinimiz bunun karşılığı; küresel katmana da aynen uygulanır.
2. Billion Prices Project (MIT): günlük çevrimiçi fiyatlar resmi TÜFE'yi önceden yakalayabiliyor; Arjantin'de resmi rakam manipülasyonunu ortaya çıkardı. Sırbistan MB fiyat karşılaştırma siteleri dahil web fiyatlarıyla enflasyon nowcast'i yapıyor, ilk yılda ortalama mutlak hata 0.20 puan. → Raf modülünün (Akakçe) ikinci kullanımı: TÜİK'in ilgili alt kalemleri (bilgisayar, telefon, ev elektroniği) için açıklama öncesi tahmin. Ağırlık küçük ama test ucuz: veri zaten toplanıyor.
3. BBVA (Garanti) Türkiye çalışması: büyük veri katkısı en çok çeyrek başında, resmi veri henüz yokken. → Değerlendirmede sinyal katkısı "resmi veriden kaç gün önce" ekseninde ölçülmeli.

## 1 Aralık 2026 — GPT'nin 21 kaynağı ve çok dilli tarama: tarihsel veriyle beklemeden sınanabilecek mekanizmalar

31 kaynak tek tek değerlendirildi: GPT'nin 21'i ve Almanca, Fransızca, Portekizce, İspanyolca, Japonca, Korece, Çince, Türkçe aramalarla bulunan 10 benzeri. Tam tablo Sheets "Küresel kaynaklar" sayfasında. Erişim GitHub Actions sunucusundan yalnızca denendi; toplayıcı başlatılmadı. Kilitli modellere dokunulmadı.

Daha önce gözlemleyemediğimiz ve geçmiş verisi hazır olan mekanizmalar:

| # | Mekanizma | Neden önemli | Veri (anahtarsız olanlar kalın) |
|---|---|---|---|
| A | Maliyet şokunun (petrol, kur) rafa geçiş hızı ve asimetrisi ("roket ve tüy") | Raf modülünün temel varsayımı "şoktan sonra fiyat gecikmeli yükselir, pencere açılır". Onlarca yıllık veriyle doğrudan sınanabiliyor | **Fransa akaryakıt 2007–**, **FuelWatch 2001–**, ANP 2004– (erişim yeniden denenecek), Tankerkönig 2014– (kayıt); Brent ve kur sistemde var |
| B | Önceden ilan edilen fiyatla alım zamanlaması | FuelWatch'ta yarının fiyatı yasa gereği bugünden biliniyor: "pencere"nin doğal deneyi | **FuelWatch** |
| C | Fiyat değişikliği → satış adedi | Akakçe stok vekili ve Reverb kalibrasyonu ile aynı soru, yıllarca geriye | **Online Retail II**, M5 (Kaggle kaydı) |
| D | Yorum sayısı → gerçek satış oranı | Türkiye'de önerilen "yorum artışı" vekilinin doğrudan kalibrasyonu | Olist (Kaggle, ticari olmayan lisans) |
| E | Yüksek enflasyonda fiyat değiştirme sıklığı | Arjantin, Türkiye'ye en yakın örnek | SEPA Zenodo arşivi 2016–2018 (43,9 GB; örneklem günler) |
| F | Arz miktarı şoku → toptan fiyat → dönüş süresi | Gerçekleşmiş miktar fiyatla birlikte | **Tayvan tarım halleri**, SIPSA, Tokyo |
| G | Üst zincir siparişi → tüketici elektroniği fiyatı (kamçı etkisi) | Raf modülündeki RAM/SSD kategorilerine bağlanıyor | **Tayvan ihracat siparişleri**, TWSE aylık ciro (geçmiş ayrıca), Kore 10 günlük ihracat (kayıt) |
| H | Açıklanmış kamu talebi → sözleşme | D3'ün gerçek karşılığı | **PNCP Brezilya**, **Dünya Bankası (428 bin ilan)**, OCDS |
| İ | Toptan gıda fiyatı → TÜFE gıda | Türkiye içi, günlük, 2016'dan | **İzmir hal**; İBB sunucudan engelli |

Önerilen sıra (karar): önce A + B (raf modülünün varsayımı; tamamen anahtarsız; Türkiye dışı ama aynı mekanizma), sonra C ve İ. Bu analizler 28 Aralık duraklamasındaki "kod yok" kuralına takılır mı? Kilitli makro ve raf modüllerine dokunmuyor, tek seferlik ve salt okuma; İbrahim'in onayıyla tarihsel analiz kapsamında yürütülmeli. Her test, en basit taban modele karşı ön kayıtla yapılır (Google Flu dersi).

Kayıt gerektirenler (her biri ~5–10 dakika insan emeği, ücretsiz): Kaggle (M5, Olist), Kore data.go.kr ve ECOS, KAMIS, Japonya e-Stat, Tankerkönig, WTO API, ChileCompra, EPİAŞ. Ücretli: Freightos FBX'in tam geçmişi, Keepa. Lisans uyarısı: Olist ticari olmayan (CC BY-NC-SA); türetilmiş veri satılamaz.

## 1 Aralık 2026 — Tarihsel testler ve sisteme eklenenler

Sonuçlar: docs/tarihsel_sonuclar_2026_12.md (ön kayıt: docs/on_kayit_tarihsel_2026_12.md).
- Pencere mekanizması (A3) üç ülkede geçti: Fransa +1,46, Batı Avustralya +1,19, Türkiye motorin +1,07 puan. Türkiye'de ayrıca zam/indirim asimetrisi (A2) anlamlı: zamlar 2 haftada ~%52, indirimler ~%20 yansıyor.
- Elektrik → sanayi üretimi (E) geçmedi; sinyal 2023'ten beri bozuk.
- M5 fiyat → satış (C) ölçüm hatası nedeniyle geçersiz; stok kesintisi ve tasfiye karışıklığı. Satış vekili kalibrasyonu Reverb'den yürür.

Sisteme eklenenler (kilitli makro modele dokunmaz):
1. Gölge karar defteri + bozulma alarmı — scripts/golge_defter.py, golge.yml (her gün 22:40), golge-veri dalı. Canlı sinyaller test motoruyla aynı kurallarla takip edilir; ≥ 20 örtüşmeyen kapanmış kayıtta canlı isabet geçmişten anlamlı düşükse Telegram bilgi notu.
2. Akaryakıt zam penceresi uyarısı — scripts/pencere_tr.py, pencere.yml (cuma 09:00), pencere-veri dalı. Ön kayıtla geçen kural birebir; her uyarının 2 hafta sonraki sonucu defterde.

Takvim:
- ~1 Ocak 2027: Reverb kalibrasyonu (30 gün) → satış vekili katsayısı (madde 5).
- ~26 Ocak 2027: Test D-TR (e-ticaret fiyat döngüsü; sepet 60 gün) — ön kaydı yazıldı.
- Ocak 2027: makro model ön kayıtlı testi (değişmedi).
- Sürekli: gölge defter ve akaryakıt penceresi canlı karnesi.

## 1 Aralık 2026 (öğleden sonra) — Sağlamlık

- Veri dalı koruması (scripts/veri_koruma.sh) 8 iş akışında: önceki veri çekilemezse iş durur; yazmadan önce veri öncekinin %90'ından (ana veritabanında %80) küçükse yazılmaz. Üretimde doğrulandı (veri 23,3 MB, firsat-veri, kuresel-veri).
- Sistem bekçisi (scripts/bekci.py, bekci.yml, her gün 10:15 TSİ): 7 otomatik işin son çalışması ve tazeliği, raf sepeti/Reverb/gölge defter son kayıt tarihleri, küresel modül hataları. Sorun varsa tek Telegram mesajı; pazartesi kısa sağlık özeti. İlk çalışmada PortWatch arızasını yakaladı.
- PortWatch: IMF 30 Kasım'da boğaz ve liman düzeyi günlük servisleri anahtara bağladı. Açık dünya ve bölge serilerine geçildi (pw_bolge.csv). Eski boğaz/liman verisi saklı.

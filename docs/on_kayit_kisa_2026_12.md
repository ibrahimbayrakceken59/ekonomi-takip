# Ön kayıt — kısa geri bildirimli mekanizmalar (K-KISA-1), 5 Aralık 2026

Bu dosya veri analizinden ÖNCE yazıldı. Yalnız `pm_yoklama.py` çalıştırıldı (biçim yoklaması: 1 pazar, analiz yok).
Keşif dönemi ≤ 2026-06 (model bilgi sınırı). Bekletme: 2026-07 – 2026-11, ayrı betikle ve yalnız bu dosya commit'lendikten sonra.

K-KRIPTO-1'den ders: orada 1 saatlik çözünürlük, yalnız Binance, taker maliyet ve öngörü tipi hipotezler vardı. Burada
(a) saniye/dakika çözünürlüğü, (b) iki piyasa arası fiyat farkı / bilgi yayılımı, (c) her fırsat için **tespit anında
gerçekten gerçekleşmiş bir işlem fiyatı** ve sonradan gerçekleşen sonuç kaydedilir.

## P — Polymarket kısa vadeli kripto "Up or Down" pazarları ↔ Binance spot

Mekanizma: pazar, pencere sonunda Chainlink fiyatı ≥ açılış fiyatı ise "Up" öder. Pencere içinde spot hareket ettikçe adil
olasılık değişir. Polymarket emir defteri spot'u gecikmeli izliyorsa, gerçekleşmiş taker alımlarının bir kısmı adil
olasılığın altında yapılmış olmalı. Polymarket'in Ocak 2026'da gecikme arbitrajını kısmak için dinamik ücret koyması bu
mekanizmanın var olduğunu düşündürüyor; soru ücret sonrası ne kaldığı.

Veri (keşif): 2026 Şubat–Haziran, her ayın 10'u ve 24'ü (10 gün, kural önceden sabit). 15 dk: BTC, ETH, SOL, XRP; 5 dk: BTC.
Her pazar için gamma'dan conditionId, sonuç (outcomePrices), ücret çizelgesi; data-api v2/trades'ten tüm taker işlemleri;
Binance spot 1 sn mumları (BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT; önceki gün dahil).

Model (parametrik, veriye uydurulmaz): K = pencere açılış saniyesinin Binance açılışı; S = işlemden en az 1 sn önce
bilinen son Binance kapanışı; σ = pencereden önceki 60 dk'nın 1 sn log getiri std'si; τ = kalan saniye.
q_Up = Φ(ln(S/K) / (σ√τ)), q_Down = 1 − q_Up.

Ücret (işlem başına pay başı): pazarın kendi çizelgesiyle iki formül hesaplanır, BÜYÜK olanı kullanılır:
eski `p·rate·(p(1−p))^exponent` ve güncel `feeRate·p(1−p)` (BTC 5/15 dk 0,05; diğer kripto 0,01). Ek kayma: 0,005 (yarım sent).

Gerçekleştirilebilir fiyat: yalnız gerçekleşmiş **taker BUY** işlemleri. Birisi o saniyede o fiyattan aldıysa satış emri
o fiyattan vardı. Strateji aynı fiyattan, en fazla o işlem büyüklüğü kadar (ve en fazla 100 $) alır. Bu bir ÜST SINIRdır:
aynı likidite için yarışırız ve biri bizden önce davranmıştır.

- **P1 (ana):** τ ≥ 30 sn, kenar = q − p − ücret − 0,005 ≥ 0,05 olan alımlar. Pay başı K/Z = 1{kazandı} − p − ücret − 0,005.
  Başarı ölçütü (keşif): pazar kümeli ortalama K/Z > 0, kümeli bootstrap t > 3, 5 ayın en az 4'ünde pozitif.
- **P2:** P1'in kenar eşikleri 0,02 / 0,10 ve varlık × vade kırılımları (tanımlayıcı, ayrı başarı iddiası yok).
- **P3 (vade sonu):** 5 ≤ τ < 30 sn, q ≥ 0,98 ve kenar ≥ 0,02. Chainlink–Binance farkı burada asıl risk; Binance
  kapanışının sonucu kaç pazarda yanlış tahmin ettiği ayrıca raporlanır.
- **P4 (kalibrasyon, ikincil):** Şubat–Mart'ta lojistik kalibrasyon (sonuç ~ z, τ), Nisan–Haziran'da P1 kuralı bu
  olasılıkla tekrar. Parametrik model yanlış kalibre ise P1 bunu gösterir, P4 düzeltir.
- Tanı: işlem fiyatı ile model olasılığının Brier skoru, τ dilimlerine göre (bilgi yayılım hızı).

Bekletme kuralı: keşifte P1 veya P4 ölçütü geçerse, aynı kural (eşikler değişmeden) 2026-07 – 2026-11 için aynı gün
kuralıyla çekilen veride bir kez test edilir; sicile o test kaydedilir.

## T — Binance içi TRY üçgen sapması ve dakika düzeyi bilgi yayılımı (ikinci iş)

- **T1:** d = ln(BTCTRY) − ln(BTCUSDT) − ln(USDTTRY), 1 dk. |d| > 3 × taker (0,30 %) + 0,06 % kayma olduğunda, BİR
  SONRAKİ dakikanın VWAP'larıyla (quote_hacim/hacim) üç bacak yapılırsa kalan kâr. Sıklık, büyüklük, kâr.
- **L1:** BTCUSDT vadeli 1 dk getirisi |r| ≥ 0,5 % olan dakikalardan sonra, 10 altcoin spot'un sonraki 1–5 dk getirisi
  (giriş: sonraki dakikanın VWAP'ı) taker 0,10 % × 2 + 0,04 % kayma sonrası.
Dönem: 2024-01 – 2026-06 keşif.

Gerçek işlem yok; harcama yok. Sonuç ne çıkarsa çıksın (negatif dahil) bu dosyaya ve sicile yazılır.

## Keşif sonucu (5 Aralık, P verisi geldikten sonra eklendi)
11,9 milyon taker alımı, 6.426 pazar, 10 gün. Model olasılığı ile pazar fiyatı ortalamada aynı kalibrasyonda (q kovası → isabet
≈ fiyat); pazar Brier'i her τ diliminde modelden iyi (τ<5 sn hariç). Ayrıntı: `docs/kisa_sonuc_2026_12.md`.
- P1: getiri/yatırım **+%2,56**, pazar-kümeli t 2,13, gün düzeyi t 1,90 (10 gün, 8 pozitif), 5/5 ay pozitif. Kontrol (tüm τ≥30
  alımlar): −%2,22. **Ön kayıtlı t>3 ölçütü GEÇMEDİ.**
- P3: −%1,9 (geçmedi). P4 (kalibre): +%0,96, t 0,54 (geçmedi).

## P1-H — bekletme doğrulama testi (sapma notu ile; veri çekilmeden önce yazıldı)
Sapma: ön kayıt bekletmeyi yalnız P1/P4 ölçütü geçerse öngörüyordu. P1 geçmedi; ancak 5/5 ay pozitif ve kontrolle fark ~4,8 puan
olduğu için tek bir doğrulayıcı test yapılıyor. Bedeli: LORD++ α harcaması. Kural P1 ile birebir aynı (eşikler, ücret, kayma, 100 $
tavan, S için 1 sn gecikme), değişiklik yok.
- Veri: 2026 Temmuz–Kasım, her ayın 1, 5, 9, 13, 17, 21, 25, 29'u (40 gün); 15 dk BTC/ETH/SOL/XRP + 5 dk BTC.
  Betik `pm_bekletme_a.py` / `_b.py` (gün kuralı önceden sabit).
- Ana istatistik: gün düzeyi getiri r_g = Σ K/Z / Σ yatırım (tüm P1 alımları, tüm pazarlar); H0: E[r_g] ≤ 0, tek yönlü t (df = gün−1).
  Geçer: p ≤ α_i (LORD++). Tanımlayıcı: varlık, fiyat kovası, ay kırılımı; pazar-kümeli bootstrap.
- Yorum sınırı: geçse bile bu bir ÜST SINIRdır (başkasının gerçekleşmiş taker alımını kopyalamak; o likiditeye bizden önce
  davranılmıştı). Gerçekleştirilebilirlik için ileri dönem defter (order book) kaydı ayrıca gerekir.

## K-CAPRAZ-1 — BtcTurk ↔ Binance aynı TRY paritesi, envanterli iki taraflı sapma (ön kayıt, 5 Aralık 2026 otonom oturum; veri çekilmeden)
Durum: **tarama** (keşif; LORD++ α harcamaz). Aday çıkarsa bekletme (2026-07 – 11) için ayrı doğrulayıcı ön kayıt + sicil, veri çekilmeden.
Betik: `scripts/tarihsel/capraz_btcturk.py` (veri çekme + analiz aynı dosyada, bu ön kayıtla aynı commit'te; sonradan değişirse yeni sürüm + gerekçe).
Körlük: BtcTurk verisi sistemde hiç çekilmedi; Binance BTCTRY/USDTTRY 1 dk mumları T1'de (2024-01 – 2026-06) kullanıldı, ama
BtcTurk tarafı olmadan bu sorunun sonuç değişkeni hesaplanamaz → körlük gerçek (D-veri-korlugu). Bekletme dönemi çekilmez.

**Mekanizma.** Türkiye'de TRY ile kripto alım-satımı iki ayrı havuzda yapılıyor (yerli lisanslı borsa BtcTurk; Binance TRY pazarı).
TRY giriş-çıkışı bankacılık saatleri/ortakları, borsa başına kullanıcı tabanı ve yerel talep şokları farklı. Sapma iki borsada
**önceden envanter** (her iki tarafta TRY + BTC) tutan biri için transfer beklemeden alınabilir: ucuzda al, pahalıda sat; sapma kapanınca
tersini yap. T1'den farkı: T1 aynı borsa içi üçgendi (aynı eşleştirme motoru, robotlar saniyede kapatıyor). Burada iki ayrı eşleştirme
motoru ve iki ayrı TRY rampası var; katalog 91 ("borsalar arası fiyat farkı — maliyet nedeniyle uygulanamaz") transferli sürüm için
yazılmış, ölçülmemiş bir yargıdır; envanterli sürüm transfer süresini ortadan kaldırır, yerine envanter (stok) riski ve sermaye bağlar.
**Neden kapanmamış olabilir:** iki borsada aynı anda hesap + TRY bakiyesi + API gerekir; yerli piyasa yapıcıları büyük olasılıkla
kapatıyor (beklenti: sapma ücretin altında). **Karşı taraf:** iki borsada geç kalan taker'lar. **Gerçekleştirme engelleri (ayrı):**
Türkiye'de yerleşik birinin Binance TRY pazarına erişim/hukuki durumu (Binance TR ayrı kuruluş), BtcTurk gerçek ücret kademesi,
TRY çekme ücretleri; bunlar testten bağımsız kontrol edilir, sonucu değiştirmez.

**Literatür (iki arama, 5 Aralık):** Makarov & Schoar (2020, JFE, "Trading and arbitrage in cryptocurrency markets"): ülkeler arası
büyük ve kalıcı primler (sermaye kontrolleri), **aynı ülke içindeki** borsalar arasında sapmalar çok daha küçük ve kısa ömürlü.
Türkiye'de BtcTurk↔Binance TRY sapmasını ölçen yayın bulunamadı (arama: "BtcTurk Binance TRY bitcoin price difference arbitrage";
yalnız borsa tanıtımları ve Kaiko'nun TRY hacim raporu). Beklenti bu yüzden düşük: ülke içi sapma ücretin altında olmalı.

**Seriler (tek tek, sırayla):**
1. Birincil: BTCTRY — BtcTurk `graph-api.btcturk.com/v1/klines/history` 1 dk, Binance `data.binance.vision` spot 1 dk aylık.
2. İkincil: USDTTRY — aynı kaynaklar. (Birincil karar BTCTRY'dedir; USDTTRY yalnız tanı ve ikinci aday.)
Yedek seçim kuralı: bir ay için BtcTurk 1 dk mum sayısı < %80 × 43.200 ise o ay dışlanır. Kalan ay < 6 ise 1 dk analiz yapılmaz,
yalnız 60 dk betimleme (aday kararı verilmez; sonuç "veri yetersiz"). BtcTurk API'si GitHub Actions'tan erişilemezse sonuç
"erişim yok" olarak yazılır, başka sembol/kaynak sonradan eklenmez.

**Tanımlar (betikte birebir):** yalnız iki borsada da işlem olan dakikalar (v>0). d_t = ln c_BtcTurk − ln c_Binance; m_t = önceki
1440 dakikanın medyanı (en az 720; t dahil değil); z_t = d_t − m_t. |z_t| > e iken açılır (pozisyon yokken), uygulama t+1..t+5
içindeki ilk ortak dakikanın (o+h+l+c)/4 fiyatı; kapanış |d_s − m_açılış| ≤ %0,1 ya da 1440 dk dolunca, yine sonraki ortak dakika.
Net = yön × (dx_açılış − dx_kapanış) − C. C birincil = 4 taker bacak = 2 × (%0,10 Binance + %0,20 BtcTurk) = %0,60 (ücretler
varsayım; gerçek kademe bekletmeden önce resmî sayfadan kontrol edilir). Duyarlılık C %0,35. Kötümser fiyat: alınan bacak dakikanın
tepesi, satılan dibi. Tek yön üst sınır (sapmayı yalnız açılışta yakalayıp envanteri bedava dengelemek) yalnız rapor.
Izgara: e ∈ {%0,6, %0,8, %1,2} × 2 sembol = 6 hücre.

**Aday ölçütü (her hücre, hepsi birden):** gün düzeyi t (olay günlerinin ortalama net'i üzerinden) > 3 (6 hücre için ≈ Bonferroni
tek yönlü %0,1 civarı); kötümser net ortalaması > 0; ≥ 30 olay günü; olay olan ayların ≥ %60'ında ay ortalaması pozitif.
Kapasite: açılış/kapanış dakikasındaki iki borsa TRY hacminin küçüğünün %10'u; yıllık TRY kapasite-ağırlıklı toplam raporlanır.

**Güç:** olay başı net sd ≈ %0,3 (sentetik deneme), gün başı ~1–5 olay. Gerçek ortalama +%0,10 ise: 200 olay günüyle se ≈ %0,02 →
beklenen t ≈ 5 (güç ≈ 0,95); 30 olay günüyle se ≈ %0,055 → t ≈ 1,8 (güç ≈ 0,1). Yani olay sıklığı düşükse test kör; sonuç
"olumsuz" değil "yetersiz" yazılır (olay günü < 30 ise).

**Ön inanç (sicile de yazıldı):** on_inanc 0,10 (BTCTRY'de en az bir e hücresi aday); on_etki: BTCTRY e %0,8 net ortalama ≈ −%0,3/işlem,
|z| %99'luk dilimi ≈ %0,3–0,5.

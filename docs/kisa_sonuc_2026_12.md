# Kısa geri bildirimli mekanizmalar — somut sonuçlar (K-KISA-1, 5 Aralık 2026)

Ön kayıt: `docs/on_kayit_kisa_2026_12.md`. Sicil: K-KISA-1-P, K-KISA-1-TL, K-KISA-1-P1H. Gerçek işlem ve harcama yok.

## Neden K-KRIPTO-1'in 24 başarısızlığı genellenemez
K-KRIPTO-1 yalnız **1 saatlik** Binance mumları, yalnız **taker** maliyet, yalnız **tek borsa** ve yalnız **tahmin** tipi hipotezlerle
çalıştı (fonlama taşıması, alt yetişmesi, baz geri dönüşü…). Dakika/saniye, defter, borsalar arası, tahmin piyasası, TRY pazarı
kapsam dışıydı. E7 (fonlama öncesi saat, +%0,083) yalnız maker maliyetiyle pozitifti; maker dolum olasılığı defter verisi
olmadan ölçülemez, bu yüzden "geçti" sayılamaz. Bu turda o boşluklar doğrudan test edildi.

## T1 — Binance içi BTCTRY ↔ BTCUSDT × USDTTRY üçgeni (2024-01 – 2026-06, 1,31 milyon dakika): YOK
- Sapma |d| medyan 1,5 baz puan, %99'luk dilim 7,5 bp, %99,9'luk 12,6 bp. Üç taker bacak + kayma = 36 bp.
- 36 bp'yi aşan dakika: 30 ayda **45** (16 gün). Bir sonraki dakikanın VWAP'larıyla uygulanınca ortalama **−31,6 bp**, %4'ü pozitif:
  sapma bir dakika içinde tamamen kapanıyor (kâr ≈ −maliyet).
- Neden yok: üç bacak aynı borsada, aynı eşleştirme motorunda; sapmayı saniyeler içinde kapatan robotlar var. Dakika çözünürlüğünde
  görülen sapma zaten kapanmış sapmadır. Daha yüksek çözünürlük ancak borsa içi gecikme yarışı demek: bizim kanalımız değil.

## L1 — BTC vadeli %0,5+ dakika sonrası 10 altcoin (1.314 olay): YOK
- Altcoinler BTC'nin hareketini **aynı dakika içinde** %0,73–0,97 alıyor. Sonraki dakika girişle ek yetişme: 1 dk +2,6 bp,
  5 dk +13 bp (t 1,87). Gidiş-dönüş maliyet 24 bp → net −11 ile −21 bp.
- Neden yok: yayılım dakika içinde bitiyor; kalan, maliyetin yarısı kadar bir momentum kuyruğu.

## P — Polymarket 5/15 dk kripto "Up or Down" ↔ Binance 1 sn (keşif, 10 gün, 11,9 milyon gerçekleşmiş taker alımı)
Her alım için: tespit anındaki **gerçekleşmiş işlem fiyatı**, o andan 1 sn önce bilinen Binance fiyatından model olasılığı, pazarın
kendi ücret çizelgesi (eski ve güncel formülden büyüğü) + 0,5 sent kayma, sonradan gerçekleşen sonuç (Chainlink).
- Pazar genelde verimli: fiyat kovaları isabet oranıyla örtüşüyor; pazarın Brier'i modelden iyi (son 5 sn hariç).
  Tüm alımların ortalaması ücret sonrası **−%2,2** (alıcılar topluca kaybediyor; maker'lar ve ücret kazanıyor).
- Model kenarı ≥ 0,05 olan alımlar (P1): **+%2,56** getiri/yatırım, 2,03 milyon alım, 5/5 ay pozitif
  (Şub +7,1, Mar +2,8, Nis +0,8, May +0,1, Haz +2,4). Pazar-kümeli t 2,13; gün düzeyi t 1,90 (8/10 gün pozitif).
  **Ön kayıtlı t>3 ölçütünü geçmedi.** Etki ucuz tarafta yoğun: fiyat <0,20 → +%29, 0,2–0,4 → +%8, 0,6 üstü ≈ +%0,4.
  Vade: 2–5 dk kala en güçlü (+%3,7, t 2,3); 5 dk'dan fazla kala ≈ 0.
- Vade sonu "kesin sonuç" alımları (P3): −%1,9. Binance kapanışı Chainlink sonucunu pazarların %1,9'unda ters gösteriyor;
  son saniyelerdeki "kesin" görünen fırsatlar bu baz riskine çarpıyor.
- Kalibre model (P4, Şub–Mar'da eğitilip Nis–Haz'da): +%0,96, t 0,54.
- Okuma: Ocak 2026 ücretinden sonra bile Polymarket defteri spot'un gerisinde kalan anlar var, ama kalan pay küçük, aylara göre
  azalıyor (Şubat'tan Mayıs'a) ve büyük kısmı ucuz (düşük olasılıklı) tarafta. Bu bir **üst sınır**: o fiyatlardan alan başka
  biri zaten bizden önce davranmıştı.

### P1-H bekletme (2026 Tem–Kas, 40 gün, 5,16 milyon alım, 26.369 pazar): GEÇMEDİ
- Gün düzeyi ortalama **−%1,52**, t −1,38, tek yönlü p 0,91 (19/40 gün pozitif). Havuz −%1,40; kontrol −%2,23.
- Aylar: Tem +1,3, Ağu +0,05, Eyl −2,8, Eki −2,5, Kas −4,3. Varlıklardan yalnız XRP pozitif (+%2,8, t 1,08).
- Ucuz taraf etkisi tersine döndü (fiyat <0,20 → −%5,0).
- Somut neden adayı: Binance kapanışının Chainlink sonucuyla uyumu keşifte %98,1 iken Temmuz %97,7, Ağustos'tan itibaren
  %89–93'e düştü. Modelin "adil olasılık" vekili sonuç kaynağından koptu; modelin gördüğü "kenar" büyük ölçüde model hatası.

### P-İLERİ canlı defter kaydı (5 Aralık, 45 dk, 6.360 anlık görüntü, 25 çözülmüş pazar)
- Spot okuması ile defter okuması arası gecikme medyan 0,6 sn; Up+Down en iyi satış toplamı ortalama 1,014 (≈1,4 sent spread).
- P1 kuralının o an **gerçekten satışta olan** fiyattan gördüğü 488 fırsat (10 sn tekilleştirilmiş; ortalama 261 pay mevcut):
  isabet %28,7, getiri/yatırım **−%23,8** (−3.476 $ / 14.621 $). Örnek küçük ve pazarlar ilişkili, ama yön bekletmeyle aynı.

### Hüküm (P)
Polymarket kısa vadeli kripto pazarlarında Binance tabanlı adil olasılıkla ücret sonrası kalıcı kenar **yok**. Keşifteki +%2,6
2026 ilk yarısına ait, sonra kayboldu; canlı defterde negatif. Kalan tek kanal Chainlink akışının kendisini (ücretli Data Streams)
gerçek zamanlı izlemek ve saniye altı gecikme yarışına girmek: altyapımız ve "ücretsiz" kısıtımızla uygun değil.

## Sıradaki adaylar (gecikme yarışı gerektirmeyen, saat–gün geri bildirimli)
1. Polymarket "Bitcoin/Ethereum above X on <tarih>" günlük pazarları ↔ Deribit opsiyonlarından türetilen olasılık
   (history.deribit.com süresi dolmuş opsiyon işlemleri). Ufuk saatler; saniye yarışı yok. Gerçekleşmiş Polymarket taker
   fiyatı + Deribit o anki işlem fiyatı, sonuç kayıtlı.
2. Binance BTCTRY ↔ BtcTurk BTCTRY (envanterli, transfer gerektirmeyen iki taraflı arbitraj): sapma dağılımı vs iki borsanın taker
   ücreti; BtcTurk geçmiş mum uç noktası Actions'tan denenecek.
3. E7 (fonlama öncesi saat) maker dolumu: Binance aggTrades ile "maker fiyatından dolum gerçekleşir miydi" testi.

## K-TREND-1 — "sert düşüşte short trenine binmek" (20 perp, 2022-01 – 2026-06; ızgara veriden önce sabit)
- 24 saatte %5/%8 düşüşten sonra short, 24/72 saat tutma: 4 hücrenin 4'ü negatif, işlem başı **−%0,44 ile −%1,04** (maliyet+fonlama
  sonrası), isabet %42–49. BTC tek başına da negatif. Sert düşüşün ardından ortalama olarak tepki yükselişi geliyor.
- Ayna (sert yükselişe long katılmak): ±%0,4, anlamlı değil.
- Günlük zaman serisi momentumu (7/30 gün): 20 sembolde yıllık +%13–17 ama t 0,5–0,7; 2025'te −%65'lik yıl var. Kanıt değil.

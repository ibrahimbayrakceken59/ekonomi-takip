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
- Sonraki: P1-H bekletme testi (2026 Tem–Kas, 40 gün, gün düzeyi t, LORD α ≈ 0,00086) ve P-İLERİ canlı defter kaydı
  (bizim için o anda gerçekten satışta olan fiyat ve miktar).

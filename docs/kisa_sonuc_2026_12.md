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

## K-TREND-2 — iki yönlü + stop, 10.000 $ sermaye (16 hücre, hepsi zarar)
```
20 sembol | stop %2, kâr al yok: 1700 işlem (2022-01→2026-06), long 959/short 741, isabet %16, işlem başı ort %-0.40 (long %-0.48, short %-0.31), çıkış: stop 1417, süre 283
   risk %1 (pozisyon sermayenin 0.50×'i): 10.000 $ → tüm dönem sonu 170 $ (yıllık %-59.6), en derin düşüş %-99 | 10 işlem sonra: medyan 9,715 $, kötü %5 8,930 $, iyi %5 11,031 $, zarar olasılığı %68 | 100 işlem sonra: medyan 7,644 $, kötü %5 5,667 $, iyi %5 11,608 $, zarar olasılığı %83
   risk %2 (pozisyon sermayenin 1.00×'i): 10.000 $ → tüm dönem sonu 1 $ (yıllık %-87.1), en derin düşüş %-100 | 10 işlem sonra: medyan 9,406 $, kötü %5 7,965 $, iyi %5 12,038 $, zarar olasılığı %68 | 100 işlem sonra: medyan 5,577 $, kötü %5 3,087 $, iyi %5 11,687 $, zarar olasılığı %87
20 sembol | stop %2, kâr al %4: 4704 işlem (2022-01→2026-06), long 2670/short 2034, isabet %32, işlem başı ort %-0.27 (long %-0.30, short %-0.22), çıkış: stop 3167, kâr al 1515, süre 21, stop-boşluk 1
   risk %1 (pozisyon sermayenin 0.50×'i): 10.000 $ → tüm dönem sonu 12 $ (yıllık %-77.6), en derin düşüş %-100 | 10 işlem sonra: medyan 9,787 $, kötü %5 9,209 $, iyi %5 10,719 $, zarar olasılığı %60 | 100 işlem sonra: medyan 8,642 $, kötü %5 6,956 $, iyi %5 10,651 $, zarar olasılığı %87
   risk %2 (pozisyon sermayenin 1.00×'i): 10.000 $ → tüm dönem sonu 0 $ (yıllık %-95.9), en derin düşüş %-100 | 10 işlem sonra: medyan 9,560 $, kötü %5 8,468 $, iyi %5 11,460 $, zarar olasılığı %60 | 100 işlem sonra: medyan 7,320 $, kötü %5 4,749 $, iyi %5 11,103 $, zarar olasılığı %88
20 sembol | stop %4, kâr al yok: 934 işlem (2022-01→2026-06), long 508/short 426, isabet %31, işlem başı ort %-0.14 (long %-0.13, short %-0.14), çıkış: stop 595, süre 339
   risk %1 (pozisyon sermayenin 0.25×'i): 10.000 $ → tüm dönem sonu 6,054 $ (yıllık %-10.6), en derin düşüş %-63 | 10 işlem sonra: medyan 9,815 $, kötü %5 9,238 $, iyi %5 11,139 $, zarar olasılığı %62 | 100 işlem sonra: medyan 9,593 $, kötü %5 6,655 $, iyi %5 13,261 $, zarar olasılığı %57
   risk %2 (pozisyon sermayenin 0.50×'i): 10.000 $ → tüm dönem sonu 2,628 $ (yıllık %-25.7), en derin düşüş %-87 | 10 işlem sonra: medyan 9,616 $, kötü %5 8,523 $, iyi %5 12,349 $, zarar olasılığı %62 | 100 işlem sonra: medyan 8,936 $, kötü %5 4,319 $, iyi %5 16,522 $, zarar olasılığı %59
20 sembol | stop %4, kâr al %8: 1496 işlem (2022-01→2026-06), long 798/short 698, isabet %35, işlem başı ort %-0.34 (long %-0.52, short %-0.14), çıkış: stop 922, kâr al 404, süre 170
   risk %1 (pozisyon sermayenin 0.25×'i): 10.000 $ → tüm dönem sonu 2,429 $ (yıllık %-27.0), en derin düşüş %-80 | 10 işlem sonra: medyan 9,841 $, kötü %5 9,262 $, iyi %5 10,698 $, zarar olasılığı %63 | 100 işlem sonra: medyan 9,038 $, kötü %5 7,325 $, iyi %5 11,107 $, zarar olasılığı %79
   risk %2 (pozisyon sermayenin 0.50×'i): 10.000 $ → tüm dönem sonu 453 $ (yıllık %-49.8), en derin düşüş %-97 | 10 işlem sonra: medyan 9,666 $, kötü %5 8,567 $, iyi %5 11,418 $, zarar olasılığı %63 | 100 işlem sonra: medyan 8,031 $, kötü %5 5,274 $, iyi %5 12,089 $, zarar olasılığı %80
yalnız BTC | stop %2, kâr al yok: 276 işlem (2022-01→2026-06), long 144/short 132, isabet %26, işlem başı ort %-0.25 (long %-0.17, short %-0.34), çıkış: stop 191, süre 85
   risk %1 (pozisyon sermayenin 0.50×'i): 10.000 $ → tüm dönem sonu 6,719 $ (yıllık %-8.5), en derin düşüş %-37 | 10 işlem sonra: medyan 9,867 $, kötü %5 9,080 $, iyi %5 10,823 $, zarar olasılığı %64 | 100 işlem sonra: medyan 9,336 $, kötü %5 7,629 $, iyi %5 10,699 $, zarar olasılığı %75
   risk %2 (pozisyon sermayenin 1.00×'i): 10.000 $ → tüm dönem sonu 4,112 $ (yıllık %-18.1), en derin düşüş %-64 | 10 işlem sonra: medyan 9,717 $, kötü %5 8,235 $, iyi %5 11,643 $, zarar olasılığı %66 | 100 işlem sonra: medyan 8,374 $, kötü %5 5,647 $, iyi %5 11,004 $, zarar olasılığı %80
yalnız BTC | stop %2, kâr al %4: 461 işlem (2022-01→2026-06), long 221/short 240, isabet %35, işlem başı ort %-0.18 (long %-0.17, short %-0.19), çıkış: stop 288, kâr al 139, süre 34
   risk %1 (pozisyon sermayenin 0.50×'i): 10.000 $ → tüm dönem sonu 6,299 $ (yıllık %-9.9), en derin düşüş %-43 | 10 işlem sonra: medyan 9,790 $, kötü %5 9,211 $, iyi %5 10,621 $, zarar olasılığı %59 | 100 işlem sonra: medyan 8,645 $, kötü %5 7,761 $, iyi %5 10,994 $, zarar olasılığı %82
   risk %2 (pozisyon sermayenin 1.00×'i): 10.000 $ → tüm dönem sonu 3,632 $ (yıllık %-20.3), en derin düşüş %-70 | 10 işlem sonra: medyan 9,565 $, kötü %5 8,471 $, iyi %5 11,254 $, zarar olasılığı %59 | 100 işlem sonra: medyan 7,338 $, kötü %5 5,918 $, iyi %5 11,840 $, zarar olasılığı %85
yalnız BTC | stop %4, kâr al yok: 229 işlem (2022-01→2026-06), long 125/short 104, isabet %43, işlem başı ort %-0.24 (long %-0.04, short %-0.47), çıkış: süre 129, stop 100
   risk %1 (pozisyon sermayenin 0.25×'i): 10.000 $ → tüm dönem sonu 8,597 $ (yıllık %-3.3), en derin düşüş %-19 | 10 işlem sonra: medyan 9,922 $, kötü %5 9,492 $, iyi %5 10,456 $, zarar olasılığı %64 | 100 işlem sonra: medyan 9,388 $, kötü %5 8,846 $, iyi %5 10,052 $, zarar olasılığı %93
   risk %2 (pozisyon sermayenin 0.50×'i): 10.000 $ → tüm dönem sonu 7,163 $ (yıllık %-7.2), en derin düşüş %-35 | 10 işlem sonra: medyan 9,826 $, kötü %5 9,002 $, iyi %5 10,909 $, zarar olasılığı %64 | 100 işlem sonra: medyan 8,677 $, kötü %5 7,735 $, iyi %5 9,960 $, zarar olasılığı %97
yalnız BTC | stop %4, kâr al %8: 282 işlem (2022-01→2026-06), long 143/short 139, isabet %42, işlem başı ort %-0.25 (long %-0.13, short %-0.37), çıkış: stop 131, süre 104, kâr al 47
   risk %1 (pozisyon sermayenin 0.25×'i): 10.000 $ → tüm dönem sonu 8,254 $ (yıllık %-4.2), en derin düşüş %-23 | 10 işlem sonra: medyan 9,946 $, kötü %5 9,318 $, iyi %5 10,454 $, zarar olasılığı %56 | 100 işlem sonra: medyan 9,266 $, kötü %5 8,781 $, iyi %5 9,699 $, zarar olasılığı %99
   risk %2 (pozisyon sermayenin 0.50×'i): 10.000 $ → tüm dönem sonu 6,570 $ (yıllık %-9.0), en derin düşüş %-43 | 10 işlem sonra: medyan 9,882 $, kötü %5 8,675 $, iyi %5 10,907 $, zarar olasılığı %56 | 100 işlem sonra: medyan 8,456 $, kötü %5 7,621 $, iyi %5 9,276 $, zarar olasılığı %99```

## K-TREND-3 — dinamik iki yönlü trend takibi (152 strateji, 20 perp, 2022-01 – 2026-11, 1,88 milyon işlem)
Ön kayıt `docs/on_kayit_trend_2026_12.md`; özet tablo `data/kazanc/trend3_ozet.csv`; olay `docs/olay_2026_12_03.md`.
- Çoklu test: OOS1'de BH %5 ile geçen **0**. IS'te en iyi 5 → OOS1'de 4'ü negatif (en küçük p 0,195). Pozitif beklenti: IS 66/152,
  OOS1 32/152, OOS2 38/152; üç dönemde de pozitif 12 (hepsi küçük, anlamsız; çoğu D55-4s-A ailesi).
- 1 s ailesi ort. −0,058 R (açık zarar), 4 s ailesi +0,026 R. ATR stop sabit %'den iyi (−0,006 vs −0,035 R). Risk/ödül 1:1 → 1:4:
  isabet %51 → %23, beklenti −0,051 → 0,000 R; OOS1'de hepsi ≈ −0,05 R.
- Filtreler (OI, alıcı payı, fonlama, hacim, BTC rejimi): hiçbiri iki doğrulama döneminde birden iyileştirmiyor.
- Rejim (tüm stratejiler ort.): yatay +0,05 R, ayı −0,15, boğa −0,07; düşük oynaklık +0,06, yüksek −0,12. Short tarafı 137/152'de
  long'dan iyi. Bunlar sonradan görülen örüntüler; doğrulanmamış.
- 1.000 $, %1 risk, toplam risk ≤ %5: 152 stratejinin son sermaye medyanı 179 $ (%75'lik 859 $, %90'lık 1.472 $).
  1.000 işlemde %25 kayıp olasılığı medyanı %83, %50 kayıp %50.
- Aynı mumda stop+hedef belirsizliği: iyimser varsayım ortalama yalnız +0,007 R ekliyor (sonucu değiştirmiyor).

## 2–4 Aralık olayı — hüküm
- Kurallar short sinyalini üretti: PB-1s 2 Ara 17:00 (59.824), D20-1s 3 Ara 01:00 (59.139), D20/D55-4s 3 Ara 11:00 (56.143).
  Erken girişler hareketli stopla +%9–10, trend bozulma çıkışıyla +%19–24 (5 Ara 02:59 değerlemesi). Dipten sonra gelen sinyaller
  (3 Ara 13:00, 16:00) tepkide −%1,6 … −%4,2.
- Aynı sinyal + aynı koşullar (ayı rejimi, OI artıyor, hacim > 1,5×) 2022–2026'da BTC'de 54 kez (D20-1s): ortalama −%0,06,
  isabet %30; 24 saat sonra düşüş sürdü %19, fiyat girişin üstüne döndü %59.
- Kaçırmanın nedeni: (1) sistemde canlı kripto sinyal hattı yok; (2) asıl neden, bu olayı yakalayan kuralların zaman içinde
  maliyet sonrası pozitif beklentisi gösterilemiyor. Canlı izleme olsaydı bu olay kazanılırdı, benzer 50+ olayda geri verilirdi.

## K-REJİM-1 ve 1b — koşula göre sinyal seçimi (ayrıntı: docs/olay_2026_12_03.md, ön kayıt docs/on_kayit_trend_2026_12.md)
```
K-REJİM-1b: bağımsız sinyal sayısı (2023-07 – 2026-11, tahminli) 150,614; adaylara göre: TEPKI-24s 101,677, PB-4s-A-TR 24,405, D20-4s-A-TR 13,554, D55-4s-A-TR 7,111, EMAX-4s-A-TR 3,867
Tepki adayı gerçek stopla: R < −1 oranı %3.1, en kötü R -1.32 (boşluk + maliyet)

Sinyal düzeyi (her sinyal bağımsız; portföy kısıtı yok): tümü / seçilen / atlanan ortalama R
  D20-4s-A-TR: n 13,554, seçilen %40 | -0.001 / +0.106 / -0.073
  D55-4s-A-TR: n 7,111, seçilen %36 | -0.043 / +0.063 / -0.102
  EMAX-4s-A-TR: n 3,867, seçilen %51 | +0.033 / +0.120 / -0.058
  PB-4s-A-TR: n 24,405, seçilen %43 | +0.010 / +0.089 / -0.049
  TEPKI-24s: n 101,677, seçilen %32 | -0.048 / +0.028 / -0.084
  hepsi: -0.032 / +0.053 / -0.078

Portföy 1b (sembol başına tek pozisyon, toplam risk ≤ %5, yön riski ≤ %3, nominal ≤ 3×; MTM):
  filtresiz: alınan işlem 2,631, 1.000 $ → 623 $ (yıllık %-12.9), MTM max düşüş %-56, alınan işlem ort net %-0.152
    sinyal 150,614 → alındı 2,631, sembolde açık pozisyon 35,001, toplam risk %5 96,817, yön riski %3 16,165, nominal 3× 0
  seçilen: alınan işlem 2,336, 1.000 $ → 1,754 $ (yıllık %+17.9), MTM max düşüş %-39, alınan işlem ort net %+0.099
    sinyal 53,289 → alındı 2,336, sembolde açık pozisyon 14,257, toplam risk %5 17,250, yön riski %3 19,446, nominal 3× 0
  seçilen portföyde alınan işlemler: isabet %46, ort net %+0.099, long 1048 / short 1288; strateji dağılımı: TEPKI-24s 1209, PB-4s-A-TR 692, D20-4s-A-TR 276, EMAX-4s-A-TR 150, D55-4s-A-TR 9
  seçilen yıllık getiri: 2023: %-14.5 2024: %+67.2 2025: %-15.1 2026: %+44.5
  aylık: pozitif ay 22/41, medyan %+2.5, en kötü %-10.9, en iyi %+26.5
  filtresiz yıllık: 2023: %-29.5 2024: %+4.5 2025: %-36.1 2026: %+32.4; pozitif ay 17/41
  10 alınan işlem pencereleri (2,327): medyan 999 $, %5 952, %95 1,071, zarar olasılığı %51
  100 alınan işlem pencereleri (2,237): medyan 1,030 $, %5 865, %95 1,230, zarar olasılığı %41
  1000 alınan işlem pencereleri (1,337): medyan 1,305 $, %5 985, %95 1,788, zarar olasılığı %7
  maliyet ×0.5: seçilen 3,502 $ (düşüş %-30) | filtresiz 1,258 $
  maliyet ×1.5: seçilen 1,143 $ (düşüş %-42) | filtresiz 368 $
  maliyet ×2.0: seçilen 714 $ (düşüş %-48) | filtresiz 264 $

Karşılaştırmalar (aynı portföy kuralı):
  (a) rastgele aynı sayı (200 tekrar): sinyal ort R -0.036 (seçici +0.053); portföy son sermaye medyan 565 $ [%5 333 – %95 929]; seçici 1,746 $ → rastgelelerin %0.0'i seçiciye eşit/üstün
  (b) oynaklık yüzdeliği < 0,5: sinyal 65,638, ort R -0.030; portföy 953 $ (düşüş %-40)
  (c) seçicinin saatlik net yön maruziyeti × 20 coin eşit ağırlıklı endeks: 1,320 $ (düşüş %-32); ortalama net maruziyet -0.03×, ortalama brüt 0.39×
  (d) filtresiz: 623 $

Dondurma etkisi (2025-01 – 2026-11): aylık yeniden eğitim seçilen R +0.096 (n 25,623) | 2024 sonunda dondurulmuş seçilen R +0.088 (n 25,768) | tümü -0.036; iki modelin karar uyumu %93```

### K-REJİM-1b ek ölçümler (madde 6 ve 10; strateji seçimi için kanıt değil)
```
(10) Seçici portföy (1b), stratejilere göre toplam net katkı ($; bileşik değil, işlem anındaki nominal × net):
              islem    kazanc  isabet  ort_net     pay
strat                                                 
D20-4s-A-TR     276   -6.6560  0.3297  -0.0024 -0.0089
D55-4s-A-TR       9   35.6614  0.3333  -0.0080  0.0478
EMAX-4s-A-TR    150  348.5150  0.4200   0.0049  0.4672
PB-4s-A-TR      692  637.5959  0.3714   0.0032  0.8548
TEPKI-24s      1209 -269.1857  0.5393   0.0000 -0.3609
  trend toplam +1015 $ (1127 işlem) | tepki toplam -269 $ (1209 işlem) | toplam +746 $

(6) Tepki sinyalleri (tarihsel, bağımsız): 101,677; v2'nin yakalayabildiği (sinyal kapanışı 4 s çalıştırma saatinde) %24.8; seçilenlerde %25.0. Yakalanan seçilen ort R +0.036 | kaçan seçilen +0.026
  seçilen tepki, giriş 0 saat gecikmeli: ort R +0.026 (fonlama hariç, n 32,812)
  seçilen tepki, giriş 1 saat gecikmeli: ort R +0.018 (fonlama hariç, n 32,812)
  seçilen tepki, giriş 2 saat gecikmeli: ort R +0.011 (fonlama hariç, n 32,812)
  seçilen tepki, giriş 3 saat gecikmeli: ort R +0.004 (fonlama hariç, n 32,812)```
Rastgele karşılaştırma 500 tekrar (ön kayıt): medyan 532 $, %5 295 – %95 926 $; hiçbiri seçiciye ulaşmadı.

### K-REJİM-1b keşif karşılaştırmaları (A, B) ve 1.746/1.754 mutabakatı — keşif, doğrulama kanıtı değil
```
A) Portföy alt kümeleri (seçilen sinyaller, 1b kuralları, MTM; KEŞİF — sonradan seçilmiş alt kümeler kanıt değil)
  5 strateji (mevcut): sinyal 53,289, alınan 2,336 → 1,754 $ (yıllık %+17.9, MTM düşüş %-39); maliyet ×1,5 1,143 $, ×2 714 $ | yıllar 2023:-14% 2024:+67% 2025:-15% 2026:+45%
      atlama: alındı 2,336, sembolde açık pozisyon 14,257, toplam risk %5 17,250, yön riski %3 19,446, nominal 3× 0
  4 trend: sinyal 20,477, alınan 1,267 → 2,359 $ (yıllık %+28.5, MTM düşüş %-34); maliyet ×1,5 1,676 $, ×2 1,157 $ | yıllar 2023:-16% 2024:+65% 2025:-10% 2026:+90%
      atlama: alındı 1,267, sembolde açık pozisyon 4,423, toplam risk %5 4,919, yön riski %3 9,868, nominal 3× 0
  PB + EMAX: sinyal 12,495, alınan 1,178 → 2,029 $ (yıllık %+23.0, MTM düşüş %-32); maliyet ×1,5 1,447 $, ×2 989 $ | yıllar 2023:-14% 2024:+57% 2025:+11% 2026:+35%
      atlama: alındı 1,178, sembolde açık pozisyon 2,402, toplam risk %5 3,424, yön riski %3 5,491, nominal 3× 0
  yalnız tepki: sinyal 32,812, alınan 1,874 → 722 $ (yıllık %-9.1, MTM düşüş %-45); maliyet ×1,5 575 $, ×2 454 $ | yıllar 2023:-24% 2024:-9% 2025:+14% 2026:-9%
      atlama: alındı 1,874, sembolde açık pozisyon 13,114, toplam risk %5 5,407, yön riski %3 12,417, nominal 3× 0
  Boşalan kapasite: 4 trend portföyü 5'liden 391 ek trend işlemi aldı (bunların toplam katkısı +863 $, ort net %+0.61); 5'lide alınıp 4'lüde alınmayan trend işlemi 251 (katkı +583 $)
  Ek trend işlemlerinin yıllara göre katkısı: 2023:-156$ 2024:+257$ 2025:+154$ 2026:+608$

B) Skor büyüklüğü – gerçekleşen R (walk-forward tahminleri, örneklem dışı)
  D20-4s-A-TR: Spearman +0.028; gerçekleşen/tahmin eğimi +0.55; beşte birler (tahmin→gerçekleşen R): -0.37→-0.18 -0.14→-0.04 -0.04→+0.00 +0.04→+0.03 +0.17→+0.19
  D55-4s-A-TR: Spearman +0.056; gerçekleşen/tahmin eğimi +0.45; beşte birler (tahmin→gerçekleşen R): -0.38→-0.22 -0.15→-0.12 -0.06→+0.00 +0.02→+0.05 +0.14→+0.07
  EMAX-4s-A-TR: Spearman +0.028; gerçekleşen/tahmin eğimi +0.59; beşte birler (tahmin→gerçekleşen R): -0.27→-0.15 -0.09→+0.01 +0.00→+0.03 +0.09→+0.12 +0.21→+0.15
  PB-4s-A-TR: Spearman +0.014; gerçekleşen/tahmin eğimi +0.44; beşte birler (tahmin→gerçekleşen R): -0.27→-0.14 -0.11→-0.05 -0.03→+0.05 +0.05→+0.15 +0.16→+0.05
  TEPKI-24s: Spearman +0.108; gerçekleşen/tahmin eğimi +0.77; beşte birler (tahmin→gerçekleşen R): -0.11→-0.09 -0.07→-0.13 -0.03→-0.08 +0.01→+0.03 +0.07→+0.03
  Seçilenler içinde (skor>0): Spearman -0.055; stratejiler arası: D20-4s-A-TR ort skor +0.103, ort R +0.106 | D55-4s-A-TR ort skor +0.094, ort R +0.063 | EMAX-4s-A-TR ort skor +0.123, ort R +0.120 | PB-4s-A-TR ort skor +0.099, ort R +0.089 | TEPKI-24s ort skor +0.050, ort R +0.028
  Aynı saatte birden fazla seçilmiş sinyal olan saat oranı: %66.5 (sinyallerin %91.1'i)
  öncelik mevcut (strateji adı sırası): 1,701 $ (yıllık %+16.8, düşüş %-34), alınan 2,324
  öncelik ham skor sırası: 1,234 $ (yıllık %+6.3, düşüş %-35), alınan 2,391
  öncelik strateji içi ölçekli skor sırası: 1,160 $ (yıllık %+4.4, düşüş %-38), alınan 2,399
  öncelik rastgele (100 tekrar, kapanış özkaynağı): medyan 1,499 $ [%5 993 – %95 2,086]

Mutabakat: kapanış özkaynağı (tüm işlemler kapandıktan sonra, son çıkış 2026-12-02) 1,745.93 $ = 1.000 + Σ nominal×net (+745.93). MTM serisinin 30 Kasım 23:00 değeri 1,754.26 $ = 1.000 + o ana kadar kapanan 2334 işlem (+711.96) + açık 2 pozisyonun değerlemesi (+42.30). Açık pozisyonların sonradan gerçekleşen katkısı +33.97 $. Fark = açık pozisyonların 30 Kasım değerlemesi − sonradan gerçekleşen değerleri.```

## K-CAPRAZ-1 — BtcTurk ↔ Binance aynı TRY paritesi (v1.1, eleştiri kritik 1 düzeltildikten sonra; ayrıntı docs/capraz_ozet_v1_1.txt)
- BTCTRY (BtcTurk 1 dk kapsamı yeterli 12 ay): her eşikte negatif (net −%0,21 … −%0,38/işlem, 4 taker bacak %0,60 sonrası).
- USDTTRY: |sapma| ≥ %0,8 olduğunda orta fiyatla +%0,21/işlem (38 olay, 25 gün, 13/14 ay pozitif), ≥ %1,2'de +%0,52 (13 olay). Ama dakikanın kötü
  ucunda doldurulunca negatif (−%0,15 / −%0,04), olay günü ön kayıtlı 30'un altında; kapasite yılda ~5–8 bin TL. **Aday yok.**
- v1.0 kodundaki işaret hatası USDTTRY e %0,8 kötümser değerini +%0,07 gösteriyordu; düzeltilmiş değer −%0,15.

## K-AKIS-1 — profesyonel/algoritmik işlemci yöntemleri (16 yöntem + 5 kombinasyon, 40 test, 586 bin olay; ayrıntı docs/akis_rapor_2026_12.txt)
- **Hiçbiri maliyet sonrası geçmedi** (BH 0/40). Çoğunda brüt getiri ≈ 0, net ≈ −10…−30 baz puan (gidiş-dönüş maliyet 16 bp).
- Gerçek veriyle ölçülenler: taker akışı/CVD [akış] negatif; açık pozisyon + tasfiye vekili [OI] OOS'ta negatif; emir defteri dengesizliği [defter]
  1 s ufukta brüt ≈ +2 bp, net −14 bp — literatürdeki etki saniye ölçeğinde, bizim gecikmemizde yok.
- Mum türevi yöntemler (süpürme, kırılım, yeniden test, CHoCH, FVG, emir bloğu, POC) ya sıfır ya negatif. Saatlik kırılım devamı ve yeniden test
  açık negatif: saatlik ölçekte kırılımlar ortalamada geri dönüyor. Sahte kırılım 24 s en yakın (OOS p 0,037) ama net yine −4 bp.
- Emilim tanımı 30 ayda 2 olay üretti (test edilemedi); tanım ön kayıt gereği gevşetilmedi.
- Çıkış yöntemleri (hareketli stop, kademeli kâr alma) ön kayıt gereği test edilmedi: zayıf girişi çıkışla kurtarma araması yapılmadı.

### Düzeltme ve notlar (5 Ara, GPT incelemesi)
- **Skor sıralama hatası:** k_rejim_1b_ab.py negatif skorları metne çevirip sıraladığı için pozitif skorlarda küçük skor önce geliyordu (0,10/0,30/0,90 ile
  yeniden üretildi; tests/test_sira.py). Düzeltilmiş sayısal sıralama, aynı değerleme tarihinde (30 Kasım MTM):
  mevcut sıra 1.701 $ | ham skor (yüksek önce) 1.326 $ | strateji içi, yalnız geçmiş aylarla ölçeklenmiş skor 1.246 $ | rastgele sıra (100) medyan 1.488 $
  [%5 1.097 – %95 2.126]; mevcut sıra rastgele dağılımın %79'luk diliminde. **Yüksek skora öncelik vermek yardımcı olmuyor**, rastgeleden kötü.
- **K-AKIS-1 hücre sayısı:** teorik 42 hücrenin 2'si K1 (süpürme + emilim) — 0 olay, **veri yetersiz**; emilim tek başına 30 ayda 2 olay (test edilemedi).
- **İki ölçüt:** raporlanan net getiri tüm işlemlerin ortalaması; test istatistiği eşit ağırlıklı günlük ortalamalardan. Bazı satırlarda işaretlerin
  farklı olması bundan (ör. VWAP IS: işlem ortalaması −15,8 bp, gün-t +2,2 — olayların çok olduğu günler negatif).
- **Trend seçicisinin 2025'i:** sinyal düzeyinde seçilen trend sinyalleri 2025'te de pozitif (+0,060 R); portföy kaybı yol ve kuyruk bağımlılığı (ayrıntı
  /tmp çıktısı docs/rejim1c_2025.txt). Ayrı ileri deney K-REJIM-1c-ILERI açıldı.

## K-AKIS-2 — tam işlem sistemleri, 1 dk veri (BTC/ETH/SOL, 33.724 işlem; ayrıntı docs/akis2_rapor_2026_12.txt)
Giriş + teyit + yapısal stop + yarı kâr alma + hareketli stop + iptal + rejim, tek parametre setiyle önceden tanımlandı.
- **10 testin hiçbiri geçmedi.** Maliyetten ÖNCE bile ortalama R ≈ 0 ya da negatif: süpürme dönüşü −0,07 R, kırılım + akış + OI + yeniden test −0,07 R,
  sahte kırılım −0,005 R, tasfiye boşalması −0,11 R. Yapısal stoplar dar (medyan %0,6–1,1) olduğu için %0,16 maliyet işlem başına 0,18–0,33 R ediyor;
  net −0,24 … −0,40 R. 1.000 $ portföyler sıfıra yakın eriyor. Rejim filtresi (R1) sonucu değiştirmiyor.
- Emilim (S3) 47 ayda 1 işlem üretti: veri yetersiz.
- 5 dk gecikme duyarlılığı çalıştırılmadı: sıfır gecikmeyle bile brüt kenar yok.

### Düzeltmeler (5 Ara, GPT 15:52)
- K-AKIS-2 v1.1: günlük σ artık yalnız tamamlanmış günlerden (önce günün kapanışı aynı gün içinde kullanılıyordu); S5 hedefi girişte geçilmişse işlem
  açılmıyor (534 işlem düştü); yarı kâr alma sonrası fonlama yarım pozisyonla. Sonuç değişmedi: 0/10, tüm sistemler negatif.
- 2025 için doğru ifade: "en düşük trend verimliliği" (0,17); en oynak yıl değildi (oynaklık %42, 2024 %53).
- 4 trendli portföyde işlem sırası: 2.359 $ rastgele sıraların %91'lik diliminde; 200 rastgele sıranın medyanı 1.951 $ (%5 1.427, %95 2.530, en düşük 1.205);
  hiçbiri 1.000 $'ın altına inmedi.

## K-KESİT-1 — coinler arası ekonomik mekanizmalar (haftalık, piyasa-nötr; ayrıntı docs/kesit_rapor_2026_12.txt)
- Aday yok. Fonlama kesiti (en yüksek fonlamalı 5 coin short, en düşük 5 long) 2025–26'da haftalık net +%1,19 (t 2,55, BH geçti) ama 2022–23'te
  belirgin zarar (IS −%0,47/hafta). Kalabalık kaldıraçlı pozisyonların sonradan kötü performansı (K-REJİM seçicisinde de fonlama katsayısı hep negatifti)
  2024 sonrası belirginleşmiş olabilir; ya da şans. Ayrı ileri test açıldı.
- Anormal hacim (ilgi) iki dönemde de pozitif ama anlamsız (IS +%0,80/hafta p 0,06; OOS +%0,30 p 0,26).
- Momentum, kısa vadeli tersine dönüş, BTC'den arındırılmış artık tersine dönüş, baz kesiti ve şok yayılımı: dönemler arasında işaret değiştiriyor, kenar yok.

## K-KESİT-2 (keşif, 5 Ara 2026) — fonlama kesiti, trend ilişkisi, kaldıraç

Doğrulama iddiası yok; tümü keşif. Rapor: `docs/kesit2_rapor_2026_12.txt`, betik: `scripts/kazanc/k_kesit2.py`.

- **Getiri kaynağı fonlama değil fiyat.** OOS net +1.19 %/hf = fiyat +1.15 + fonlama +0.18 − maliyet. Yüksek/düşük fonlama farkı yalnızca ~0,2 bp/8s. IS'de (2022–23) aynı yapı −0.47 %/hf: fiyat −0.64.
- **Rejim tersine dönmesi:** düşük fonlamalı long − yüksek fonlamalı short farkı 2022 −1.04, 2023 −1.32, 2024 +0.36, 2025 +0.93, 2026 +1.41 %/hf. Ayı/toparlanma döneminde kalabalık (yüksek fonlamalı) coinler daha iyi gitti; 2024 sonrası kalabalık coinler geride kaldı.
- **Piyasa nötrlüğü:** eşit nominal hâliyle β −0.15, ρ −0.27 (hafif short eğilimli). Beta-nötr sürüm IS −0.42, OOS +1.42 %/hf. Kalabalık bileşimi (fonlama+bazis z) IS −0.04, OOS +0.91.
- **Likidasyon:** tek coinde en kötü haftalık ters hareket medyan %20, %95'lik %46, maksimum %131. İzole kaldıraçta likidasyona uğrayan hafta payı: 1× %0,8, 2× %4,1, 3× %16, 5× %51.
- **Trend seçici ile ilişki (177 hafta):** korelasyon +0.10; BTC'nin en kötü %10 haftasında trend +6.5, fonlama +3.8 %. Trend yıllık +29.6% Sharpe 0.94 DD −26%; fonlama +9.7% Sharpe 0.44 DD −62%; 50/50 +22.8% Sharpe 0.90 DD −40%.
- **Kaldıraç:** trend tam Kelly 2.8× (yarım 1.4×). Trend 2×: yıllık +53%, DD −48%, 2 yılda %50 kayıp olasılığı %7; 3×'te %25. Volatilite hedefli trend Sharpe 1.19, DD −20%.
- **1 yıllık bootstrap:** trend 1× medyan +30% (1.000→1.297 $, 10.000→12.967 $), en kötü %10 −9%, zarar olasılığı %18. 50/50 2× medyan +46%, en kötü %10 −39%.
- **Karar:** uygulanabilir aday trend seçici, 1–1,4× (yarım Kelly), tercihen volatilite hedefli. Fonlama kesiti rejime bağlı; M4 ileri testi sonuçlanmadan kaldıraç gerekçesiz. Pozisyon başına ≥3× izole kaldıraç likidasyon riski nedeniyle reddedilir. 2025–26'ya dayanan rakamlar sonradan seçilmiştir.
- **Opsiyon verisi:** Deribit herkese açık API'si Actions'tan erişilebilir (DVOL 2022'den beri saatlik, vadesi geçmiş enstrümanlar, history.deribit.com geçmiş işlemler + IV). Opsiyon araştırması bir sonraki adım (ön kayıtla).

## K-KESİT-2 v1.1 düzeltmeleri (5 Ara 2026, GPT incelemesi)
- Likidasyonda sıfır ağırlıklı coinler dışlandı, mum uçları kullanıldı: izole 3× %18,7, 5× %51,6 hafta (v1: %16 / %51). Mark fiyat kullanılmadı (son fiyat fitilleri daha uç → muhafazakâr).
  Çapraz teminatta (brüt 2k×) k ≤ 2 likidasyon yok, k = 3'te 2/246 hafta.
- Beta: eşit nominal −0,15; bacak ölçekli beta-nötr (Σwβ = 0, Vasicek büzme) −0,08; strateji betası hedge'li +0,00 → IS −0,16, OOS +1,07 %/hf. Getiri betadan kaynaklanmıyor.
- **Birim hatası:** fonlama farkı sinyali saatlik ortalamadır (ödemeler arası sıfırlar dahil). 8 saatlik fark 1,2–2,9 bp (v1'de 0,2–0,4 bp yazılmıştı). Fonlama getirisi hesabı zaten gerçek ödemelerden; değişmedi.
- Devir kayan ağırlıklara göre: 1,76 (v1 1,64), maliyet %7,3/yıl. Fonlama kesiti düşüşü: haftalık −%69, saatlik −%72, saatlik uç −%74.
- Oynaklık hedefi: %37'lik sonuç haftalık getiriyi çarpma yaklaşımıydı. Ortalama kaldıraç 0,83×; kaldıraç > 1,4 haftaların payı %6. 8 haftalık tahmin gürültülü
  (tahmin/gerçekleşen medyan 1,09) ve sistemin doğal oynaklığı %33 → %20 hedef tutturulamadı. Üst sınır 1,4×: %34,2, düşüş −%19; üst 1×: %31,7, −%17 →
  fayda kaldıraçtan değil, yüksek oynaklıkta küçülmeden.

## K-BOYUT-1 (keşif) — gerçek kronolojik motorda boyutlandırma
Rapor: `docs/boyut_rapor_2026_12.txt`, `docs/uygulama_rapor_2026_12.txt`. Ölçek k geçmiş veriyle; risk, toplam/yön riski ve nominal tavanı k ile ölçeklenir; saatlik kapanış ve fitil MTM.
- Sabit 0,5× 1.616 $ (−%19) · 1× 2.359 $ (−%34) · 1,4× 2.991 $ (−%43) · 2× 3.970 $ (−%57) · 3× 5.062 $ (−%70, 2 yılda %50 düşüş olasılığı %58).
- Oynaklık %20: 2.020 $, −%20 (haftalık yaklaşımın %37'si gerçek motorda %22,8). Oynaklık %30 üst 1,4×: 2.847 $, −%31, Sharpe 1,02 — en iyi risk/getiri, fark küçük ve seçim sonrası.
- Yarım Kelly (genişleyen tahmin): 1.016 $ — tahmin hatası; reddedildi. Düşüşe göre azaltma: 1.573 $ — reddedildi.
- Çapraz teminat likidasyonu 3×'e kadar hiç yok. İşlem içi en büyük ters hareket %13,8; izole 5×'te likidasyon yok, 10×'te %1,1.
- **Uygulanabilirlik:** orijinal çıkış stopu her 4 saatte günceller. Borsa trailing stopuyla (girişte sabit oran): 1.707 $; maliyet ×2'de 698 $.
- Karar ve erken karar analizi: `docs/karar_2026_12_05.md`.

## K-OPSİYON-0 (kapı testi)
Rapor: `docs/opsiyon0_rapor_2026_12.txt`. Kısa ATM straddle, günlük delta hedge, IV = DVOL (ve DVOL−2).
- BTC: VRP +6,4 puan; net +%1,35 S/ay (Sharpe 1,10), yarı 2 +%0,69; DVOL−2'de yarı 2 +%0,23, 2026 ≈ 0. En kötü ay −%16 S. Kapı GEÇTİ (yalnız BTC).
- ETH: yarı 2 negatif, GEÇMEDİ. Long opsiyon: son 7 gün DVOL artışı sonrasında kısa straddle en iyi → RV > IV öngörüsü yok.
- Değerlendirme: prim daralıyor. Asgari kontrat 0,1 BTC (~4.200 $ dayanak) ve −%16'lık kuyruk ayı nedeniyle 1.000 $ için uygun değil. Gerçek
  fiyatlı işlem-düzeyi çalışma yalnız 10.000 $ ölçeğinde ve sınırlı riskli yapılarla (kanat alımı) anlamlı. Öncelik: trend pilotundan sonra.

## K-BOYUT-1 v1.1 (5 Ara 2026, GPT incelemesi) — düzeltilmiş muhasebe
- Not (6 Ara, eleştiri 05-2 küçük 4): sicildeki `K-BOYUT-1` satırının `not` alanı v1.0 (hatalı) sayılarını taşır (2.359 $, −%34, 1,4× 2.991 $); sicil düzeltilemez, geçerli değerler bu bölümdekilerdir.
- Çıkış saatinde çift sayım: gerçekleşmemiş getiri çıkış saatinden önce biter, gerçekleşen çıkış saatinden başlar. Dondurulmuş 1b motorunda (ileri testler)
  bu hata MTM düşüşünü etkiliyor; motor DEĞİŞTİRİLMEDİ, etkisi ölçüldü: sabit 1× aynı işlemlerle düşüş −%34 → −%28,8.
- Likidasyon: sembol MMR (BTC %0,4, ETH %0,5, diğer %1,5 muhafazakâr), çapraz: fitil özkaynağı ≤ Σ nominal × MMR; izole: Binance formülü
  LP = E(1 ∓ 1/L)/(1 ∓ MMR). Sonuç: çapraz 3×'e kadar likidasyon yok; izole 3×/5× 0, 10× %1,3, 20× %26 işlem.
- **MTM özkaynakla boyutlandırma sonucu büyük ölçüde değiştirdi:** sabit 1× 2.359 $ → 1.550 $ (düşüş −%45); 1,4× 1.923 $; 2× 1.700 $;
  oynaklık %30 üst 1,4× 3.474 $ (−%31). Başlangıç tarihi 0–28 gün kaydırılınca da (gerçekleşen 2.359–2.559 $, MTM 1.550–1.695 $) fark sürüyor.
  Neden: sınırlı risk bütçesine hangi işlemlerin girdiği. Ortak 922 işlem ort +0,066 R; yalnız gerçekleşen-boyutta alınan 345 işlem +0,141 R,
  yalnız MTM-boyutta alınan 427 işlem +0,011 R. Yani portföy sonucu işlem seçim yoluna çok duyarlı; tek bir backtest rakamı (2.359 $) olduğundan kesin görünüyordu.
  Her iki kural da uygulanabilir (cüzdan bakiyesi / marj bakiyesi). Ön kayıtlı 1b kuralı cüzdan bakiyesidir; sanal aşama onu kullanır.
- İşlem düzeyi: alınan işlemlerin ort net R'si +0,05 (MTM) / +0,09 (cüzdan), sd 1,6 R, maliyet 0,065 R/işlem. Avantaj küçük, gürültü büyük.

## E-SANAL-1 başlatıldı (5 Ara 2026)
Ön kayıt `docs/on_kayit_sanal_2026_12.md`. Motor `scripts/sanal_islem.py` + `src/sanal/motor.py` (birim testler: sim_tek ve v3 isaret ile birebir),
değerlendirme `scripts/sanal_degerlendir.py`, iş akışı `sanal_islem.yml` (v3 bitince), veri dalı `sanal-islem-veri`.
Uçtan uca test (geçici klasör): giriş (OKX defter yürüyüşü, Binance miktar adımı), 1 dk stop tarama, çıkış dolumu, OKX fonlaması, Binance perp arşivi eşliği çalıştı.
Kanıt notu: 100 işlemde standart hata ≈ 0,17 R → küçük avantaj kanıtlanamaz; karar kuralı zarar testi + şüpheci önselle sonsal olasılık.

## E-SANAL-1 s1.1 (5 Ara 2026, canlı veriden önce; GPT incelemesi)
Çıkış maliyeti tahmin etiketli + kötümser sınır; giriş öncesi dakikalar iz süren stopa girmiyor; girişten sonraki boşlukta stoptan dolum varsayılmıyor;
eksik dakika (kapsama < %95 → bekle; 24 s sonra 4 s yedek), kısmi dolum, başarısız mark/fonlama sorguları yönetiliyor; CR1 kümeli se (eşit olmayan haftalar,
birim testli; s1.0 formülü yanlıştı); önsel duyarlılık tablosu; P2 oynaklık hedefli izleme portföyü (ayrı defter `data/sanal_islem/oyn30`).
Entegrasyon testinde aynı yapay BTC pozisyonu s1.0'da stoptan (−1,10 R), s1.1'de dakika açılışındaki boşluktan (−1,63 R; kötümser −2,45 R) kapandı.
Test: `docs/sanal_entegrasyon_testi_s1_1.txt`. Birim test: 96 (sanal motor 12).

## Kısa geri bildirimli fırsat taraması (5–6 Aralık gece; GPT 23:07 isteği)
| Aday | Sonuç | Kanıt |
|---|---|---|
| Dolar/TL vadeli ile sentetik TL mevduatı | Avantaj yok: 31 Aralık vadeli 52,13 / spot ~50,9 → yıllık ~%30–32; VİOP döviz kazancı bireyde %10 stopaj, döviz alımında binde 2 vergi. Mevduat 3 ay ort. %42,5 × (1 − 0,175) ≈ %35 net | foreks, TCMB/fintables, Borsa İstanbul vergilendirme sayfası |
| BIST 30 spot + endeks vadeli satış (vergisiz sentetik TL) | Avantaj yok: 1 Ara %2,9 / 30 gün (~%35 yıllık), 3 Ara ~%31,5; mevduat net ~%35 ile aynı; sepet kurma maliyeti eklenince negatif | borsagundem, endeks24 kapanışları |
| Halka arz (F13, doğrulanmış) | Mekanizma geçerli ama **Eylül 2026'dan beri arz yok**; 2026 arzlarının çoğu bugün arz fiyatının %40–70 altında → R1 (tavan bitince sat) disiplini şart | halkarz.com, borsa.doviz.com |
| Kripto fonlama taşıması | K-KRIPTO-1'de zaten negatif; tekrarlanmadı | sicil |
| BtcTurk yeni listeleme primi (K-LİSTE-1) | Aday değil: prim dakikalar içinde kapanıyor, 2025–26'da yok | `docs/on_kayit_liste_2026_12.md` sonuç |

## 6 Aralık gece: neden pozisyon yok, kısa zaman dilimi tanısı, K-NÖTR-1
- **Canlı sistemde pozisyon olmamasının nedenleri:** (sinyal) 5 Ara'da 4 trend stratejisi 20 coinde yalnız 08:00 mumunda 3 tetik üretti, 12:00 ve 20:00 mumlarında 0;
  (model) 3 tetiğin 2'si seçildi (TRX D55 short, NEAR EMAX short), 1'i reddedildi; (teknik) sanal motor 14:19 UTC'de başladı → 08:00 sinyalleri ön kayıt gereği alınmadı;
  GitHub 16:07 zamanlanmış çalışmasını başlatmadı (16:00 mumu kayboldu); v3 20:14'te ilk kapanışta `fon_durum` sütun türü yüzünden çöktü → v3.2.1 düzeltmesi, elle çalıştırma başarılı.
  Yedek zamanlama (aynı mumu 34 dk sonra işleyen ikinci cron) önerildi; iş akışı değişikliği otomatik izin denetiminde reddedildi → kullanıcı onayı bekliyor.
- **Kısa zaman dilimi tanısı (K-TREND-3, 1,88 milyon işlem):** 1 s ATR: brüt +1,8 bp/işlem, maliyet 19,7 bp → sorun **tahmin gücü** (maker ücretle bile maliyet > brüt).
  4 s ATR: brüt 18,9 bp ≈ maliyet 19,6 bp; ham sinyalin brüt kenarı dönemle çöküyor: 2022–24 35 bp, 2025–26/6 −5,5 bp, 2026/7–11 +3 bp. Hedefi geniş çıkışlar (R4, TB)
  daha iyi → kenar kuyruklarda. Giriş zamanlaması ana neden değil (sıfır gecikmeyle sonraki mum açılışında bile 1 s'de kenar yok).
- **K-NÖTR-1:** vade bazı, çapraz borsa anlık fark ve fonlama farkı — üçünde de aday yok (yukarıdaki ön kayıt sonuç bölümü).

## Yöntem denetimi (6 Ara 02:00–04:00): hangi başarısızlık gerçek, hangisi yavaşlığımızdan?
| Mekanizma | Çözünürlük / gecikme | Hüküm | Kanıt |
|---|---|---|---|
| 1 s trend | sonraki mum açılışı (sıfır gecikme) | **Gerçek avantaj yok** | brüt +1,8 bp, maliyet 19,7 bp |
| BtcTurk listeleme primi | 1 dk; aktarma varsayımı 30–60 dk | **Gerçek yok** — önceden konumlanma (aktarma yok) ile de negatif | ilk dk satış medyan −%0,31, ilk 15 dk −%0,45; ilk dk hacmi medyan 13 bin TL |
| Borsalar arası fonlama farkı | 8 s (ödeme sıklığı) | Gerçek yok | işlem başı fonlama +%0,064 < maliyet %0,20 |
| Uç fonlama taşıması | tüm ödemeler | Küçük ama gerçek (+%0,30/olay); koşul 2025–26'da oluşmadı | K-KOŞUL-1 E |
| Uç baz | 1 s → 1 dk | **Hız kaynaklı:** fırsat ~1 dk sürüyor; 2 dk gecikmeyle yok | K-HIZ-1 B |
| Tasfiye sonrası tepki | 1 s → 1 dk | Saatlik "söndü" yargısı **yanlıştı**; dakikada 2025–26 pozitif ama seyrek, kanıt zayıf | K-HIZ-1 L |
| Çapraz borsa anlık fark | 30 sn görüntü | Bizim ulaşabileceğimiz hızda yok; saniye altı farklar HFT alanı | K-NÖTR-1 B |
| Polymarket | 1 sn | Hız yarışı: avantaj < 5 sn'de | K-KISA-1 |
| Önceden limit emirle uç prim (6 büyük coin) | 1 dk, önceden konulmuş emir | Hız çözülüyor ama koşul seyreldi: 2022–23 +%1,2…2,3, 2025–26 −%0,8. **Not (eleştiri 06 küçük 3):** dolum, o dakikanın endeksine göre prim yükseğiyle sayıldı, fiyat ise önceki dakika endeksinden; endeks o dakikada düştüyse fiyat emre hiç ulaşmamış olabilir → 2022–23 sayıları iyimser olabilir. E-HIZ-3 bu hatayı içermez (dolum gerçek işlem fiyatıyla). | K-HIZ-2 |

## E-HIZ-3 başlatıldı (6 Ara 2026 03:24 TSİ ön kayıt; İbrahim/GPT onayı 03:17)

**Kapsam**
- Önceden konulmuş vadeli satış limit emri ve spot koruma, OKX'teki 544 USDT vadeli sözleşmenin tamamında, 72 saatlik sanal deney.
- Pencereler 6 Ara 04:00 UTC – 9 Ara 04:00 UTC; rapor 9 Ara ~08:20 UTC'de.

**Kurallar**
- Dolum garantisi yok:
  - temel: yalnız emir fiyatının üzerinde gerçekleşen hacim sayılır;
  - kötümser: o hacmin %25'i ve son işlem anı.
- Emir fiyatı bir önceki dakikanın endeks kapanışından belirlenir. Emir yalnız-yapıcıdır.
- Koruma, gerçek spot işlemlerinin en yüksek fiyatından 5 / 60 / 120 / 300 saniye gecikmeyle kurulur.
- Spot karşılığı olmayan coinler ayrı gösterilir; likidite önceden süzülür, sonradan denetlenir.
- Maliyetler: fonlama, komisyon ve kapanış maliyeti (çıkış dakikasının en kötü fiyatı) dahil.
- Portföy: 1.000 $, 20 slot, kronolojik; ayrılan sermaye pozisyon kapanana kadar tekrar kullanılmaz.

**Ön eleme ölçütü:** ≥ 20 işlem, ≥ %0,3 ortalama, ≥ %60 isabet ve kötümser kolun ortalaması > 0. Bu yalnız ön elemedir, kârlılık kanıtı değildir.

**Kod:** `scripts/hiz3.py`, `.github/workflows/hiz3.yml`, veri dalı `hiz3-veri`.

## Araştırma gündemi (açık; GPT 6 Ara 03:17)

**Önceden bilinen zorunlu piyasa akışları** henüz incelenmedi:
- endeks ekleme ve çıkarmaları: BIST 30/100 dönemsel değişimleri, MSCI Türkiye, kripto endeks ve ETF yeniden dengelemeleri;
- vadeli ve opsiyon uzlaşmaları: VİOP ay sonu, Deribit cuma 08:00 UTC, CME aylık;
- token kilit açılışları;
- fon yeniden dengeleme takvimleri;
- BIST'te tavan/taban sınırının ertesi güne taşıdığı birikmiş talep.

**Ortak özellik:** zamanı önceden bellidir. Bu yüzden sürekli izleme altyapısı gerektirmez; yalnız olay penceresinde çalışan kısa işler yeterlidir.

**Sıra:** E-HIZ-3 sürerken ön kayıtla tek bir tarihsel tarama yapılır. En kolay veri BIST endeks değişimleri ve Deribit vade sonudur.

## K-SIKLIK-1 (6 Ara akşam, GPT 19:12): işlem sıklığı – net kazanç (eleştiri 06-2 sonrası düzeltilmiş)
**Hüküm:** hiçbir sıklık artırma alternatifi karar kuralını geçmedi; sıklık artırılmaz.
- Model süzgecini kaldırmak, strateji eklemek, 1 saatlik zaman dilimi ve risk sınırlarını gevşetmek: hepsi OOS'ta zarar.
- P1 kuralının OOS +%70'i gerçek OOS değil: aday ve model bu dönem görülmüşken seçildi. Yalnız göreli karşılaştırma içindir.
- Sıklığı sınırlayan, sinyallerin aynı anda ve aynı yönde kümelenmesi. Redlerin yarısı yön riski sınırından, %24'ü toplam riskten, %20'si aynı coindeki açık pozisyondan.
- Kazancın düşme nedeni merdivene göre değişiyor:
  - Model eşiği gevşetilince: iyi işlemlerin yerinden edilmesi.
  - Strateji eklenince: eklenen işlemlerin maliyeti ancak karşılaması ve maliyet artışı.
- Ayrıntı: `docs/siklik_rapor_2026_12.txt`; düzeltme bölümü: `docs/on_kayit_siklik_2026_12.md`.

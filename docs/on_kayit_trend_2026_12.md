# Ön kayıt — kısa vadeli trend takibi ailesi (K-TREND-3), 5 Aralık 2026

Bu dosya veri analizinden ÖNCE yazıldı. K-TREND-1/2 (sert harekete sabit süre katılma) sonuçları biliniyor; bu aile ayrıdır
(dinamik giriş/çıkış). Yeni altyapı yok: mevcut 1 s perp verisi + K-KRIPTO-1 bekletme betiği + Binance metrik arşivi.

## Dönemler (parametre seçimi ile doğrulama ayrı)
- **IS (seçim):** 2022-01 – 2024-12. **OOS1:** 2025-01 – 2026-06 (veri zaten indirildi ama bu aile için hiç bakılmadı).
- **OOS2 (bekletme):** 2026-07 – 2026-11, `kripto_bekletme.py` ile bu dosya commit'lendikten SONRA çekilir.
- 3–4 Aralık 2026 olayı yalnız olay incelemesidir; hiçbir stratejinin kanıtı sayılmaz.

## Strateji ızgarası (tamamı raporlanır)
Evren: K-KRIPTO-1'in 20 USDT-M perp sözleşmesi. Zaman dilimleri: 1 s ve 4 s (1 s'den türetilir). Her kural iki yönlü (long+short).
- **Girişler (4 × 2 zaman dilimi = 8):** D20 (kapanış önceki 20 mumun en yükseğini/düşüğünü kırar), D55, EMAX (EMA12 × EMA48
  kesişimi), PB (trend devamı: EMA20>EMA50 ve kapanış>EMA50 iken mum EMA20'ye değip üstünde kapanır; short ayna).
  Giriş: sinyal mumunun ardından gelen mumun açılışı. Sembol başına aynı anda tek pozisyon.
- **Stoplar (2):** F = sabit % (1 s: %2, 4 s: %4), A = 2 × ATR14 (oynaklığa göre).
- **Çıkışlar (7):** kâr al R ∈ {1; 1,5; 2; 3; 4} (en çok 200 mum), TR = hareketli stop (3 × ATR, en uç fiyattan), TB = trend bozulması
  (D: ters yönde yarı uzunlukta kanal kırılımı; EMAX: ters kesişim; PB: kapanışın EMA50'yi ters kesmesi). Hepsinde ilk stop geçerli.
  → 8 × 2 × 7 = **112 temel strateji.**
- **Koşullu filtreler (8 giriş × 5 = 40)**, yalnız önceden sabitlenmiş kanonik çıkış A + TR ile: V (sinyal mumu hacmi > 20 mum ort.
  × 1,5), FU (long yalnız son fonlama ≤ %0,01, short yalnız ≥ %0,01: kalabalığın tersi), TK (alıcı hacim payı long > 0,55 / short
  < 0,45), BT (yalnız BTC 4 s EMA50/EMA200 yönünde), OI (son 24 s açık pozisyon artışı; yalnız metrik verisi olan 6 sembolde).
- **Aile büyüklüğü: 152.**

## Maliyet ve gerçekçilik
Her yön: taker %0,05 + yarım makas %0,01 + kayma %0,02. Stop çıkışında ek %0,05 kayma; mum stop'un ötesinde açılırsa açılıştan çıkış.
Fonlama gerçek oranlarla. Aynı mumda hem stop hem hedef görülürse **stop** sayılır (kötümser); iyimser varsayımla fark ayrıca raporlanır.

## Sermaye
1.000 $ başlangıç; işlem başı risk o anki sermayenin %1'i (ayrıca %0,5 ve %2 duyarlılık); açık pozisyonların toplam riski en çok %5,
toplam nominal en çok 3×; sınır doluysa sinyal atlanır. Bileşik. Düşüş kapalı işlem sermayesinden ölçülür.
10 / 100 / 1.000 işlem: gerçek kronolojik sıradaki TÜM ardışık pencereler. %25 / %50 kayıp olasılığı: 20 işlemlik bloklarla
durağan blok bootstrap (10.000 yol). Rejim: girişte BTC 30 g getirisi (> +%10 boğa, < −%10 ayı, arası yatay) ve BTC 30 g
oynaklığı (son 1 yıl medyanının üstü/altı). Long ve short ayrı.

## Çoklu test ve karar kuralı
- Her stratejinin OOS1 net beklentisi (R) için haftaya kümeli tek yönlü t; 152 strateji üzerinde Benjamini–Hochberg %5.
- IS'te net beklentisi en yüksek 5 strateji (seçim yalnız IS ile) → OOS1 ve OOS2'de Bonferroni α = 0,05/5.
- "Kenar var" demek için: IS seçimi + OOS1 Bonferroni + OOS2'de pozitif beklenti. Biri doğrulanırsa sicile ayrı doğrulayıcı
  kayıt açılır (LORD++). Hiçbiri doğrulanmazsa sonuç olduğu gibi yazılır.

## 3–4 Aralık olay incelemesi
Binance 1 dk perp/spot (BTC), 5 dk açık pozisyon/long-short oranı/taker hacmi (metrik arşivi), fonlama, haber yayın saatleri
(kaynaklı). Her aşamada "o an bilinen" bilgi; hangi kural ne zaman sinyal üretirdi; giriş, stop, çıkış ve maliyet sonrası sonuç.
Aynı koşulların (aynı kural sinyali + aynı fonlama/OI/hacim durumu) geçmişteki tüm örnekleri ve sonraki seyirleri.

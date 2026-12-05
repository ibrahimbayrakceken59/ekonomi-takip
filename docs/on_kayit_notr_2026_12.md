# K-NÖTR-1 — Yön tahmini gerektirmeyen korunmuş pozisyonlar (ön kayıt, 6 Aralık 2026 ~01:20 TSİ; veri çekilmeden)

Tür: tarama (keşif). Üç aile; her birinde **gerçekleştirilebilir fiyat** (o anki defterde 1.000 $ için yürüyüş: alımda satış tarafı, satımda alış tarafı) ve taker ücreti.
K-KRIPTO-1 E1'den (tek borsada spot al + perp sat, fonlama taşıması) farkı: (A) vadesi sabit, getirisi girişte kilitlenen vade bazı; (B) aynı sözleşmenin farklı
borsalardaki anlık fiyat farkı; (C) aynı coinin iki borsadaki perp fonlama **farkı** (iki perp, ters yönde; spot yok). Erişim: GitHub Actions'tan engelsiz herkese açık
uç noktalar (OKX, Gate, Bitget, MEXC, Deribit; Binance yalnız arşiv). Binance/Bybit canlı uç noktaları engelli — dolanılmaz.

## A — Vade bazı (cash-and-carry, vadeye kadar tut)
Spot al (OKX spot, satış tarafı yürüyüşü) + aynı coinin vadeli sözleşmesini sat (OKX/Deribit vadeli, alış tarafı yürüyüşü). Vadeye kadar tutulur; vadede uzlaşma.
Kilitli yıllık getiri = (F_bid,yürüyüş / S_ask,yürüyüş − 1 − maliyet) × 365 / gün. Maliyet: spot taker %0,10 giriş + %0,10 çıkış, vadeli taker %0,05 giriş + uzlaşma %0,05.
Engel: USD risksiz getiri %5 (USDT/USDC getiri ürünleri ve kısa vadeli ABD faizi civarı; muhafazakâr). **Aday:** vadesi ≤ 120 gün bir sözleşmede net kilitli getiri ≥ %10 yıllık
(engel + 5 puan) ve 1.000 $ yürüyüşte doluluk tam. Ters yön (spot sat + vadeli al) yalnız betimsel (spot ödünç gerektirir).

## B — Anlık çapraz borsa perp fiyat uyumsuzluğu
20 coin × {OKX, Gate, Bitget, MEXC} perp, 1.000 $ yürüyüşlü en iyi alış/satış; 20 görüntü, 30 sn arayla (~10 dk). Uygulanabilir fark = (A'da sat yürüyüşü − B'de al yürüyüşü) / orta.
Gidiş-dönüş maliyet: 4 taker × %0,05 + 2 kayma payı %0,02 = %0,24. **Aday:** görüntülerin ≥ %1'inde fark > %0,24 olan bir (coin, borsa çifti) ve aynı çiftte farkın
≥ 3 ardışık görüntüde sürmesi (aktarma/eşzamansızlık gürültüsü değil).

## C — Borsalar arası fonlama farkı (iki perp, ters yön)
Veri: 2026-09-01 – 2026-11-30 (OKX fonlama geçmişi ~3 ay); OKX, Gate (fonlama geçmişi) ve Binance (arşiv) aynı 20 coin; 1 s kapanışlar (perp) aynı borsalardan.
Kural (her 8 saatlik pencerede): iki borsa arasında son 3 ödemenin yıllıklandırılmış fonlama farkı ≥ θ (θ ∈ {%20, %40}) ise yüksek fonlamalı borsada short, düşükte long
(eşit nominal); fark işareti değişince ya da son 3 ödeme ortalaması θ/2 altına düşünce kapanır. P&L = alınan − ödenen fonlama − 4 taker (%0,20) − kapanıştaki
borsalar arası fiyat farkının açılıştakine göre değişimi (1 s kapanışlarla). Getiri iki bacağın teminatı (2 × nominal) üzerinden. Aile büyüklüğü 2 (θ).
**Aday:** θ = %20'de işlem ≥ 20, net ortalama > 0, işlemlerin ≥ %60'ı pozitif, sermaye üzerinden yıllık net ≥ %10.

## Ortak
Aday çıkarsa: ayrı sanal deney (E-NÖTR-1), aynı fiyat ve maliyet tanımlarıyla, OKX/Gate/Bitget herkese açık verisiyle; gerçek emir yok.
Aday çıkmazsa: neden somut olarak gösterilir (fark yok / maliyete gidiyor / kalıcı değil). Türkiye'den bu borsalara erişim ve borsa riski ayrıca not edilir.

## Sonuç (6 Aralık 2026 ~02:40 TSİ; `docs/notr_rapor_2026_12.txt`, `scripts/kazanc/k_notr.py`) — **ÜÇ AİLEDE DE ADAY YOK**
- **A (vade bazı):** OKX'te USDT uzlaşmalı vadeli yok (yalnız kripto teminatlı); Deribit BTC/ETH vadelileri **ters yapıda** (piyasa düşüşte): BTC 25 Ara orta baz yıllık −%5,7,
  29 Oca −%2,5, 26 Mar −%0,2; ancak Haz/Eyl 2027 +%1,9/+%2,3. Gerçekleştirilebilir (spot satış tarafı, vadeli alış tarafı, %0,30 maliyet) net yıllık en iyi +%1,2 → %5 engelin
  çok altında. Ters taşıma (spot sat + vadeli al) yalnız elinde BTC/ETH tutan için anlamlı; ödünç spot yok → kapsam dışı.
- **B (çapraz borsa anlık fark):** 1.600 (coin, borsa, görüntü) → 6.320 yönlü çift gözlemi. 1.000 $ yürüyüşle uygulanabilir fark medyan −%0,044 (karşı tarafların makasını
  geçmek zararlı), %99 dilimi %0,089, en büyük %0,135 (BNB MEXC>Bitget). Eşiği (%0,24) aşan gözlem **0**. Orta fiyat farkı medyanı %0,017 — kâğıt üstü fark bile maliyetin onda biri.
- **C (fonlama farkı):** 60 (coin, borsa çifti) serisi, 273 pencere. Fark yıllık |ortalama| medyanı %4,9 (en büyük TRX OKX–Gate %14). θ %20: 60 işlem, işlem başı fonlama geliri
  +%0,064 ama 4 bacak maliyeti %0,20 → net −%0,136, pozitif %10. θ %40: 9 işlem, net +%0,01. Fark kısa sürüyor (ortalama 1,5 gün) ve maliyeti karşılayacak kadar büyük değil.
- Okuma: büyük borsalar arası fiyatlama bu ölçekte (1.000 $, taker) sıkı; fonlama ve baz farkları düşüş piyasasında küçük. Yön tahmini gerektirmeyen bu üç mekanizma şu an para
  üretmiyor. Sanal deney açılmaz. Koşul değişirse (boğa piyasasında yüksek pozitif baz/fonlama) A ve C yeniden ölçülebilir: betikler hazır, veri tek çalışmada çekiliyor.

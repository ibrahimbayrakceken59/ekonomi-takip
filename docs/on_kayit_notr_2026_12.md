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

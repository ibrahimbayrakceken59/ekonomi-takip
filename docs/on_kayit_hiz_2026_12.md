# K-HIZ-1 — Saatlik çözünürlüğün gizleyebildiği iki mekanizmanın dakika çözünürlüğünde yeniden ölçümü (ön kayıt, 6 Aralık 2026 ~02:40 TSİ; veri çekilmeden)

Gerekçe (yöntem eleştirisi): K-KOŞUL-1'de uç baz (B) ve tasfiye imzalı tepki (L) saatlik mum + 1 saat gecikmeyle sınandı. Bu iki olay dakikalar içinde gelişir;
"2025–26'da söndü" ve "uç baz bir saatten kısa" sonuçları çözünürlük sınırı olabilir. Burada yalnız bu ikisi, **2 dakika gecikmeyle** (gerçek zamanlı ama HFT olmayan
bir uygulayıcının ulaşabileceği hız) yeniden ölçülür. Tür: tarama, aile 6. Diğer başarısız mekanizmalar (1 s trend, K-LİSTE önceden konumlanma dahil, fonlama farkı,
uç fonlama) çözünürlükle ilgisiz olduğu için tekrarlanmaz (gerekçe: `docs/kisa_sonuc_2026_12.md`, 6 Ara bölümü).

## L-dk — Tasfiye imzalı 5 dakikalık hareket (BTC, ETH, BNB, SOL, XRP, DOGE; OI 5 dk Binance metrics; perp 1 dk Binance arşivi; 2022-01 – 2026-11)
Olay: 5 dk'lık OI kovasında perp getirisi ≤ −%2,5 (L−) ya da ≥ +%2,5 (L+) VE aynı kovada OI ≥ %1 düşüş. Kontrol: aynı hareket, OI değişimi > −%0,2.
İşlem (ters yön): kova bitişinden 2 dk sonraki dakikanın açılışı ± %0,10 kayma; h ∈ {15, 60} dk sonra açılışta ∓ %0,10; taker %0,16 → toplam ~%0,36.
Aynı coinde pozisyon süresince yeni olay alınmaz. Aile 4.

## B-dk — Perp primi uç (Binance premiumIndexKlines 1 dk, 20 coin, 2022-01 – 2026-11)
Olay: 1 dk prim endeksi kapanışı ≥ θ (θ ∈ {%0,5, %1,0}). İşlem: spot al + perp sat; giriş 2 dk sonraki dakika kapanışındaki prim (yaklaşım: prim endeksi =
perp − endeks spot); çıkış prim ≤ %0,1 olan ilk dakika kapanışı ya da 24 saat. P&L ≈ giriş primi − çıkış primi − %0,50 maliyet (fonlama 24 s içinde ihmal; rapor).
Aile 2. Aday çıkarsa gerçek spot ve perp 1 dk fiyatlarıyla doğrulanır.

## Aday ölçütü
L: n ≥ 30, net ort ≥ %0,5, pozitif ≥ %55, 2025–26 ortalaması > 0, olay − kontrol > 0. B: n ≥ 30, net ort ≥ %0,3, pozitif ≥ %60, 2025–26 ortalaması > 0.
Aday çıkarsa 24–72 saatlik sanal deney (E-HIZ-1): her 4 saatlik çalışmada son 4 saatin OKX 1 dk mum + 5 dk OI geçmişiyle olaylar sonradan tespit edilir ve aynı
2 dk gecikmeli kuralla sanal işlenir (gerçek zamanlı altyapı gerektirmez; gerçek uygulama için hızlı yürütücü ayrı karar).

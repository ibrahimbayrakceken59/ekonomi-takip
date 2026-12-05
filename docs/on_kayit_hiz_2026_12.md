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

## Sonuç (6 Aralık 2026 ~04:00 TSİ; `docs/hiz_rapor_2026_12.txt`) — ADAY YOK, ama iki önceki yargı düzeltildi
- **B-dk (uç prim):** 1 dk çözünürlükte prim ≥ %0,5 olayları bol (n 2.545) ama eşik üstünde medyan **1 dakika** kalıyor; 2 dk sonra giriş primi ortalaması %0,02.
  θ %1,0'da ortalama +%0,28 (uç olaylar), medyan −%0,29, pozitif %38. Hüküm: fırsat var ama saniye altı yürütme gerektiriyor → bizim kanalımız değil (K-KOŞUL-1'deki
  "bir saatten kısa" doğruydu; gerçek süre ~1 dk).
- **L-dk (tasfiye imzalı 5 dk hareket):** L− h15 +%0,20 (pozitif %54, kontrol −%0,06, fark +0,27); L− h60 +%0,20 (kontrol +%0,55 daha iyi). 2025–26'da L− h15 +%0,95 (n 47),
  h60 +%1,92 (n 45). **K-KOŞUL-1'in saatlik verideki "2025–26'da söndü" sonucu çözünürlük kaynaklıydı ve geri çekilir**; ancak olay seyrek (6 coinde ~2/ay), isabet %52–54
  ve kontrol farkı tutarsız → aday değil, 24–72 saatte geri bildirim üretemez.
- L+ (sert yükseliş sonrası short) her çözünürlükte zararlı.

---
# K-HIZ-2 — Önceden konulmuş limit emirle uç prim yakalama (ön kayıt, 6 Aralık 2026 ~04:15 TSİ; hesap kodu sonuç görülmeden)
Gerekçe: K-HIZ-1 B-dk, primin ~1 dk sürdüğünü ve 2 dk gecikmeli **piyasa emriyle** yakalanamadığını gösterdi. Hız yarışı yerine önceden konumlanma: perp'te
endeks × (1 + θ) seviyesinde **duran satış limit emri** (maker); prim sıçrayınca dolar, ardından spot alınarak korunur, prim kapanınca iki bacak kapatılır.
Tür: tarama, aile 2 (θ ∈ {%0,75, %1,5}). Veri: Binance perp 1 dk + prim endeksi 1 dk (BTC, ETH, BNB, SOL, XRP, DOGE; 2022-01 – 2026-11).
- Endeks (spot vekili) I = perp kapanış / (1 + prim kapanış). Dolum: m dakikasında prim **yükseği** ≥ θ → satış F = I(m açılışı yaklaşık: önceki dakika kapanış endeksi) × (1 + θ)
  (dakika içi endeks yükselişi dolum fiyatını artırırdı → muhafazakâr).
- Koruma: m+1 dakikası kapanışında spot al (I × (1 + %0,05 kayma)); dolumla koruma arası endeks hareketi zarara dahil (ters seçim riski).
- Çıkış: prim kapanışı ≤ %0,1 olan ilk dakika (en erken m+2) ya da 24 s: perp al (kapanış × 1,0005), spot sat (I × 0,9995).
- Maliyet: perp maker %0,02 + perp taker %0,05 + spot taker %0,10 × 2 = %0,27, artı yukarıdaki kaymalar. Coin başına pozisyon süresince yeni dolum yok.
- Bilinen iyimserlik: kuyruk önceliği (o seviyede başka emirler) ve prim endeksinin "etki fiyatı" tanımı (son işlem değil) dolumu abartabilir → aday çıkarsa
  canlı sanal deneyde OKX gerçek işlem verisiyle (o dakikada bu fiyatın üstünde işlem gerçekleşmiş mi) doğrulanır.
- Aday: n ≥ 30, net ort ≥ %0,3, pozitif ≥ %60, 2025–26 ortalaması > 0.

## K-HIZ-2 sonuç (6 Aralık 2026 ~04:30 TSİ; `docs/hiz2_rapor_2026_12.txt`) — ADAY DEĞİL
Önceden konulmuş limit emir hız sorununu çözüyor: θ %0,75'te n 1.223, net +%1,18 (pozitif %71); θ %1,5'te n 332, +%2,31 (pozitif %80). Ancak olayların %94'ü 2022–23'te
(θ %0,75: 2022 n 593, 2023 n 487, 2024 n 71, 2025 n 43, 2026 n 29) ve son dönem negatif (2025–26: −%0,82 / −%0,89). En kötü işlem −%34: dolum ile koruma arasındaki
1 dakikada endeksin sert ters hareketi (ters seçim). Okuma: 2022–23'teki uç prim sıçramaları (LUNA, FTX dönemi, daha ince defterler) artık nadir; mekanizma "hız" değil
"koşul" sorunu. Olası veri yöntemi değişikliği (Binance prim endeksi hesabı) dışlanmadı.

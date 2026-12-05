# K-KOŞUL-1 — İstisnai koşullarda tetiklenen fırsatlar (ön kayıt, 6 Aralık 2026 ~02:20 TSİ; analiz kodu sonuç görülmeden)

GPT/İbrahim (01:44): "normal koşullarda kazandırmaması, istisnai koşullarda da kazandırmayacağını göstermez". Sürekli işlem değil, yalnız koşul oluşunca hareket.
Tür: tarama (keşif), aile büyüklüğü 8. Veri: Binance 20 perp + spot 1 s mum (2022-01 – 2026-11), tüm fonlama ödemeleri; OI 5 dk yalnız BTC, ETH, BNB, SOL, XRP, DOGE.
**Önceki testlerle fark:** K-KRIPTO-1 E1 fonlama taşımasını olağan eşiklerle (%0,01 / %0,03 per 8 s, ortalama ile) sınadı; E4 baz geri dönüşünü 7 günlük z ile sık devirle.
TEPKI-24s 24 saatlik %5 hareket sonrası tepkiyi (zorunlu kapanış ayrımı olmadan) sınadı. Burada yalnız **uç** olaylar: tek ödeme ≥ %0,10 (yıllık ~%110), baz ≥ %0,5,
ve OI düşüşüyle birlikte gelen (tasfiye imzalı) sert saatlik hareketler. Sinyal 1 saat kapanışında, işlem **bir sonraki saatte** (gecikme payı).

## E — Uç fonlama taşıması (spot al + perp sat, eşit nominal)
Tetik: bir ödemenin oranı ≥ θ_f, θ_f ∈ {%0,10, %0,20}. Giriş: ödemeden sonraki ilk tam saatin kapanışı (iki bacak aynı anda; spot taker %0,10 + perp %0,05 + her bacak %0,05 kayma).
Çıkış: son ödeme < %0,03 olunca bir sonraki saat kapanışı (aynı maliyet) ya da 30 gün. P&L = spot getirisi − perp getirisi + alınan fonlama − maliyet (%0,50 gidiş-dönüş).

## B — Uç baz (perp/spot − 1 ≥ θ_b) yakınsaması (spot al + perp sat)
Tetik: saat kapanışında baz ≥ θ_b, θ_b ∈ {%0,5, %1,0}. Giriş bir sonraki saat kapanışı; çıkış baz ≤ %0,1 olunca bir sonraki saat kapanışı ya da 7 gün. Fonlama dahil, maliyet E ile aynı.
Negatif uç baz (perp spotun altında) yalnız betimsel: spot açığa satış ödünç gerektirir.

## L — Tasfiye imzalı sert hareket sonrası tepki (yalnız 6 OI'li coin)
Olay: saatlik perp getirisi ≤ −%4 (L−) ya da ≥ +%4 (L+) VE aynı saatte OI ≥ %2 düşmüş (zorunlu kapanış imzası). Kontrol: aynı fiyat hareketi, OI düşüşü < %0,5.
İşlem: hareketin tersine perp, giriş bir sonraki saat açılışı (+%0,10 kayma: stres), çıkış h ∈ {4, 24} saat sonra açılışta; maliyet %0,16 + kayma %0,10 ×2 = %0,36.
Aile: (L−, L+) × h → 4. Rapor: olay ve kontrol grubunun net ortalaması, fark.

## Aday ölçütü (her hücre ayrı; aile 8)
n ≥ 15 olay; net ortalama ≥ %0,5 olay başı; olayların ≥ %60'ı pozitif; 2022–24 ve 2025–26 yarılarının ikisinde de ortalama > 0. L için ayrıca olay − kontrol farkı > 0.
Aday çıkarsa: E-KOŞUL-1 olay tetiklemeli sanal izleme (OKX herkese açık fonlama/baz/OI; gerçek emir yok), ayrı ön kayıtla.

## Betimsel (karar değil): mevcut trend bulgusunun geçersizleştiği koşullar
K-TREND-3 4 s ATR işlemlerinin brüt getirisi oynaklık ve trend rejimine göre (işlem kayıtlarındaki `rejim_oyn`, `rejim_trend`).

## Sonuç (6 Aralık 2026 ~03:10 TSİ; `docs/kosul_rapor_2026_12.txt`) — **ADAY YOK (8/8)**, ama koşul haritası net
| Hücre | n | Net ort. | Pozitif | 2022–24 / 2025–26 | Neden aday değil |
|---|---|---|---|---|---|
| E uç fonlama ≥ %0,10 | 26 | +%0,30 | %69 | +%0,30 / **olay yok** | ort < %0,5; 2025–26'da tetik hiç oluşmadı |
| E ≥ %0,20 | 1 | −%0,17 | — | — | olay yok |
| B uç baz ≥ %0,5 | 6 | −%0,41 | %0 | — | baz bir saatten kısa sürüyor; 1 s sonra giriş anı baz −%0,02 |
| B ≥ %1,0 | 1 | −%0,47 | — | — | olay yok |
| L− tasfiye imzalı düşüş, h 4 | 207 | +%0,34 | %51 | +%0,46 / −%0,28 | isabet ve son dönem |
| L− h 24 | 193 | **+%1,59** | %58 | +%1,88 / +%0,16 | isabet %58 < %60; 2025–26'da sönmüş (kontrol +%0,73, fark +0,86) |
| L+ tasfiye imzalı yükseliş, h 4 / 24 | 104 / 90 | −%0,46 / −%1,23 | %42 / %44 | — | negatif |
Okuma: istisnai koşulların üçü (uç fonlama, tasfiye sonrası tepki, ayrıca F13 halka arz ve ham 4 s trend) **2022–24'te kazandırıyordu, 2025–26'da sönmüş ya da hiç oluşmuyor**.
Ortak açıklama adayı: arbitraj sermayesinin büyümesi (fonlama taşıması yapan büyük fonlar, daha hızlı tasfiye karşı tarafı). Uç baz olayları saatlik çözünürlükte
yakalanamayacak kadar kısa. Negatif uç baz (FTX çöküşü, SOL 2022-11-09 −%24) yalnız elinde spot tutan ya da ödünç alabilen için fırsat; kapsam dışı.
Betimsel: 4 s ATR trend brüt getirisi **yüksek oynaklıkta** −4…−102 bp (ayı −102), düşük oynaklıkta +7…+84 bp → mevcut trend bulgusu yüksek oynaklıkta geçersizleşiyor;
oynaklık hedefli boyutun (P2) neden daha iyi göründüğüyle tutarlı. Bugün BTC sert düşüş sonrası yüksek oynaklıkta → P1 için olumsuz koşul.

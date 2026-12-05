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

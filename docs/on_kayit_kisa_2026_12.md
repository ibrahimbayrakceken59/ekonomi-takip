# Ön kayıt — kısa geri bildirimli mekanizmalar (K-KISA-1), 5 Aralık 2026

Bu dosya veri analizinden ÖNCE yazıldı. Yalnız `pm_yoklama.py` çalıştırıldı (biçim yoklaması: 1 pazar, analiz yok).
Keşif dönemi ≤ 2026-06 (model bilgi sınırı). Bekletme: 2026-07 – 2026-11, ayrı betikle ve yalnız bu dosya commit'lendikten sonra.

K-KRIPTO-1'den ders: orada 1 saatlik çözünürlük, yalnız Binance, taker maliyet ve öngörü tipi hipotezler vardı. Burada
(a) saniye/dakika çözünürlüğü, (b) iki piyasa arası fiyat farkı / bilgi yayılımı, (c) her fırsat için **tespit anında
gerçekten gerçekleşmiş bir işlem fiyatı** ve sonradan gerçekleşen sonuç kaydedilir.

## P — Polymarket kısa vadeli kripto "Up or Down" pazarları ↔ Binance spot

Mekanizma: pazar, pencere sonunda Chainlink fiyatı ≥ açılış fiyatı ise "Up" öder. Pencere içinde spot hareket ettikçe adil
olasılık değişir. Polymarket emir defteri spot'u gecikmeli izliyorsa, gerçekleşmiş taker alımlarının bir kısmı adil
olasılığın altında yapılmış olmalı. Polymarket'in Ocak 2026'da gecikme arbitrajını kısmak için dinamik ücret koyması bu
mekanizmanın var olduğunu düşündürüyor; soru ücret sonrası ne kaldığı.

Veri (keşif): 2026 Şubat–Haziran, her ayın 10'u ve 24'ü (10 gün, kural önceden sabit). 15 dk: BTC, ETH, SOL, XRP; 5 dk: BTC.
Her pazar için gamma'dan conditionId, sonuç (outcomePrices), ücret çizelgesi; data-api v2/trades'ten tüm taker işlemleri;
Binance spot 1 sn mumları (BTCUSDT, ETHUSDT, SOLUSDT, XRPUSDT; önceki gün dahil).

Model (parametrik, veriye uydurulmaz): K = pencere açılış saniyesinin Binance açılışı; S = işlemden en az 1 sn önce
bilinen son Binance kapanışı; σ = pencereden önceki 60 dk'nın 1 sn log getiri std'si; τ = kalan saniye.
q_Up = Φ(ln(S/K) / (σ√τ)), q_Down = 1 − q_Up.

Ücret (işlem başına pay başı): pazarın kendi çizelgesiyle iki formül hesaplanır, BÜYÜK olanı kullanılır:
eski `p·rate·(p(1−p))^exponent` ve güncel `feeRate·p(1−p)` (BTC 5/15 dk 0,05; diğer kripto 0,01). Ek kayma: 0,005 (yarım sent).

Gerçekleştirilebilir fiyat: yalnız gerçekleşmiş **taker BUY** işlemleri. Birisi o saniyede o fiyattan aldıysa satış emri
o fiyattan vardı. Strateji aynı fiyattan, en fazla o işlem büyüklüğü kadar (ve en fazla 100 $) alır. Bu bir ÜST SINIRdır:
aynı likidite için yarışırız ve biri bizden önce davranmıştır.

- **P1 (ana):** τ ≥ 30 sn, kenar = q − p − ücret − 0,005 ≥ 0,05 olan alımlar. Pay başı K/Z = 1{kazandı} − p − ücret − 0,005.
  Başarı ölçütü (keşif): pazar kümeli ortalama K/Z > 0, kümeli bootstrap t > 3, 5 ayın en az 4'ünde pozitif.
- **P2:** P1'in kenar eşikleri 0,02 / 0,10 ve varlık × vade kırılımları (tanımlayıcı, ayrı başarı iddiası yok).
- **P3 (vade sonu):** 5 ≤ τ < 30 sn, q ≥ 0,98 ve kenar ≥ 0,02. Chainlink–Binance farkı burada asıl risk; Binance
  kapanışının sonucu kaç pazarda yanlış tahmin ettiği ayrıca raporlanır.
- **P4 (kalibrasyon, ikincil):** Şubat–Mart'ta lojistik kalibrasyon (sonuç ~ z, τ), Nisan–Haziran'da P1 kuralı bu
  olasılıkla tekrar. Parametrik model yanlış kalibre ise P1 bunu gösterir, P4 düzeltir.
- Tanı: işlem fiyatı ile model olasılığının Brier skoru, τ dilimlerine göre (bilgi yayılım hızı).

Bekletme kuralı: keşifte P1 veya P4 ölçütü geçerse, aynı kural (eşikler değişmeden) 2026-07 – 2026-11 için aynı gün
kuralıyla çekilen veride bir kez test edilir; sicile o test kaydedilir.

## T — Binance içi TRY üçgen sapması ve dakika düzeyi bilgi yayılımı (ikinci iş)

- **T1:** d = ln(BTCTRY) − ln(BTCUSDT) − ln(USDTTRY), 1 dk. |d| > 3 × taker (0,30 %) + 0,06 % kayma olduğunda, BİR
  SONRAKİ dakikanın VWAP'larıyla (quote_hacim/hacim) üç bacak yapılırsa kalan kâr. Sıklık, büyüklük, kâr.
- **L1:** BTCUSDT vadeli 1 dk getirisi |r| ≥ 0,5 % olan dakikalardan sonra, 10 altcoin spot'un sonraki 1–5 dk getirisi
  (giriş: sonraki dakikanın VWAP'ı) taker 0,10 % × 2 + 0,04 % kayma sonrası.
Dönem: 2024-01 – 2026-06 keşif.

Gerçek işlem yok; harcama yok. Sonuç ne çıkarsa çıksın (negatif dahil) bu dosyaya ve sicile yazılır.

## Keşif sonucu (5 Aralık, P verisi geldikten sonra eklendi)
11,9 milyon taker alımı, 6.426 pazar, 10 gün. Model olasılığı ile pazar fiyatı ortalamada aynı kalibrasyonda (q kovası → isabet
≈ fiyat); pazar Brier'i her τ diliminde modelden iyi (τ<5 sn hariç). Ayrıntı: `docs/kisa_sonuc_2026_12.md`.
- P1: getiri/yatırım **+%2,56**, pazar-kümeli t 2,13, gün düzeyi t 1,90 (10 gün, 8 pozitif), 5/5 ay pozitif. Kontrol (tüm τ≥30
  alımlar): −%2,22. **Ön kayıtlı t>3 ölçütü GEÇMEDİ.**
- P3: −%1,9 (geçmedi). P4 (kalibre): +%0,96, t 0,54 (geçmedi).

## P1-H — bekletme doğrulama testi (sapma notu ile; veri çekilmeden önce yazıldı)
Sapma: ön kayıt bekletmeyi yalnız P1/P4 ölçütü geçerse öngörüyordu. P1 geçmedi; ancak 5/5 ay pozitif ve kontrolle fark ~4,8 puan
olduğu için tek bir doğrulayıcı test yapılıyor. Bedeli: LORD++ α harcaması. Kural P1 ile birebir aynı (eşikler, ücret, kayma, 100 $
tavan, S için 1 sn gecikme), değişiklik yok.
- Veri: 2026 Temmuz–Kasım, her ayın 1, 5, 9, 13, 17, 21, 25, 29'u (40 gün); 15 dk BTC/ETH/SOL/XRP + 5 dk BTC.
  Betik `pm_bekletme_a.py` / `_b.py` (gün kuralı önceden sabit).
- Ana istatistik: gün düzeyi getiri r_g = Σ K/Z / Σ yatırım (tüm P1 alımları, tüm pazarlar); H0: E[r_g] ≤ 0, tek yönlü t (df = gün−1).
  Geçer: p ≤ α_i (LORD++). Tanımlayıcı: varlık, fiyat kovası, ay kırılımı; pazar-kümeli bootstrap.
- Yorum sınırı: geçse bile bu bir ÜST SINIRdır (başkasının gerçekleşmiş taker alımını kopyalamak; o likiditeye bizden önce
  davranılmıştı). Gerçekleştirilebilirlik için ileri dönem defter (order book) kaydı ayrıca gerekir.

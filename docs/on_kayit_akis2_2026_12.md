# Ön kayıt — K-AKIS-2: ekonomik gerekçeli tam işlem sistemleri, dakika verisiyle (5 Aralık 2026; commit saati esas, analizden önce)

K-AKIS-1 saatlik mum + sabit süre tutmaydı. GPT haklı olarak bunun süpürme/akış/emilim gibi yöntemleri temsil etmediğini belirtti: bu yöntemler giriş,
teyit, geçersizlik (yapısal stop) ve çıkışla birlikte anlam kazanır. Burada beş sistem TAM olarak, veriye bakmadan, TEK parametre setiyle tanımlanır.
Sonradan parametre araması yapılmaz; başarısız sistem başarısız yazılır.

**Veri:** Binance USDT-M 1 dk mumlar (BTC, ETH, SOL; 2023-01 – 2026-11): fiyat + taker alış hacmi = dakika toplu **gerçek agresif akış [akış]**;
5 dk açık pozisyon **[OI]**; fonlama gerçek. Emir defteri ve tek tek işlemler yok (işlem bazlı aggTrades bu dönem için çok büyük; dakika toplu akış
kullanılır, bu bir sınırlamadır). IS 2023-01 – 2024-12, OOS 2025-01 – 2026-11.

**Ortak:** ATR1s = tamamlanmış 1 s mumlarda 14'lük ATR. Seviye L (dip) / H (tepe) = son 15 dakika HARİÇ önceki 24 saatin en düşüğü / en yükseği.
5 dk ve 15 dk mumlar 1 dk'dan türetilir. Delta = 2·alış − hacim; delta oranı = delta / hacim. Giriş = teyit mumunun kapanışından sonraki ilk 1 dk açılışı
(≈ 1 dk gecikme; duyarlılık: 5 dk, test değil). Stop ve hedef 1 dk mumlarla izlenir; aynı dakikada ikisi birden → stop. Maliyet yön başı %0,08,
stop çıkışında ek %0,05, fonlama gerçek. Kâr alma: hedefte pozisyonun yarısı kapanır, stop girişe çekilir, kalan hareketli stopla izlenir.

**S1 Likidite süpürme dönüşü (long; short ayna):** 5 dk mumun dibi L − 0,1·ATR1s altına iner (süpürme). Teyit: sonraki 3 adet 5 dk mum içinde kapanış > L
ve o mumun deltası > 0. İptal: teyitten önce fiyat süpürme dibinin 0,5·ATR1s altına iner ya da 15 dk dolar. Stop: süpürme dibi − 0,1·ATR1s.
Hedef 1R'de yarı; kalan: en yüksek kapanıştan 2·ATR1s hareketli stop (5 dk kapanışlarda güncellenir); süre sınırı 24 s.
**S2 Kırılım + akış + OI + yeniden test (long; ayna):** 15 dk kapanış > H, o 15 dk'nın delta oranı > 0,15 ve son 1 saatte OI artışı > 0. Giriş teyidi:
sonraki 4 saat içinde bir 5 dk mumun dibi ≤ H + 0,2·ATR1s ve kapanışı > H. İptal: önce 15 dk kapanış < H − 0,3·ATR1s ya da 4 saat dolar.
Stop: H − 0,5·ATR1s. Hedef 2R'de yarı; kalan 2,5·ATR1s hareketli; süre 48 s.
**S3 Seviyede emilim (long; ayna):** kapanış L ile L + 0,3·ATR1s arasında olan 15 dk mum: hacim > önceki 96 adet 15 dk ortalamasının 3 katı, delta oranı < −0,25,
kapanış mumun üst yarısında, dip ≥ L − 0,3·ATR1s. Giriş hemen (sonraki 1 dk). Stop: mum dibi − 0,2·ATR1s. Hedef 1,5R'de yarı; kalan 2·ATR1s; süre 24 s.
**S4 Sahte kırılım dönüşü (short; ayna long):** 15 dk kapanış > H; sonraki 4 adet 15 dk içinde bir 15 dk kapanış < H ve delta oranı < 0 → short.
Stop: kırılımdan beri en yüksek + 0,1·ATR1s. Hedef 1R'de yarı; kalan 2·ATR1s; süre 24 s.
**S5 Tasfiye boşalması dönüşü [OI] (long; ayna):** 15 dk içinde OI düşüşü > %1,5 ve fiyat düşüşü > 1,0·ATR1s. Teyit: sonraki 30 dk içinde deltası > 0 olan
ilk yükselen 5 dk kapanışı. Stop: boşalma dibi − 0,1·ATR1s. Çıkış: düşüşün %50 geri alınması (tamamı) ya da 12 s.

**Rejim (iki sürüm):** R0 filtresiz. R1: S1, S3, S4, S5 yalnız |24 s getirisi| < 2 × (30 günlük günlük σ) iken (kaçak trend yok); S2 yalnız 4 s EMA50
eğimi kırılım yönündeyken. → 5 sistem × 2 = **10 test**.

**Ölçüt:** OOS'ta işlem başı ortalama net R > 0, gün-kümeli t, tek yönlü p; BH %5 (10 test). Aday: OOS BH geçer + IS'te ortalama R > 0.
Ayrıca (yalnız betimleme): 1.000 $, işlem başı %1 risk, toplam açık risk ≤ %3, sembol başına tek pozisyon, bileşik; yıllar; 5 dk gecikme duyarlılığı.
Raporlanan getiri tüm işlemlerin ortalamasıdır; test istatistiği eşit ağırlıklı GÜNLÜK ortalamalardan hesaplanır (iki ayrı ölçüt).

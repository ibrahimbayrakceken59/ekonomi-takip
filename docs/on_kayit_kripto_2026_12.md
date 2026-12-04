# Kripto araştırması — keşif planı ve ön kayıtlar (4 Aralık 2026)

## Tasarım: modelin bilgi sınırı = keşif/doğrulama ayrımı
- **Keşif dönemi:** 2022-01 – 2026-06 (modelin eğitim bilgisi bu dönemi kapsıyor; burada çok hipotez denenir, sicile tarama ailesi olarak yazılır).
- **Doğrulama (bekletme) dönemi:** 2026-07-01 – 2026-11-30. Model bu dönemi bilmiyor; veri ön kayıt + sicil commit'inden sonra ayrı betikle
  çekilir (D-veri-korlugu). Keşiften yalnız ön kayıtlı tek hipotez(ler) LORD++ ile buraya gelir.
- Veri: data.binance.vision, 20 sabit USDT-M sembol (`scripts/tarihsel/kripto_kesif.py`), funding (8 saatlik) + 1 saatlik spot/perp mum
  (alıcı hacmi dahil). Keşif verisi commit 2026-12-04 itibarıyla çekiliyor; bu plan veri gelmeden yazıldı.
- Maliyet varsayımı (tüm aileler): Binance standart kademe, spot taker %0,10, USDT-M taker %0,05 (her yön), ek kayma %0,02 her bacak/her yön.
  Gerçekleştirme ayrı değerlendirilir (Türkiye'den erişim, borsa riski, sermaye bölünmesi).

## Keşif ailesi K-KRIPTO-1 (tarama; ızgara aşağıda, toplam 24 hipotez)
Her hipotez için "yapay zekâ / sistematik aktör avantajı" ve karşı taraf:
- **E1 fonlama taşıması (delta-nötr: spot al + perp sat):** pozisyon, son n fonlama ödemesinin ortalaması > eşik c iken açık; altına inince kapanır.
  Avantaj: kaldıraç talebi olan alıcılar fonlama öder; arbitraj sermayesi sınırlı (sermaye iki borsaya/bacağa bölünür, borsa riski).
  Tahmin gerektirmez; yalnız fonlamanın kalıcılığı gerekir. Izgara: n ∈ {3, 9}, c ∈ {%0,01, %0,03} → 4. Ölçüt: maliyet ve baz değişimi dahil yıllık net getiri, Sharpe.
- **E2 fonlama kalabalığı (kesit):** fonlama sırası en yüksek beşte bir − en düşük beşte bir sembolün sonraki h saatlik perp getirisi;
  h ∈ {8, 24, 72} → 3. Beklenen işaret negatif (aşırı kaldıraçlı alıcıların tasfiyesi). Karşı taraf: kaldıraçlı perakende.
- **E3 öncü-gecikmeli (BTC → alt):** saat t BTC getirisi ile t+1 alt getirisi; tek tek değil havuzlanmış eğim; gecikme ∈ {1, 2} saat → 2.
- **E4 baz geri dönüşü:** baz = perp/spot − 1; 7 günlük z > z* iken perp sat/spot al, z < 0'da kapat; z* ∈ {2, 3} → 2; çift yön → 4.
- **E5 alıcı dengesizliği (kesit):** alıcı hacmi / toplam hacim (son 1 ve 24 saat) uç beşte birlerin sonraki 1, 8, 24 saatlik getirisi → 2 × 3 = 6.
- **E6 hacim şoku (kesit):** hacim / 30 gün ortalaması uç beşte bir, sonraki 8/24/72 saat → 3; işaret ön belirtilmez (iki yönlü).
- **E7 fonlama döngüsü zamanlaması:** fonlama ödeme saatinden önceki/sonraki 1 saat perp getirisi (yüksek fonlamada ödeme öncesi satış baskısı) → 2.
Toplam 4 + 3 + 2 + 4 + 6 + 3 + 2 = 24. Hepsi sicile tek tarama ailesi olarak yazılır (aile büyüklüğü 24). Keşifte anlamlılık: Bonferroni
(0,05/24) ve maliyet sonrası pozitiflik; geçenlerden **en çok bir-iki** tanesi, mekanizma cümlesiyle, bekletme döneminde ön kayıtlı doğrulayıcı
teste aday olur.

## Bilinen sınırlılıklar
- Keşif döneminde model genel kripto piyasa seyrini biliyor (ör. 2024 boğa piyasasında fonlamanın yüksekliği); bu yüzden keşif sonucu
  kanıt değil, yalnız aday seçimi. Kanıt bekletme döneminden gelir.
- 1 saatlik veri: saniye/dakika düzeyi öncü-gecikmeli ve emir defteri dengesizliği bu turda kapsam dışı.
- 20 sembol bugün işlem gören uzun geçmişliler → hayatta kalma yanlılığı (borsadan çıkan coin yok). E2/E5/E6 kesitlerinde etkisi raporlanır.

## K-KRIPTO-1 sonucu (4 Aralık 2026; `scripts/kazanc/k1_kripto_kesif.py`, `data/kazanc/k1_kripto_kesif.json`; sicil K-KRIPTO-1, tarama, 24)
Veri: 39.408 saat × 20 sembol, 94.467 fonlama ödemesi (2022-01 – 2026-06). **Bonferroni eşiğini (0,0021) geçen yok; maliyet sonrası
pozitif olan yok.** Bekletme dönemine aday çıkmadı; bekletme verisi çekilmedi.
| Hipotez | Brüt | p | Maliyet sonrası |
|---|---|---|---|
| E1 fonlama taşıması (4 varyant) | sermaye başına yıllık −%1,4 … −%0,1 | ≥ 0,58 | negatif (eşik altı/üstü geçişlerde %0,38 devir maliyeti) |
| E2 yüksek − düşük fonlama, sonraki 8 s | −%0,037 (beklenen yönde) | 0,011 | −%0,32 (tam devir) |
| E3 BTC → alt, 1–2 s | eğim −0,02 (hafif ters dönüş) | 0,003–0,004 | yıllık −%740 (saatlik devir) |
| E4 baz geri dönüşü (4) | negatif | 1,0 | negatif (sık devir) |
| E5 alıcı dengesizliği (6), E6 hacim şoku (3) | ±%0,04 | ≥ 0,075 | negatif |
| E7 yüksek fonlamada ödeme öncesi saat | **+%0,083** (beklenenin tersi) | 0,0057 | taker ile −%0,06; maker (~%0,04 gidiş-dönüş) ile kâğıt üstünde pozitif |
- **Tanı (aile dışı, karar değil):** fonlama yıllık ortalaması nominal −%5,2 (2022) … +%11,3 (2024); 2023 %4,8, 2025 %1,2, 2026 ilk yarı −%2,1;
  ödemelerin %28,5'i negatif, %34'ü taban %0,01. Her zaman açık taşıma, pozitif yıllarda sermaye başına yılda ~%0,6–5,6 (negatif yıllarda zarar) → USD hazine bonosu getirisinin altında;
  TL bazlı yatırımcı için fırsat değil. 2024 dışında "bedava fonlama" yok.
- **Ders adayı:** 1 saatlik çözünürlükte ve perakende taker maliyetiyle (perp %0,05+kayma) bu yapısal sinyallerin hiçbiri maliyeti karşılamıyor;
  brüt etkiler (≤ %0,1/işlem) maliyetle aynı büyüklükte. Ya maker emir (limit) maliyetiyle ya da daha seyrek/büyük etkiler gerekiyor.
- **Sonraki aday (ön kayıt gerekli):** E7'nin tüm Binance USDT-M sözleşmelerinde (≈ 15× olay) maker maliyetiyle sınanması — 20 sembolle bekletme
  döneminde beklenen t ≈ 0,8 (güç ≈ 0), bütün sözleşmelerle ≈ 3 → önce keşif döneminde genişletme, sonra ön kayıt.

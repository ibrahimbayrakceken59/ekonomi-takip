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

# Ön kayıt — K-KESİT-1: coinler arası ekonomik mekanizmalar (5 Aralık 2026; commit saati esas, analizden önce)

Soru (GPT, 5 Ara): teknik kural varyasyonları yerine ekonomik mekanizmalar; ve "veriyi başkalarından farklı işleyerek" bir avantaj var mı?
Tek tek coin yönü tahmini yerine **coinler arası göreli** pozisyon (piyasa-nötr: eşit ağırlıklı 5 long + 5 short), haftalık yeniden dengeleme.
Böylece ortak piyasa yönü (kenar üretmeyen kısım) çıkarılır; işlem sayısı ve maliyet saatlik sistemlerden çok düşüktür.

**Veri:** K-KRIPTO-1'in 20 perp sembolü (1 s mum, taker hacmi), aynı semboller spot (1 s), gerçek fonlama. 2022-01 – 2026-11.
IS 2022-01 – 2024-12, OOS 2025-01 – 2026-11. Evren: o tarihte ≥ 60 gün verisi olan semboller.
**Uygulama:** sinyal pazartesi 00:00 UTC'ye kadar bilinen veriyle; işlem pazartesi 01:00 açılışında (1 saat gecikme); bir sonraki pazartesi 01:00'e
kadar tutulur. Getiri = Σ ağırlık × perp getirisi − Σ ağırlık × fonlama − devir × %0,08 (|Δağırlık| toplamı; long 1, short 1 brüt).
**Ölçüt:** OOS haftalık net getiri ortalaması > 0, tek yönlü t (haftalar bağımsız varsayımı + Newey-West 4 gecikme), BH %5 (7 test). Aday: OOS BH + IS > 0.

M1 **Momentum:** önceki 28 günün getirisi (son 1 gün hariç) en yüksek 5 long, en düşük 5 short.
M2 **Kısa vadeli tersine dönüş:** önceki 7 günün getirisi en düşük 5 long, en yüksek 5 short.
M3 **Artık (BTC'den arındırılmış) tersine dönüş — "farklı işleme":** her coinin saatlik getirisi önceki 30 günde BTC'ye regresyonla (β) ayrıştırılır;
   son 7 günün artık (idiosenkratik) kümülatif getirisi en düşük 5 long, en yüksek 5 short. Ortak piyasa ve beta etkisinden arınmış göreli fiyat sapması.
M4 **Fonlama taşıması (kesit):** önceki 7 günün ortalama fonlaması en yüksek 5 short (fonlama alır), en düşük 5 long.
M5 **Baz (vadeli primi) kesiti:** önceki 24 saatin ortalama (perp/spot − 1) primi en yüksek 5 short, en düşük 5 long.
M6 **Anormal hacim (ilgi / yüksek hacim primi):** son 7 gün hacmi / önceki 90 günün haftalık ortalaması en yüksek 5 long, en düşük 5 short.
M7 **Bilgi yayılımı (günlük):** BTC'nin günlük getirisi |r| > 2 × (30 g σ) olan günlerin ertesi 01:00'de: o gün β × BTC hareketinin GERİSİNDE kalan
   5 coin hareket yönünde long/short, önünde kalan 5 coin ters; 24 saat tutma. (Haber/şok bilgisinin coinlere yavaş yayılması.)
Gerçek işlem yok; harcama yok.

## Sonuç (analizden sonra eklendi) ve ileri test
Aday yok. M4 (fonlama kesiti) OOS'ta BH'yi geçti (haftalık net +%1,19, t 2,55) ama IS'te negatif (−%0,47); yıllar: 2022 −%32, 2023 −%51, 2024 +%19,
2025 +%59, 2026 +%79. **İleri test (K-KESIT-1-M4-ILERI):** kural birebir aynı (k_kesit.py bu commit), 2026-12-07 – 2027-11-29 haftaları, veri
data.binance.vision arşivlerinden (fonlama aylık arşiv yayımlanınca) aylık hesaplanır; canlı uyarıya eklenmez. Güç notu: OOS'taki etki ve oynaklıkla
52 haftada beklenen t ≈ 1,9; tek başına kesin karar için zayıf, sonuç "yetersiz" olabilir. Karar tutucu α ile.

---
## K-KESİT-2 (keşif, 5 Aralık 2026; doğrulama iddiası YOK — veri görüldü)
Fonlama kesitinin ayrıştırması (fiyat/fonlama, bacaklar, beta, eksik fiyat, likidasyon), trend seçicisiyle ilişkisi ve kaldıraç/sermaye yönetimi.
Tek sabit tanımlar: beta-nötr sürüm = bacak ağırlıkları önceki 30 günün haftalık betasının tersiyle ölçeklenip her bacak toplamı 1'e normalize;
bileşik kalabalık skoru = z(7 g fonlama) + z(24 s baz) eşit ağırlık; oynaklık hedefi = yıllık %20, önceki 8 haftanın oynaklığına göre kaldıraç
(en çok 5×). Kaldıraç düzeyleri 1×, 2×, 3×, 5×, yarım Kelly. Sonuçlar keşiftir; ileri testlerin kuralları değişmez.

## K-OPSİYON-0 — kapı testi (ön kayıt, 5 Ara 2026, veri indirilmeden önce)
Soru: Deribit zımni oynaklığı (DVOL, 30 gün) sonraki 30 günün gerçekleşen oynaklığını sistematik olarak aşıyor mu, ve bu fark kaba maliyetlerden sonra
işlem-düzeyi (gerçek opsiyon fiyatlarıyla) çalışmaya değecek büyüklükte mi? Bu bir kapı testidir, kazanç iddiası değil.
- Veri: DVOL günlük (BTC, ETH), Binance perp saatlik kapanıştan gerçekleşen oynaklık (saatlik log getiri, ×√8760), 2022-03 – 2026-10.
- Ölçüler: VRP = DVOL − sonraki 30 g gerçekleşen (vol puanı); yaklaşık delta-hedge'li kısa straddle getirisi ≈ (IV² − RV²)/(2·IV) × (30/365) × vega-normalize
  (Black-Scholes gamma P&L yaklaşımı, günlük hedge), maliyet: 1,5 vol puanı makas + hedge için günlük %0,05 × |Δdelta| yaklaşımı.
  Kuyruk: en kötü %1 aylık sonuç, RV > IV olan ay oranı. Yarılar: 2022-03–2024-06 / 2024-07–2026-10.
- KAPI: işlem-düzeyi çalışmaya geçiş ancak her iki yarıda da maliyet sonrası ortalama > 0 ve en kötü ay kaybı ≤ 3 × ortalama aylık kazanç × 10 ise.
  Long opsiyon / kombinasyonlar: RV > IV rejimlerinin önceden (DVOL düzeyi, vade yapısı yok → yalnız DVOL değişimi ve fonlama) tahmin edilip edilemediği
  betimsel olarak raporlanır; ayrı doğrulayıcı test yok.

---
## Ek not (6 Aralık 2026 otonom oturum; eleştiri 2026-12-05-2 önemli 2 ve 6 — ileri dönem başlamadan, 2026-12-07 öncesi)
- **K-KESIT-1-M4-ILERI iptal edildi** (sicilde `K-KESIT-1-M4-ILERI-IPTAL`): M4 ön kayıtlı aday tanımını (OOS BH **ve** IS > 0) geçmedi (IS −%0,47/hafta);
  güç notu da 52 haftada beklenen t ≈ 1,9 diyordu. Kural aynen **betimsel izleme** olarak hesaplanabilir; p sicile yazılmaz, LORD++ sırası tüketmez.
- **Betimsel izleme için eksik fiyat / borsadan çıkma kuralı (önemli 6):** bir coin tutma haftasında fiyatsız kalırsa (işlem durdurma, borsadan çıkma,
  veri kesintisi) getiri `fillna(0)` ile sıfır SAYILMAZ: son geçerli fiyattan sonra 72 saatten uzun fiyat yoksa long bacak için −%100, short bacak için
  son geçerli fiyatta kapanış (+ %0,08 maliyet) yazılır; 72 saatten kısa boşlukta son geçerli fiyat taşınır. Raporda bu kuralın tetiklendiği hafta sayısı verilir.
- **Hayatta kalma notu:** K-KESİT-1/2'nin 20 sembollük evreni bugün işlem gören büyük coinlerden seçildi (K-KRIPTO-1 ön kaydı satır 32 bu riski not etmişti);
  tarihsel sonuçlar (M1–M7, K-KESİT-2) hayatta kalma yanlılığı içerir ve olduklarından iyi görünebilir. Bu evrenle yeni doğrulayıcı açılmaz;
  açılacaksa önce tarihsel tüm USDT-M sözleşmeleriyle (çıkanlar dahil) evren kurulur.

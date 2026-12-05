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

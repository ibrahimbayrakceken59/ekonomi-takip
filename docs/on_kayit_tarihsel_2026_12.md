# Ön kayıt: tarihsel mekanizma testleri (1 Aralık 2026)

Bu dosya analiz verisine bakılmadan yazıldı ve sonuçlardan önce depoya işlendi (commit zamanı kanıttır).
Sonuç ne çıkarsa çıksın, aşağıdaki ölçütler değiştirilmeden raporlanır. Sonradan yapılan her ek analiz
"keşif" etiketiyle ayrı raporlanır ve başarı sayılmaz.

Kapsam: tek seferlik, salt okuma, tarihsel. Kilitli makro model (Ocak 2027 ön kaydı) ve raf modülü
bu analizleri kullanmaz, parametreleri değişmez. İbrahim'in 1 Aralık 2026 03:44 onayıyla.

Genel kurallar:
- Güven aralıkları hareketli blok bootstrap ile (blok = 8 hafta / 6 ay; 2.000 tekrar), %95.
- "Kararlılık": etki örneklemin ilk ve ikinci yarısında aynı işaretle görülmeli.
- Ekonomik eşik ile istatistiksel anlamlılık ayrı raporlanır; ikisi birden sağlanmadan "geçti" denmez.

---

## Test A — Maliyet şokunun pompa fiyatına geçişi ve "pencere" (Fransa, Batı Avustralya)

Raf modülünün temel varsayımı: girdi maliyeti yükseldiğinde perakende fiyat gecikmeyle yükselir; arada
alıcı için bir "pencere" açılır. Akaryakıt, bu varsayımın en uzun ve en temiz verisinin olduğu piyasa.

Veri:
- Fransa: donnees.roulez-eco.fr yıllık arşivleri, 2014–2025, istasyon fiyatları. Yakıt: motorin (Gazole). Günlük ulusal medyan.
- Batı Avustralya: FuelWatch aylık CSV, 2014–2025. Yakıt: kurşunsuz (ULP), Perth metro. Günlük medyan.
- Maliyet: Brent (FRED DCOILBRENTEU), yerel paraya çevrilmiş (FRED DEXUSEU, DEXUSAL), litre başına.
- Haftalık frekans (perşembe kapanışı), log değişimler.

A1 (gecikme var mı): Asimetrik dağıtılmış gecikme modeli, Δp_t = Σ_{k=0..8} (β⁺_k Δc⁺_{t−k} + β⁻_k Δc⁻_{t−k}) + ε.
Ölçüt: maliyet artışında kümülatif geçişin 0. haftadaki payı, 8 haftalık toplam geçişin %50'sinden az.
(Yani tepkinin yarısından fazlası en az bir hafta gecikiyor.)

A2 (asimetri, "roket ve tüy"): 2 haftalık kümülatif geçiş, artışlarda düşüşlerden büyük.
Ölçüt: fark > 0 ve bootstrap %95 alt sınırı > 0.

A3 (pencerenin ekonomik değeri — asıl test): Önceden sabitlenmiş kural, parametre aranmaz:
"Son 2 haftada yerel para cinsinden Brent ≥ %5 arttıysa ve pompa fiyatı aynı sürede ≤ %1 arttıysa: ŞİMDİ AL."
Getiri = sinyal günü fiyatına göre 2 hafta sonraki pompa fiyatı değişimi (kaçınılan artış).
Taban model = koşulsuz 2 haftalık pompa fiyatı değişimi ortalaması (fiyat eğilimi).
Ölçüt (hepsi birden): (i) sinyal ortalaması − taban ≥ +1,0 puan; (ii) bootstrap %95 alt sınırı > 0;
(iii) her iki yarıda pozitif; (iv) en az 15 bağımsız sinyal (aynı 4 haftadaki sinyaller tek sayılır).
Her ülke ayrı değerlendirilir. Tahmin (kayıt amaçlı): Fransa'da geçer, etki 1–2 puan; WA'da haftalık fiyat döngüsü gürültü katar, sınırda.

## Test B — Önceden ilan edilen fiyatta zamanlama değeri (Batı Avustralya; tanımlayıcı)

WA'da yarının fiyatı yasa gereği bir gün önceden ilan ediliyor. Hipotez testi değil, ölçüm:
7 günlük pencerede "ilan edilen en düşük günde al" ile "haftanın rastgele gününde al" arasındaki ortalama fark (%),
yıllara göre. Amaç: bilgiyle zamanlamanın tavan değerini ölçmek (A3'teki tahmine dayalı kazancın üst sınırı).

## Test C — Fiyat değişimi → satış adedi (M5 / Walmart)

Akakçe stok vekili ve Reverb kalibrasyonunun yanıtlayamadığı soru: fiyat düştüğünde satış ne kadar ve ne hızla artıyor?

Veri: M5 (2011–2016, 10 mağaza, 3.049 ürün; haftalık fiyat, günlük adet).
Olay: bir ürün-mağaza çiftinde haftalık fiyatın önceki haftaya göre ≥ %5 düşmesi (artış ayrıca).
Karşılaştırma (fark-farkı): aynı ürünün aynı hafta fiyatı değişmeyen diğer mağazaları.
Ölçü: olay haftası log satış − önceki 4 hafta ortalaması, kontrol grubundaki aynı farka göre.

C1: Fiyat düşüşü satışı artırır. Ölçüt: fark-farkı > 0, %95 alt sınırı > 0 (bootstrap ürün kümesine göre).
C2: Etkinin süresi: düşüşten sonraki 1. ve 2. haftada etki, olay haftasının yarısından az (geçici satış çekimi).
Ölçüt: 2. hafta etkisi / olay haftası etkisi < 0,5.
Raporlanan ek büyüklük (ölçüt değil): örtük fiyat esnekliği medyanı.
Tahmin: C1 geçer; esneklik −1 ile −3 arası; C2 geçer (satış öne çekilir, kalıcı değil).

## Test E — Elektrik tüketimi → sanayi üretimi (Türkiye)

Veri: EPİAŞ gerçek zamanlı tüketim (saatlik, 2016–), aylık toplam. TÜİK sanayi üretim endeksi, mevsim ve takvim etkisinden arındırılmış (EVDS TP.TSANAYMT2021.BCD).
Kullanılan ölçü: yıllık değişim (y/y) — mevsimselliği her iki seride de giderir.

Bilgi zamanlaması: Ay t bittiğinde tüketim verisi hazır; TÜİK'in en son yayımladığı ay t−2'dir.
Taban model: IP_y/y(t) = IP_y/y(t−2) (rastgele yürüyüş).
Model: IP_y/y(t) = a + b·ELEK_y/y(t) + c·IP_y/y(t−2), genişleyen pencere, örneklem dışı tahmin 2019-01'den son aya.
Ölçüt: (i) örneklem dışı RMSE oranı model/taban < 0,90; (ii) Diebold-Mariano tek yönlü p < 0,10.
Ek rapor (ölçüt değil): 2016–2020 ile 2021– ayrı (TCMB notu 2021 sonrası öz üretim nedeniyle ayrışma bildiriyor).
Tahmin: (i) geçer, oran 0,75–0,90; 2021 sonrası etki zayıflar.

---

Sonuç raporu: docs/tarihsel_sonuclar_2026_12.md (bu dosyaya atıfla). Ham ara veriler: tarihsel-sonuc dalı.

---

## Ek ön kayıt (1 Aralık 2026, 13:30 TSİ) — Test A-TR: Türkiye'de maliyet şoku penceresi

Fransa ve Batı Avustralya'da A3 geçti. Aynı kural, hiçbir parametresi değiştirilmeden Türkiye'de sınanır.
Bu bölüm Türkiye verisine bakılmadan yazıldı (yalnızca uç noktanın biçimi görüldü).

Veri:
- Pompa: Opet fiyat arşivi (api.opet.com.tr …/prices/archive), İstanbul Anadolu Merkez ilçesi (034002), 2010-01-01 – 2025-12-31.
  Ana ürün: motorin (Motorin UltraForce, A121; Fransa ile aynı yakıt türü). İkincil (ölçüt değil, rapor): Kurşunsuz 95 (A100).
  Arşiv yalnız fiyat değişen günleri verir; aradaki günler bir önceki fiyatla doldurulur.
- Maliyet: Brent (FRED DCOILBRENTEU) × USD/TRY (EVDS TP.DK.USD.A.YTL), litre başına TL.
- Haftalık (perşembe), aynı A1/A2/A3 tanımları, aynı bootstrap (blok 8 hafta, 2.000 tekrar), aynı tohum.

Ölçütler: A3 Fransa/WA ile birebir: (i) sinyal ortalaması − koşulsuz ortalama ≥ +1,0 puan; (ii) %95 alt sınır > 0;
(iii) iki yarıda pozitif; (iv) ≥ 15 bağımsız sinyal. A1 ve A2 aynı ölçütlerle (A1'de güven aralığı üst sınırı da < 0,5 olmalı;
genel kurallar bölümündeki "ekonomik ve istatistiksel birlikte" ilkesine göre).

Türkiye'ye özgü not: eşel mobil sistemi (Mayıs 2018 sonrası dönemler) ÖTV ile pompa fiyatını sabitleyerek geçişi keser.
Ana test tüm örneklemdir; eşel mobil dönemi hariç sonuç keşif olarak ayrıca raporlanır, ölçüt sayılmaz.

Tahmin (kayıt amaçlı): Türkiye'de geçiş Fransa'dan hızlı (zamlar gece yarısı toplu yansıtılıyor) ama kur şokları sık;
A3 geçer, etki 1–3 puan; A1 ilk hafta payı Fransa'dan yüksek.

---

## Ek ön kayıt (1 Aralık 2026, 13:35 TSİ) — Test D-TR: Türk e-ticaretinde fiyat döngüsü

Gerekçe: Batı Avustralya'da yalnız "haftanın en ucuz günü" bilgisi ortalama %8 kazandırdı (Test B), maliyet şoku
sinyali ise %1,2–1,5 (A3). Türk e-ticaretinde düzenli döngü var mı? Geçmiş günlük veri yok (Cimri 30 nokta veriyor);
bu yüzden test, sistemin kendi sepet verisi (data/firsat/sepet.csv, 30 ürün, 27 Kasım 2026'dan beri günlük) 60 tam güne
ulaştığında (yaklaşık 26 Ocak 2027) bir kez çalıştırılır. Bu bölüm o veriden önce yazıldı.

Değişken: her ürün için günlük en düşük fiyatın, ürünün 7 günlük merkezi hareketli ortalamasına oranı (log).
D1 (haftanın günü): 7 günün etkisi sabit etkili regresyonla (ürün sabit etkisi); "en ucuz gün" ile ortalama arasındaki fark ≥ %1
ve F testi p < 0,05 → döngü VAR.
D2 (ay içi): ayın 1–5. günleri ile 15–20. günleri farkı (maaş dönemi etkisi); fark ≥ %1 ve p < 0,05.
D3 (kampanya): 11.11 ve Black Friday haftası (2026) fiyatı, öncesindeki 3 haftanın medyanına göre; kategori bazında rapor (tanımlayıcı).
Kararlılık: ilk ve ikinci 30 gün aynı yönde olmalı. 30 ürün az olduğu için güven aralığı ürün kümesine göre bootstrap.
Tahmin: D1 geçmez (Türk e-ticaretinde haftalık döngü zayıf), D3'te belirgin kampanya etkisi görülür.

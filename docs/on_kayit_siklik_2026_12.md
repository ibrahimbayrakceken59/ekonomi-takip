# K-SIKLIK-1 — İşlem sıklığı ile net ekonomik kazanç ilişkisi (ön kayıt, 6 Aralık 2026 19:17 TSİ commit 9e8510e; getiri hesaplanmadan)

Onay ve istek: GPT notu (6 Ara 19:12 TSİ). P1, P2 ve E-HIZ-3'e dokunulmaz. Güçlü bir alternatif çıkarsa ayrı bir sanal portföyde başlatılır. Gerçek emir yok.

Tür: keşif (frontier) taraması. Aile büyüklüğü 1 (karar kuralı aşağıda, tek). Basamaklar betimseldir; karar yalnız aşağıdaki kuralla verilir.

Ön bakış: yalnız aylık sinyal sayıları görüldü (152 stratejide strateji başına ayda 8–785 işlem; 4 s toplamı ~6.400/ay, 1 s ~25.500/ay). Getiri görülmedi.

## Veri (yeni indirme yok)

**İşlem listeleri**
- `/tmp/trend3/islemler.parquet`:
  - K-TREND-3 motoru, 152 strateji, 20 coin, 2022-01 – 2026-12;
  - giriş zaman dilimleri 1 s ve 4 s; aileler D20, D55, EMAX, PB;
  - çıkışlar R1…R4, TR, TB; süzgeçler V, FU, TK, BT, OI.
- `/tmp/rejim1b/sinyaller.parquet`:
  - K-REJİM-1b, aday sinyaller ve **ileriye yürüyen (walk-forward) model tahmini** `tahmin` (beklenen R);
  - 2023-07'den itibaren.
- Saatlik kapanışlar (MTM için): `/tmp/tk/kripto`, `/tmp/ek`.

**Maliyet**
- Mevcut model: yön başına %0,08 (gidiş-dönüş %0,16). Stop ile çıkışta ek %0,05. Gerçek fonlama.
- Duyarlılık: maliyet ×1,5 ve ×2 (fonlama hariç).

## Dönemler

| Dönem | Aralık | Kullanım |
|---|---|---|
| Seçim (IS) | 2022-01 – 2024-12 | Strateji sıralaması ve basamak kalibrasyonu |
| Seçim (IS, F1) | 2023-07 – 2024-12 | Model eşiği kalibrasyonu |
| Değerlendirme (OOS) | **2025-01-01 – 2026-11-30** (23 ay) | Bütün sonuç ve karar |

OOS iki alt döneme bölünür: OOS-a (2025-01 – 2026-06) ve OOS-b (2026-07 – 2026-11).

Her basamak, IS'teki portföy işlem sayısına göre hedef sıklığa (ayda 30 / 60 / 100 / 200 / 500 / 1.000) en yakın seçilir. **OOS sayısına bakılarak basamak seçilmez.**

## Portföy kuralı (K-REJİM-1b `portfoy()` ile aynı mantık; MTM saatlik)

**Birincil kural**
- Başlangıç 1.000 $ (10.000 $ için aynı yüzde kurallar; aradaki fark yalnız likidite kontrolüyle raporlanır).
- İşlem başına risk %1 özsermaye; nominal = risk / stop mesafesi.
- Sembol başına tek pozisyon.
- Toplam açık risk ≤ %5, aynı yönde risk ≤ %3, toplam nominal ≤ 3× özsermaye.

**Pozisyon sınırı ailesi (F5)**
- Toplam risk ≤ %10 ve ≤ %20 (yön ≤ %6 / %12).
- İşlem başına risk %0,5 / %1.

**Düşüş:** saatlik MTM özsermayeden en derin düşüş.

## Aileler (her biri bir "sıklık merdiveni")

**F1 — Model seçim eşiği (P1'in kendi mantığı)**
- Aday sinyaller: 1b'deki 4 trend stratejisi, 4 s, ATR stop ve iz süren çıkış.
- Alım koşulu: `tahmin > τ`. τ ızgarası: IS'te portföyün aylık işlem sayısını hedeflere getiren değerler.
- τ = 0, P1'in kendi kuralıdır ve **temel çizgi (baseline)** olarak kullanılır.
- Aday arzı sınırlı olduğu için yüksek hedeflere ulaşılamayabilir; ulaşılamayan hedef raporda "ulaşılamaz" yazılır.

**F2 — Strateji birleşimi (eşik yok)**
- 152 stratejiden IS'te en az 200 işlemi olanlar, IS ortalama net R'ye göre sıralanır.
- En iyiden başlanarak eklenir; k, IS portföy sıklığını hedefe getiren değerdir.
- 1 s ve 4 s karışıktır; zaman dilimi, çıkış türü ve süzgeç birleşimi bu ailede değişir.

**F3 — Zaman dilimi:** F2 yalnız 4 s ve F2 yalnız 1 s, ayrı merdivenler.

**F4 — Coin evreni**
- F1 τ = 0 kuralı, 6 / 10 / 20 coinde.
- 6 coin: BTC, ETH, SOL, BNB, XRP, DOGE.
- 10 coin: IS ortalama dolar hacmine göre ilk 10.
- Not: 20 coinden geniş evren için veri yok. Eğilim 6 → 10 → 20 basamaklarından okunur; genişletme ancak eğilim lehteyse önerilir.

**F5 — Pozisyon sınırı:** F2'nin IS'te ayda ~200 işlem üreten kümesi, yukarıdaki sınır varyantlarıyla.

## Her basamak için raporlananlar (OOS)

**Sıklık ve getiri**
- Aylık alınan işlem sayısı, aday sayısı ve sınırlardan dolayı reddedilen pay.
- İşlem başına net getiri: R ve tutara göre %.
- İşlem başına brüt kenar ve maliyet.

**Sermaye ve risk**
- 1.000 $ ve 10.000 $ ile net kazanç: toplam ve aylık.
- Toplam işlem maliyeti ($).
- En derin MTM düşüşü.
- Zaman ve risk başına kazanç: aylık net % / en derin düşüş %.

**Dayanıklılık**
- Maliyet ×1,5 ve ×2'de net kazanç.
- OOS-a ve OOS-b alt dönemleri.
- BTC 30 günlük eğilimine göre ayrım (ayı ≤ −%10 / yatay / boğa ≥ +%10).
- Oynaklık rejimine göre ayrım (BTC 30 gün oynaklığı, 1 yıllık medyanın üstü / altı).

**Likidite:** 10.000 $'da en büyük nominal / ilgili saatin hacmi.

## "Kazanç nerede düşüyor" ayrıştırması

Bir basamaktan sonrakine aylık net kazançtaki değişim üç parçaya ayrılır:
1. **Marjinal kalite:** eklenen işlemlerin brüt kenarı, mevcutlarınkinden düşük mü?
2. **Maliyet:** işlem başına maliyet sabittir. Kenar düştükçe maliyetin net üzerindeki payı büyür.
3. **Kapasite ve çakışma:** sınırlar yüzünden reddedilen veya iyi işlemlerin yerini alan işlemler; aynı yöndeki eşzamanlı pozisyonların düşüşü büyütmesi.

## Karar kuralı (tek)

**Güçlü alternatif tanımı.** Bir basamak, temel çizgiden (F1 τ = 0) farklıysa ve OOS'ta şu koşulların **hepsini** sağlıyorsa güçlü alternatif sayılır:
1. Maliyet ×1,5'te net kazanç > 0.
2. OOS-a ve OOS-b'nin ikisinde de net > 0.
3. En derin MTM düşüşü ≤ %35.
4. Aylık net % / en derin düşüş % ≥ 1,25 × temel çizginin aynı oranı. Temel çizgi bu dönemde zarardaysa koşul "oran > 0 ve aylık net > temel" olarak uygulanır.
5. Aynı basamağın IS'teki oranı da temel çizginin IS oranından yüksek. Bu koşul OOS'ta şans eseri en iyi çıkanı ayıklamak içindir.

**Seçim**
- Birden çok güçlü basamak varsa **IS oranı en yüksek olan** seçilir. OOS'a göre seçilmez.
- Seçilen basamak ayrı bir sanal portföyde (E-SIKLIK-1) başlatılır. Mevcut sanal motor ve OKX verisi kullanılır; P1, P2 ve E-HIZ-3 değişmez. Süre ve değerlendirme ölçütü ayrı bir ön kayıtla belirlenir.
- Güçlü basamak yoksa sıklık artırılmaz. Mevcut düzen kalır ve nedeni ayrıştırmayla raporlanır.

## Kod

- `scripts/kazanc/k_siklik.py`. Çıktı: `docs/siklik_rapor_2026_12.txt`.
- Kod bu ön kayıtla birlikte veya sonra commit edilir. Hesap kodun commit'inden sonra çalıştırılır.
- Veri önceden yerelde hazırdı (eleştiri 06 küçük 2 gereği açıkça yazılıyor).

## Kod notu (sonuç sonrası)
İlk çalıştırma rapor yazımında bir sütun adı hatasıyla durdu (`itertuples` noktalı sütun adını değiştiriyor). Düzeltme yalnız rapor biçimini etkiledi; hesap aynı.

## Sonuç (6 Aralık 2026 ~20:00 TSİ; `docs/siklik_rapor_2026_12.txt`) — GÜÇLÜ ALTERNATİF YOK, sıklık artırılmaz

**Temel çizgi (P1 kuralı)**
- Ayda 32 işlem, işlem başına net +%0,30 (+0,095 R).
- 23 ayda 1.000 $ → +700 $; aynı kurallarla 10.000 $ → +7.000 $.
- MTM düşüşü −%34. Maliyet ×1,5'te +412 $, ×2'de +122 $. OOS-a ve OOS-b'nin ikisi de pozitif.

**Sıklık artırma yolları**
- Bütün sıklık artırma yolları OOS'ta zarar etti:

| Yol | Ay/işlem | Net (1.000 $) | En derin düşüş |
|---|---|---|---|
| Model süzgecini kaldırmak | 37 | −132 $ | — |
| Strateji eklemek | 28–65 | −255…−693 $ | — |
| Yalnız 1 s | 68–103 | ≈ −850 $ | −%89 |
| Risk sınırlarını gevşetmek | 132–259 | −709…−997 $ | −%76…−%99,8 |

- Ayda 100'ün üzeri, standart risk sınırlarıyla hiçbir ailede ulaşılamaz. Bunun nedeni aday eksikliği değil, risk bütçesidir: açık pozisyonlar dolu olduğu için adayların %95–100'ü reddediliyor.

**Neden ayrıştırması (F1 30→60)**

Eklenen 542 işlemin brüt kenarı −%0,03, yani işlem başına maliyet %0,21'in altında. Bu işlemler, risk bütçesini işgal ederek brüt kenarı +%0,57 (R +0,15) olan 420 iyi işlemi yerinden etti.

Kazancın düşmesi üç etkinin toplamıdır:
1. Marjinal kalite: süzgeçsiz ve 1 s işlemlerde brüt kenar ≈ 0.
2. Sabit maliyet: işlem başına ~%0,19–0,21.
3. Kapasite: kötü işlemler iyi işlemlerin yerini alıyor. En büyük etki budur.

**Coin evreni (6 → 10 → 20)**
- Ayda 25 → 28 → 32 işlem; net +359 → +186 → +700 $. Tekdüze değil.
- 20 coinin ötesi için kanıt yok.

**Dayanıklılık**
- Temel çizginin kazancı yatay piyasa (BTC 30 gün ±%10) ve düşük oynaklıktan geliyor.
- Yüksek oynaklıkta katkı −%15, güçlü boğada −%5.

## Düzeltme (eleştiri 2026-12-06-2; saat için commit'e bakınız)

Hesap yeniden çalıştırıldı ve sonuçlar aynı. Rapora ön kayıtlı ama yapılmamış olan iki bölüm eklendi: red nedenleri ve $ cinsinden ayrıştırma. Bu bölümler, ilk sonuçtaki iki ifadeyi düzeltiyor.

1. **Temel çizginin +%70'i OOS kanıtı değildir.** 1b'nin 4 trend adayı ve modeli, 2025–26 sonuçları (K-TREND-1/2/3) görüldükten sonra tasarlandı. Bu dönem daha önce tüketilmişti. Sayı yalnız alternatiflerle göreli karşılaştırma içindir; beklenen değer hesaplarına girdi olarak kullanılmaz. Temel çizgi için tek temiz kanıt 1b-ILERI ileri dönemidir.
2. **"Zaman ve risk başına en iyisi" yerine doğru ifade: hiçbir alternatif kuralı geçmedi.** F1|30 (τ = −0,0043, neredeyse aynı kural) OOS'ta temelden iyiydi: +916 $, oran 0,101. Yalnız IS koşuluyla elendi (0,065 < 0,068). Bu, temel sayının yaklaşık ±%30 gürültü içerdiğini gösterir.
3. **"Sınır risk bütçesi" ifadesi düzeltildi.** Temel çizgide adayların %5'i alınıyor. Reddedilenlerin dağılımı:
   - %50: yön riski sınırı (aynı yönde en çok 3 pozisyon);
   - %24: toplam risk sınırı;
   - %20: aynı coinde zaten açık pozisyon.

   Yani sınırlayıcı olan, sinyallerin **aynı anda ve aynı yönde kümelenmesi**. Bağımsız sinyal sayısı adayların gösterdiğinden çok daha az.
4. **"En büyük etki yerinden etme" ifadesi yalnız F1 merdiveninde geçerli.**

   | Merdiven | Δnet | Bileşenler |
   |---|---|---|
   | F1 30→60 | −1.047 $ | yerinden edilen iyi işlemlerin kaybı −637 $; eklenen işlemler −330 $; ortak işlemler −80 $ |
   | F2 30→60 | −323 $ | eklenen işlemler −413 $; yerinden edilen işlemlerin kaybı yalnız −19 $; ek maliyet +535 $ |

   F2'de eklenen işlemlerin brüt ortalaması (+%0,21) maliyeti ancak karşılıyor ($ ağırlıklı toplamda zarar). Bu merdivende kayıp yerinden etmeden değil, eklenen işlemlerin kendisinden ve maliyetten geliyor.
5. **10.000 $ sayısı 1.000 $ × 10'dur; kayma modellenmedi.** En büyük pozisyon, ilgili saatin hacminin %4'ü.
6. **Hayatta kalma:** 20 coinlik evren bugünkü listeden seçildi; dönem başında var olup sonra düşen coinler yok. Bu, bütün basamakları iyimser yöne iter.

7. **Madde 4'teki F2 satırının doğru okunuşu (eleştiri 2026-12-07 küçük 5; 8 Ara otonom oturum):** yerinden edilen işlemler zaten zararlıydı (toplam −19 $);
   çıkmaları sonuca **+19 $** katkı yaptı. "Ek maliyet +535 $" bileşenlerin (işlem kârlarının) içindedir, ayrıca toplanmaz. Aritmetik: −413 + 19 + 71 (ortak işlemler) = −323 $.
   Tablodaki "kaybı yalnız −19 $" ifadesi bu anlamda okunmalıdır; sayılar değişmedi.

Karar değişmedi: güçlü alternatif yok, sıklık artırılmaz.

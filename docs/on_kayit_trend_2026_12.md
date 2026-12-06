# Ön kayıt — kısa vadeli trend takibi ailesi (K-TREND-3), 5 Aralık 2026

Bu dosya veri analizinden ÖNCE yazıldı. K-TREND-1/2 (sert harekete sabit süre katılma) sonuçları biliniyor; bu aile ayrıdır
(dinamik giriş/çıkış). Yeni altyapı yok: mevcut 1 s perp verisi + K-KRIPTO-1 bekletme betiği + Binance metrik arşivi.

## Dönemler (parametre seçimi ile doğrulama ayrı)
- **IS (seçim):** 2022-01 – 2024-12. **OOS1:** 2025-01 – 2026-06 (veri zaten indirildi ama bu aile için hiç bakılmadı).
- **OOS2 (bekletme):** 2026-07 – 2026-11, `kripto_bekletme.py` ile bu dosya commit'lendikten SONRA çekilir.
- 3–4 Aralık 2026 olayı yalnız olay incelemesidir; hiçbir stratejinin kanıtı sayılmaz.

## Strateji ızgarası (tamamı raporlanır)
Evren: K-KRIPTO-1'in 20 USDT-M perp sözleşmesi. Zaman dilimleri: 1 s ve 4 s (1 s'den türetilir). Her kural iki yönlü (long+short).
- **Girişler (4 × 2 zaman dilimi = 8):** D20 (kapanış önceki 20 mumun en yükseğini/düşüğünü kırar), D55, EMAX (EMA12 × EMA48
  kesişimi), PB (trend devamı: EMA20>EMA50 ve kapanış>EMA50 iken mum EMA20'ye değip üstünde kapanır; short ayna).
  Giriş: sinyal mumunun ardından gelen mumun açılışı. Sembol başına aynı anda tek pozisyon.
- **Stoplar (2):** F = sabit % (1 s: %2, 4 s: %4), A = 2 × ATR14 (oynaklığa göre).
- **Çıkışlar (7):** kâr al R ∈ {1; 1,5; 2; 3; 4} (en çok 200 mum), TR = hareketli stop (3 × ATR, en uç fiyattan), TB = trend bozulması
  (D: ters yönde yarı uzunlukta kanal kırılımı; EMAX: ters kesişim; PB: kapanışın EMA50'yi ters kesmesi). Hepsinde ilk stop geçerli.
  → 8 × 2 × 7 = **112 temel strateji.**
- **Koşullu filtreler (8 giriş × 5 = 40)**, yalnız önceden sabitlenmiş kanonik çıkış A + TR ile: V (sinyal mumu hacmi > 20 mum ort.
  × 1,5), FU (long yalnız son fonlama ≤ %0,01, short yalnız ≥ %0,01: kalabalığın tersi), TK (alıcı hacim payı long > 0,55 / short
  < 0,45), BT (yalnız BTC 4 s EMA50/EMA200 yönünde), OI (son 24 s açık pozisyon artışı; yalnız metrik verisi olan 6 sembolde).
- **Aile büyüklüğü: 152.**

## Maliyet ve gerçekçilik
Her yön: taker %0,05 + yarım makas %0,01 + kayma %0,02. Stop çıkışında ek %0,05 kayma; mum stop'un ötesinde açılırsa açılıştan çıkış.
Fonlama gerçek oranlarla. Aynı mumda hem stop hem hedef görülürse **stop** sayılır (kötümser); iyimser varsayımla fark ayrıca raporlanır.

## Sermaye
1.000 $ başlangıç; işlem başı risk o anki sermayenin %1'i (ayrıca %0,5 ve %2 duyarlılık); açık pozisyonların toplam riski en çok %5,
toplam nominal en çok 3×; sınır doluysa sinyal atlanır. Bileşik. Düşüş kapalı işlem sermayesinden ölçülür.
10 / 100 / 1.000 işlem: gerçek kronolojik sıradaki TÜM ardışık pencereler. %25 / %50 kayıp olasılığı: 20 işlemlik bloklarla
durağan blok bootstrap (10.000 yol). Rejim: girişte BTC 30 g getirisi (> +%10 boğa, < −%10 ayı, arası yatay) ve BTC 30 g
oynaklığı (son 1 yıl medyanının üstü/altı). Long ve short ayrı.

## Çoklu test ve karar kuralı
- Her stratejinin OOS1 net beklentisi (R) için haftaya kümeli tek yönlü t; 152 strateji üzerinde Benjamini–Hochberg %5.
- IS'te net beklentisi en yüksek 5 strateji (seçim yalnız IS ile) → OOS1 ve OOS2'de Bonferroni α = 0,05/5.
- "Kenar var" demek için: IS seçimi + OOS1 Bonferroni + OOS2'de pozitif beklenti. Biri doğrulanırsa sicile ayrı doğrulayıcı
  kayıt açılır (LORD++). Hiçbiri doğrulanmazsa sonuç olduğu gibi yazılır.

## 3–4 Aralık olay incelemesi
Binance 1 dk perp/spot (BTC), 5 dk açık pozisyon/long-short oranı/taker hacmi (metrik arşivi), fonlama, haber yayın saatleri
(kaynaklı). Her aşamada "o an bilinen" bilgi; hangi kural ne zaman sinyal üretirdi; giriş, stop, çıkış ve maliyet sonrası sonuç.
Aynı koşulların (aynı kural sinyali + aynı fonlama/OI/hacim durumu) geçmişteki tüm örnekleri ve sonraki seyirleri.

---
# K-REJİM-1 — koşula göre strateji seçimi / işlem yapmama (5 Aralık 2026, veri analizinden önce)

Soru: tek strateji yerine, işlem anında bilinen koşullara bakarak hangi stratejinin (ya da hiçbirinin) çalışacağını önceden
seçebilir miyiz? Seçimin kendisi bir tahmindir; ileriye dönük (walk-forward) sınanır.
Dürüstlük notu: 2022-01 – 2026-11 işlem sonuçlarını K-TREND-1/2/3'te gördüm. Walk-forward seçimde geleceği kullanmaz, ama aday
listesi ve değişkenler o bilgiyle yazıldı; bu yüzden buradaki sonuç "yarı-örneklem dışı"dır. Kesin doğrulama 2026-12 sonrası
ileri veride yapılır.

**Adaylar (5, sonuçlara göre değil mekanizmaya göre; K-TREND-3 kanonik çıkışı A-TR):** trend: D20-4s-A-TR, D55-4s-A-TR,
EMAX-4s-A-TR, PB-4s-A-TR; tepki: K-TREND-1'in aynası (24 s getirisi ≤ −%5 → long, ≥ +%5 → short, 24 s tutma, sembol başına
tek pozisyon), maliyet K-TREND-3 ile aynı (yön başı %0,08 + fonlama), R = net / (2×ATR14(4 s)/fiyat).

**Durum değişkenleri (işlem anında bilinen; yöne göre işaretlenenler × yön):** BTC 30 g getirisi (×yön), sembolün 30 g oynaklık
yüzdeliği (son 1 yıl), oynaklık değişimi (7 g / 30 g), trend verimliliği (30 g |net getiri| / Σ|saatlik getiri|), fonlama son 3 gün
ort. (×yön), 24 s hacim / 30 g ort., 24 s alıcı payı − 0,5 (×yön), likidite (24 s Amihud / 90 g medyan), 24 s getiri (×yön).
Yalnız metrik verisi olan 6 sembolde ek: OI 24 s değişimi, tasfiye vekili (24 s içinde |saatlik getiri| > 1,5 σ ve OI düşüşü
olan saat sayısı, getiri yönüne göre işaretli ×yön). Haber zaman damgası geçmiş için yok → haber kaynaklı satış sistematik
test edilemez; vekili oynaklık sıçraması + tasfiye vekili.

**Yöntem:** aylık walk-forward; eğitim 2022-01'den ilgili aydan önceki son işleme kadar (genişleyen), ilk tahmin ayı 2023-07.
Her aday için ridge (λ = 10, değişkenler eğitim ort./sd ile standartlaştırılır, eksik = 0) ile işlem R'si tahmini;
tahmin > 0 ise işlem alınır, değilse "işlem yapma". Eğitimde yalnız çıkışı tahmin anından önce gerçekleşmiş işlemler.
**Ana ölçüt (aday başına, 5 test, Bonferroni α = 0,01):** seçilen işlemlerin ortalama R'si − aynı adayın tüm işlemlerinin
ortalama R'si > 0 (haftaya kümeli, tek yönlü). Ayrıca seçilenlerin kendi ortalaması > 0.
**Tanımlayıcı:** her değişkenin tek başına walk-forward açıklayıcılığı (tahmin–gerçekleşen Spearman, BH %5); "işlem yapma"
koşullarının sıklığı; seçilen işlemlerle 1.000 $ / %1 risk / toplam risk ≤ %5 portföy.

---
# K-REJİM-1b — güvenilirlik sürümü (5 Aralık 2026 13:45, yeni analizlerden önce)

K-REJİM-1 ve onun ileri testi (K-REJIM-1-ILERI) DEĞİŞMEZ. Bu ayrı bir sürümdür. Düzeltilen sorunlar (GPT, 5 Ara):
- v1 portföyünde 25.980 sinyalin yalnız 2.200'ü, 11.400 seçilmişin yalnız 2.314'ü alınmıştı (toplam risk %5 sınırı); "1.000 → 4.770 $"
  bu küçük alt kümeden geliyor. v1'de aynı sembolde farklı stratejilerle eş zamanlı pozisyon açılabiliyordu.
- v1 işlem listesinde reddedilen bir sinyal, o stratejinin sonraki sinyallerini yine de "engellemişti" (liste, her sinyalin alındığı
  varsayımıyla üretilmişti).
- Tepki adayında stop yoktu; R paydası (2×ATR) gerçek risk değildi (en kötü işlem −17 R).

**1b tanımları:**
- Her sinyal bağımsız simüle edilir (önceki sinyal alınmadıysa sonraki girişi engellemez). Trend adayları: K-TREND-3 kuralları aynen.
  Tepki adayı: 2×ATR14(4 s) **gerçek stop** + 24 s süre çıkışı (saatlik mumlarla; aynı mumda stop önce).
- Seçici: K-REJİM-1'in 9 değişkeni, ridge λ = 10, aylık genişleyen walk-forward (ilk tahmin 2023-07), eşik 0. Eğitim: bağımsız sinyal
  işlemleri, çıkışı tahmin ayından önce olanlar.
- Portföy (gerçekleştirilebilir): 1.000 $, işlem başı %1 risk, kronolojik; **sembol başına tek pozisyon (tüm stratejiler toplamı)**,
  toplam açık risk ≤ %5, aynı yöndeki toplam risk ≤ %3, nominal ≤ 3×. Reddedilen sinyal hiçbir şeyi engellemez. Tüm atlama nedenleri sayılır.
  Düşüş: saatlik piyasa değerlemesiyle (açık pozisyonlar dahil).
- Raporlanacak: yıllık/aylık getiri; 10/100/1.000 alınmış işlem pencereleri; maliyet ×0,5/×1,5/×2; işlem sayısı.
- Karşılaştırmalar (seçicinin ilave bilgi üretip üretmediği): (a) aynı ay içinde aynı sayıda rastgele seçim (500 tekrar),
  (b) basit oynaklık filtresi: oynaklık yüzdeliği < 0,5 ise al, (c) seçici portföyün saatlik net yön maruziyetini 20 coin eşit ağırlıklı
  endekse uygulayan portföy (yalnız piyasa yönü), (d) filtresiz portföy.
- Dondurma etkisi: 2024-12'de dondurulmuş model 2025-01 – 2026-11'e uygulanır, aylık yeniden eğitilenle karşılaştırılır.

**İleri test ek ölçütleri (K-REJIM-1b-ILERI, 2026-12-05 – 2027-11-30):** v1 kararı değişmez; buna ek olarak ayrı kayıt:
(i) seçilen işlemlerin maliyet sonrası ortalama R > 0 (haftalık blok bootstrap, tek yönlü), (ii) 1b portföy kuralıyla gerçekleştirilebilir
getiri > 0, (iii) seçilen − atlanan > 0. Ara raporlar 10/30/100 tamamlanmış seçilmiş canlı işlemde yalnız betimleyici.
Canlı uyarı v2: vadeli (fapi) veri, 365 günlük oynaklık penceresi, tüm sinyaller (seçilen ve reddedilen) kaydedilir, giriş fiyatı
bildirim zamanından sonraki ilk 1 dk mumun açılışı + %0,02 kayma.

Not (5 Aralık otonom oturum, eleştiri 2026-12-04 önemli 1): K-REJIM-1-ILERI ve K-REJIM-1b-ILERI sonuçlandırılırken `lord_alfa` ile birlikte
tutucu α (F15-TALEP "gecmedi" sayılarak) raporlanır; uygulama kararı tutucu α ile verilir (`docs/on_kayit_kazanc_2026_12.md` başındaki kural 1).
Sicil kararı ve test tanımı değişmez.

---
## Ek not (5 Aralık, eleştiri 2026-12-05 önemli 2 ve küçük 2 üzerine; ilk canlı ay kapanmadan, sonuç görülmeden)
- **Dondurulmuş kod:** K-REJIM-1-ILERI → `3d67c8c` (`scripts/kazanc/k_rejim.py`, `config/rejim_model.json`).
  K-REJIM-1b-ILERI → `26002a3` (`scripts/kazanc/k_rejim_1b.py`, `config/rejim_model_v2.json`).
- **Zaman:** K-REJİM-1b ön kaydının içindeki "13:45" yanlıştır; esas olan commit saati `e6e7633` 13:28:49 +03. Analiz commit'i `26002a3`
  13:33:43 +03, yani ön kayıttan sonra.
- **K-REJIM-1-ILERI p tanımı:** dört trend adayı birleşik; ileri dönem işlemlerinde "seçilen − tümü" ortalama R farkı; takvim haftası blokları,
  B = 5.000 bootstrap, tek yönlü p = P(fark ≤ 0). Karar tutucu α ile (on_kayit_kazanc kural 1).
- **K-REJIM-1b-ILERI p tanımı (kesişim-birleşim):** p = max(p_i, p_ii, p_iii). Hepsi takvim haftası blokları, B = 5.000, tek yönlü:
  (i) seçilen işlemlerin ortalama R'si ≤ 0; (ii) 1b sanal portföyünün haftalık MTM log getirilerinin ortalaması ≤ 0;
  (iii) seçilen − atlanan ortalama R ≤ 0. Sicile bu p yazılır; karar tutucu α ile.
- **Canlı veri kaynağı (sürüm notu, karar kuralını değiştirmez):** vadeli mum ve fonlama uç noktaları GitHub sunucularından 451 (bölge kısıtı)
  döndüğü için canlı uyarı v2 mumları spot (data-api.binance.vision), fonlamayı günlük premium endeksi arşivinden vekille hesaplar.
  Tarihsel karşılaştırma (5 sembol): fiyat tabanlı 5 değişkende spot–vadeli korelasyonu 0,999–1,0; hacim24 0,91–0,96; likidite 0,22–0,90;
  alıcı payı 0,23–0,51; model kararının (al/alma) uyumu %91–95. İleri test kararları vadeli arşiv verisiyle (data.binance.vision) yeniden hesaplanır.

---
## Canlı uyarı v3 ve iki ayrı deney (5 Aralık 2026; commit saati esas)
- **E-ARSIV-VADELI = K-REJIM-1b-ILERI:** kararı yalnız bu deney verir. Veri: data.binance.vision vadeli arşivi (aylık/günlük, gecikmeli), aynı
  tarihsel kurallar ve sinyal evreni (her saat/4 s sinyali, sinyal mumunun ardından gelen açılışta giriş). Önceden yazılı p tanımı aynen.
- **E-CANLI-SPOT = kripto_uyari_v3.py:** yalnız betimleyici; "bildirim aldıktan sonra değerlendirilebilir mi" sorusu. Spot mumlar, giriş bildirim
  BAŞARIYLA gönderildikten sonraki ilk 1 dk açılışı (reddedilenler aynı karar anı), fonlama ayrı sütunda gerçek ödemelerden. 4 s'te bir çalıştığı
  için tepki sinyalleri 0–3 saat gecikmeli olabilir; gecikme ≤ 1 s olanlar ("eş zamanlı") ile diğerleri ayrı raporlanır. İki deneyin sonuçları birleştirilmez.
- v2 (5 Ara 13:33–14:40 arası, 2 sanal pozisyon) durduruldu; defteri değiştirilmeden korunur. v2'de bulunan hatalar: giriş öncesi mum kısmı stop
  hesabına giriyordu; geçmiş ATR yoksa güncel ATR kullanılıyordu; bildirim zamanı gönderim değil hesap anıydı; kayma iki kez sayılıyordu (%0,02 giriş +
  maliyet içinde); R paydası tespit fiyatına göreydi; fonlama vekili ödeme zamanlarını temsil etmiyordu; özkaynak yalnız kapanmış işlemlerle güncelleniyordu.
  Bunların küçük kontrollü testleri `tests/test_kripto_v3.py` (8 test).
- `config/rejim_model_v2.json` içindeki "canlı v2 de vadeli veri kullanır" notu yanlıştır; dosya dondurulmuş (26002a3) olduğu için değiştirilmedi.
- Rastgele karşılaştırma: ön kayıt 500 tekrar diyordu, ilk raporda 200 tekrar koşuldu (hata). 500 tekrarla yeniden koşuldu: medyan 532 $
  (%5 295 – %95 926); 500'ün hiçbiri seçiciye (1.746 $) ulaşmadı.

---
## K-REJİM-1c (5 Aralık 2026; ayrı ileri deney, beşli deney DEĞİŞMEZ)
Gerekçe (keşif, kanıt değil): tarihsel 1b'de 4 trend adayıyla portföy 2.359 $, maliyet ×2'de 1.157 $; tepki portföyde −269 $. Bu sonuç SONRADAN görüldüğü
için doğrulama değildir. K-REJIM-1c-ILERI: aynı model katsayıları (`config/rejim_model_v2.json`, 26002a3), aynı 1b portföy kuralı, yalnız D20/D55/EMAX/PB
4 s A-TR; dönem 2026-12-05 – 2027-11-30; E-ARSIV-VADELI verisiyle sonradan hesaplanır (canlı uyarı değişmez). p tanımı 1b-ILERI ile aynı
(üç tek yönlü p'nin en büyüğü, takvim haftası blok bootstrap, B = 5.000). Karar tutucu α ile.
2025 mekanizma notu: sinyal düzeyinde seçilen trend sinyalleri 2025'te de pozitifti (+0,060 R; tümü −0,050, atlanan −0,157). Portföy kaybı, portföyün
seçilmiş sinyallerin küçük bir kısmını (sıra ve kapasiteyle) alması ve kazancın >3R kuyruk işlemlerine bağlı olmasından geliyor; BTC'nin 2025 trend
verimliliği dört yılın en düşüğüydü (0,17). Yeni filtre türetilmedi.

---
## Ek not 2 (6 Aralık 2026 otonom oturum; eleştiri 2026-12-05-2 önemli 2, önemli 4, küçük 1 — ileri dönem verisi OKUNMADAN)
Bu notu yazan oturum `sanal-islem-veri`, v3 defteri ve vadeli arşivin 2026-12-05 sonrası hiçbir satırını açmadı.
- **LORD++'a giren trend ileri testleri:** yalnız K-REJIM-1-ILERI ve K-REJIM-1b-ILERI (ikisi de tarihsel keşifte ön kayıtlı ölçütle aday olan kuralların
  birebir ileri dönemi). **K-REJIM-1c-ILERI iptal edildi** (sicilde `K-REJIM-1c-ILERI-IPTAL` satırı): 4 trend alt kümesi 1b sonucu görüldükten sonra
  seçildi ve 1b-ILERI ile büyük ölçüde aynı işlemleri sınıyor. 1c yine hesaplanır ama yalnız **betimsel** raporlanır, p sicile yazılmaz.
  1-ILERI ve 1b-ILERI de ilişkilidir (aynı sinyal evreni); ikisi ayrı LORD++ sırası tüketir — bu, çoklu test açısından tutucu yöndedir; değiştirilmedi.
- **1b-ILERI (ii) muhasebesi:** p_ii'nin "1b sanal portföyünün haftalık MTM log getirileri" serisi dondurulmuş motorun MTM döngüsüyle DEĞİL,
  `scripts/kazanc/mtm_duzeltme.py` (`mtm_cift_sayimsiz` + `haftalik_log_getiri`, birim testleri `tests/test_mtm_duzeltme.py`, bu commit) ile hesaplanır:
  işlem seçimi ve boyutu dondurulmuş `portfoy()` (26002a3) çıktısı `islem` tablosundan aynen; saatlik ızgara (SAAT) ileri döneme uzatılır; özkaynak
  gerçekleşen getiriyi çıkışı içeren saat diliminden itibaren, açık işaretlemeyi yalnız o dilimden önce sayar. Haftalar pazartesi 00:00 – pazar 23:00 UTC,
  her haftanın son saatlik değeri; ilk hafta dönem başı özkaynağı 1.000 $'a göre. (i) ve (iii) değişmez (işlem düzeyi R; MTM kullanmaz).
  Eski (çift sayımlı) p_ii de karşılaştırma için betimsel raporlanır.
- **Dönem başlangıcı (küçük 1):** ileri dönem, her testin sicil kayıt zaman damgasından SONRA oluşan ilk sinyalle başlar
  (1-ILERI: sinyal zamanı > 2026-12-05T10:07:19Z; 1b-ILERI: > 2026-12-05T10:28:49Z). Kayıttan önce oluşmuş/izlenmiş sinyaller (ör. 2026-12-05 08:00 UTC'deki 3 trend
  sinyali) yalnız betimseldir. Bitiş değişmez (2027-11-30).

## Ek not 3 (eleştiri 2026-12-06 önemli 3; ileri dönem verisi OKUNMADAN; saat için commit'e bakınız)

Bu notu yazan oturum `sanal-islem-veri` dalını, v3 defterini ve 2026-12-05 sonrası arşiv satırlarını açmadı.

**1b-ILERI (ii) ileri portföyün başlangıç durumu**
- `portfoy()`'e **yalnız dönem başından (kayıttan sonraki ilk sinyal) sonraki sinyaller** verilir. Tarihsel sinyaller verilmez.
- Özkaynak **1.000 $** ile, **açık pozisyon yok** olarak başlar.
- Kayıttan önce açılmış sinyallerin (5 Ara 08:00Z dahil) işlemleri ileri portföye girmez; kapasite ve sembol kilidi tutmaz.

**`haftalik_log_getiri` için kural**
- İlk haftanın paydası, serinin dönem başındaki değeridir.
- Bu değer 1.000 $'dan farklıysa hesap hata verir. Tarihsel kazancın ilk haftaya sızmasını önleyen bir güvencedir; kod, ileri hesap betiği yazılırken birim testiyle eklenecek.

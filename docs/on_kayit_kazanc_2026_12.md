# Kazanç araştırması — keşif protokolü ve ön kayıt (Aralık 2026)

> **Kurallar (5 Aralık 2026, eleştiri 2026-12-04 önemli 1 ve küçük 3):**
> 1. *Tutucu α.* Sonradan denetimde "boyut riski" alan bir keşif (şu an: F15-TALEP) sicilde "gecti" kalır, ama LORD++ servetini
>    büyütür. Bundan sonraki her doğrulayıcı test için iki eşik birlikte raporlanır: `lord_alfa` (sicil kararı) ve **tutucu α**
>    (= aynı hesap, boyut riski alan keşifler "gecmedi" sayılarak; kod: `sicil.oku()` kopyasında F15-TALEP durumu "gecmedi" yapılıp
>    `sicil.lord_alfa`). **Raporlarda ve gölge defter/uygulama kararlarında tutucu α bağlayıcıdır**: p tutucu α ile lord_alfa arasında
>    kalırsa sicil "gecti" yazar ama belge "boyut riski sonrası geçmedi; uygulamaya alınmaz" der. 5 Aralık'taki değerler (sıra 14):
>    lord_alfa 0,000777, tutucu 0,000609. Açık doğrulayıcılar K-REJIM-1-ILERI ve K-REJIM-1b-ILERI (veri henüz oluşmadı) bu kurala tabidir.
> 2. *İptal.* Kayıtlı bir doğrulayıcı test yalnız sicile `sicil.kaydet(id=..., tur="iptal", ilgili=<id>, durum="iptal", ...)` ile yazılmış
>    tarihli bir iptal satırıyla iptal edilir; düz yazıdaki "iptal" beyanı geçersizdir. Ölçüm/özet araçları `tur == "iptal"` satırlarını açık
>    iş saymaz (F24-INSAAT-IPTAL satırının durumu tarihsel olarak "kayitli" kalır; sicil geçmişi düzeltilmez).
>
> **Kurallar 3–4 (6 Aralık 2026 otonom oturum, eleştiri 2026-12-05 önemli 1 ve 2026-12-05-2 önemli 2, küçük 3):**
> 3. *Aday kapısı.* Bir taramanın ön kayıtlı aday tanımını geçmeyen kural (ör. OOS BH geçti ama IS ≤ 0) için doğrulayıcı (LORD++) test açılmaz;
>    yalnız betimsel izleme yapılır. İstisna ancak ön kayıtta yazılı gerekçe + İbrahim'in açık onayıyla ve "aday tanımını geçmedi" etiketiyle.
>    Bir doğrulayıcının kuralı, ait olduğu taramanın sonucu görüldükten SONRA seçilmiş bir alt küme ise (1b→1c gibi) aynı kural geçerlidir.
> 4. *Kod zaman damgası.* Tarama ve doğrulayıcı analiz kodu, sonuç dosyasından ayrı ve ÖNCE commit edilir (sonuçla aynı commit'e konmaz);
>    olmuyorsa çıktı dosyasının başına kod commit'i ve çalıştırma zamanı (UTC) yazılır.

Bu belge kilitli deneylerden (config/kilit.json, Ocak 2027 makro testi, D1–D5) ayrıdır ve onları değiştirmez.
Amaç: küçük sermayeli bir bireyin, yüksek frekans ve ayrıcalıklı veri olmadan uygulayabileceği,
maliyet sonrası ekonomik değer üreten kuralları bulmak. Sistem işlem yapmaz.

## Dönemler (veri: data/ekotakip.db, Yahoo/EVDS günlük kapanış)
- **Keşif:** 2005-01-01 – 2014-12-31. Izgara denemesi yalnız burada.
- **Doğrulama:** 2015-01-01 – 2021-12-31. Aile başına TEK yapılandırma, bu belgeye işlendikten sonra çalıştırılır.
- **Son sınav:** 2022-01-01 – 2026-11-27. Doğrulamayı geçen aileler için tek sefer; sonuca göre kural değiştirilmez.

## Ortak kurallar
- Sinyal yalnız t−1 ve öncesi kapanışlarla hesaplanır (yabancı piyasa kapanış saati farkı nedeniyle), pozisyon t kapanışında alınır.
- Boşta para TL mevduatta (TP.TRY.MT01, %17,5 stopaj sonrası, günlük 1/252).
- Tek yön maliyet: XU100/XBANK %0,15, USD/TRY %0,30 (banka makası için ayrıca %0,50 duyarlılık).
- Ölçüt: mevduata göre net fazla getiri (yıllık) ve al-tut ile fark; hareketli blok bootstrap (blok 20 gün, 2000 tekrar, tohum 20261201).
- Daha önce sınananlar tekrar edilmez: fiyat trendi/kırılım/stop (D1), 12 ay momentum (D5), makro skor.

## Aileler ve keşif ızgarası
| Kod | Mekanizma | Varlık | Izgara |
|---|---|---|---|
| F1 | Oynaklık hedefleme: ağırlık = min(1, σ*/σ̂), σ* = σ̂'nin o güne kadarki medyanı; haftalık ayar | XU100, XBANK | σ̂ penceresi {20, 60} gün |
| F2 | Küresel risk kaçışı: VIX, son 252 günün q yüzdeliğini aşınca USD tut, değilse TL mevduat | USD/TRY | q {0,8; 0,9} |
| F3 | ABD'den yavaş yayılım: S&P 500'ün son k günlük getirisi > 0 ise 5 gün XU100, değilse mevduat | XU100 | k {1, 5} |
| F4 | Gelişen ülke kur öncülüğü: ZAR/BRL/MXN ortalama 5 günlük değer kaybı > e ise 5 gün USD | USD/TRY | e {%1; %2} |
| F5 | Ay dönümü: ayın son işlem gününden önceki d. kapanışta gir, 3. işlem günü kapanışında çık | XU100 | d {1, 2} |
| F6 | Aşırı düşüş sonrası tepki: günlük getiri < −z·σ̂60 ise 5 gün XU100/XBANK | XU100, XBANK | z {2, 3} |

## Keşiften doğrulamaya geçiş kuralı
Her ailede keşif net fazla getirisi en yüksek yapılandırma seçilir (F1'de Sharpe farkı). Aile, keşifte
bu değer > 0 ve tek yönlü bootstrap p < 0,10 ise doğrulamaya geçer. Seçilen yapılandırmalar aşağıya,
doğrulama çalıştırılmadan ÖNCE işlenir.

## Doğrulama geçme ölçütü (2015–2021)
1. Net fazla getiri (F1: Sharpe farkı) > 0.
2. Tek yönlü bootstrap p, doğrulamaya geçen aile sayısı üzerinden Holm düzeltmesiyle < 0,05.
3. Her iki alt dönemde (2015–2017, 2018–2021) işaret pozitif.
4. %0,50 USD makası ya da maliyetin iki katı altında işaret korunuyor (yalnız raporlanır, ölçüt değil).

## Keşif sonucu (2005–2014) ve seçilen yapılandırmalar
| Aile | Seçilen | Ölçüt | p | Karar |
|---|---|---|---|---|
| F1 | XU100 L20 | Sharpe farkı +0,097 | 0,102 | Geçmedi (sınırda; L60 p 0,055 ama seçim kuralı en yüksek ölçütü alır) |
| F2 | q0,9 | yıllık −%4,4 | 0,94 | Geçmedi (TL faiz farkı, kaçış dönemlerinin kazancından büyük) |
| F3 | k1 | yıllık +%2,0 | 0,36 | Geçmedi |
| F4 | e%2 | yıllık −%6,0 | 0,99 | Geçmedi |
| F5 | d2 | yıllık +%2,6 | 0,27 | Geçmedi |
| F6 | XBANK z3 | yıllık +%2,7 | 0,040 | **Doğrulamaya geçti** |

Doğrulamaya yalnız `F6|xbank|z3` gider (Holm düzeltmesi tek aile için etkisiz).
Doğrulama görülmeden eklenen sıkılaştırma: keşifte yalnız 8 olay var; doğrulamada **en az 10 olay**
yoksa sonuç "yetersiz örnek" sayılır ve geçti denmez.

## Doğrulama sonucu (2015–2021) — F6
`F6|xbank|z3`: 12 olay, yıllık −%7,6 (p 0,945), iki alt dönemde de negatif. **Geçmedi.** İlk tur (F1–F6) sonuçsuz kapandı.

## Ek aile F7 — FOMC öncesi kayma (veri görülmeden eklendi)
- Literatür: Lucca–Moench (2015) ABD ve diğer büyük borsalarda karar öncesi 24 saatte anormal getiri buldu; sonraki çalışmalar etkinin 2015 sonrası zayıfladığını bildiriyor. Bu yüzden doğrulama zor bekleniyor.
- Tarihler: `data/kazanc/fomc_planli.csv` (eco3min kayıt CSV'si, federalreserve.gov ile çapraz kontrol; yalnız planlı toplantılar).
- Kural: FOMC karar günü BIST işlem günüyse, bir önceki BIST kapanışında XU100 al, karar günü BIST kapanışında sat (açıklama BIST kapandıktan sonra). Gidiş-dönüş maliyet %0,30.
- Birincil: XU100. İkincil (yalnız rapor): XBANK; S&P 500 klasik kapanış-kapanış penceresi.
- Ölçüt: olay başına mevduata göre net fazla getiri ortalaması; olay yeniden örneklemeli bootstrap (2000, tohum 20261201).
- Izgara yok. Keşif kapısı: ortalama > 0 ve p < 0,10. Doğrulama: ortalama > 0, p < 0,05, iki alt dönemde pozitif.

## F7 sonucu
- Keşif (2005–2014), birincil XU100: 75 olay, brüt +%0,30 ama gidiş-dönüş maliyet sonrası −%0,04, p 0,57. **Kapıdan geçmedi**; doğrulamaya gitmedi.
- Yalnız rapor (S&P 500, kapanış-kapanış): 2005–2014 olay başı +%0,40 (p 0,006); 2015–2021 +%0,04 (p 0,37); 2022–2026 −%0,04.
  Etki yayından (2011/2015) sonra kayboldu: McLean–Pontiff'in "yayın sonrası çöküş" bulgusunun bizim veride tekrarı.

## Tur 1 hükmü
7 aile (F1–F7), 0 geçen. Endeks düzeyinde, günlük kapanış verisiyle, herkesin gördüğü sinyallerle zamanlama
küçük yatırımcıya maliyet sonrası kazanç sağlamadı. F1 (oynaklık hedefleme) getiri değil, kayıp azaltma
aracı olarak sınırda kaldı (XU100 en büyük düşüş −%49'a karşı −%63).

## F8 — Asimetrik kazanç/kayıp (2'ye 1) kuralı (veri görülmeden eklendi)
- Soru: "Kazanınca 2, kaybedince 1" kuralı tek başına kâr üretir mi?
- Kural: her işlem gününün kapanışında gir; zarar durdur = −s, kâr al = +2s, s = 2 × son 20 günün günlük oynaklığı; en fazla 60 gün; çıkış kapanışta. Maliyet varlık başına (gidiş-dönüş).
- Ölçüm: isabet oranı, işlem başı mevduata göre net getiri; karşılaştırma: aynı günde girip AYNI süre tutan sıradan al-tut (kuralın katkısı = fark).
- Teorik beklenti (sürüklenme yoksa): isabet ≈ 1/3, beklenen kazanç ≈ 0 − maliyet.
- Varlıklar: XU100, XBANK, USD/TRY. Dönem: 2005–2026, alt dönemler ayrı raporlanır. Yön: yalnız alım (bireysel yatırımcı açığa satış yapamaz varsayımı).

## F8 sonucu (işlem başı, mevduata göre net, maliyet sonrası; parantez içi: aynı süre sıradan tutma)
| Varlık | 2005–2014 | 2015–2021 | 2022–2026 |
|---|---|---|---|
| XU100 | isabet %43, −%0,25 (+%0,06) | %42, −%0,41 (−%0,07) | %45, −%0,70 (+%0,18) |
| XBANK | %40, −%0,30 (+%0,21) | %42, %0,00 (−%0,55) | %50, +%1,02 (+%1,10) |
| USD/TRY | %34, −%1,01 (−%0,76) | %52, +%0,02 (+%0,30) | %84, −%0,92 (−%0,76) |
Kural, 9 karşılaştırmanın 8'inde sıradan tutmanın gerisinde. İsabet oranı kuralla değil, varlığın
nominal sürüklenmesiyle (enflasyon, kur kaybı) belirleniyor. **Geçmedi.**

## Tur 2 adayları (pozitif beklenen getirinin meşru kaynakları)
1. Yapısal küçük yatırımcı avantajı: halka arz eşit dağıtımı; komisyonsuz TEFAS fon geçişi.
2. Risk primi toplama: oynaklık (opsiyon satış) primi — VİOP opsiyon verisi erişimi yoklanacak; kuyruk riski ayrıca ölçülecek.
3. Kanıtlı tasarruf: A3 akaryakıt penceresinin TL karşılığı.
4. Hisse bazında kâr sürprizi (KAP verisi gerekir).

## F9 — Dev kural evreni (veri görülmeden eklendi)
Kullanıcı talebi: internette paylaşılan "binlerce" yöntemi tek tek denemek. Sitelerde paylaşılan kuralların
çok büyük kısmı aynı gösterge ailelerinin parametre varyasyonudur; bu yüzden aileler akademik evren
(Sullivan–Timmermann–White 1999; Hsu–Kuan; Bajgrowicz–Scaillet) örnek alınarak parametre ızgarasıyla üretilir.
- Aileler (yalnız kapanış fiyatı): filtre kuralı, hareketli ortalama kesişimi (bant + sabit tutma), destek/direnç
  kırılımı, kanal kırılımı, RSI (dönüş ve trend kipleri), Bollinger (dönüş ve kırılım), MACD, stokastik (kapanışla),
  değişim oranı/momentum, ardışık gün, z-skor dönüşü, haftanın günü, yılın ayı.
- Kipler: yalnız al/boşta (boşta para mevduatta). Sinyal t kapanışında, işlem t+1 kapanışında (1 gün gecikme).
- Varlıklar ve tek yön maliyet: XU100 %0,15, XBANK %0,15, USD/TRY %0,30, gram altın %1,00 (ons × USD/TRY / 31,1035).
- Keşif 2005–2014: her varlıkta (a) Hansen SPA testi, ölçüt = günlük net getiri − al-tut (ve ayrıca − mevduat);
  (b) Romano–Wolf adım adım testi (StepM, %5) ile tek tek anlamlı kurallar. Durağan bootstrap, ort. blok 20 gün, 1000 tekrar, tohum 20261201.
- Geçiş: StepM'nin anlamlı bulduğu kurallar (hiç yoksa evren "kazanç yok" sayılır) doğrulamaya (2015–2021) gider;
  orada kural başına net fazla getiri > 0 VE yeniden SPA (seçilenler arasında) p < 0,05 gerekir. Geçenler 2022–2026'da tek sefer raporlanır.
- Kalıcılık testi (her durumda raporlanır): keşifte en iyi %1'lik kuralların sonraki dönemlerdeki ortalaması vs evren ortalaması vs al-tut.

## F9 sonucu — 11.972 kural (varlık başına 2.993; 17 aile)
| Varlık | SPA p (al-tuta göre) | SPA p (mevduata göre) | StepM anlamlı kural | Keşifin en iyi %1'i → 2015–21 (al-tut) | → 2022–26 (al-tut) |
|---|---|---|---|---|---|
| XU100 | 0,58 | 0,47 | 0 | −%0,5 (+%3,2) | +%7,9 (+%9,6) |
| XBANK | 0,97 | 0,46 | 0 | −%9,1 (−%5,0) | +%14,0 (+%23,8) |
| USD/TRY | 0,66 | 1,00 | 0 | +%4,7 (+%17,0) | −%1,3 (−%3,2) |
| Gram altın | 0,95 | 0,88 | 0 | +%22,4 (+%24,3) | +%10,8 (+%13,1) |
(yıllık, mevduata göre net fazla getiri). Keşifte en iyi görünen kuralların t değerleri (en yüksek ≈2,9),
3.000 rastgele denemede şansla beklenen en yüksek değerin (≈3,4) altında. Geçmişin en iyi %1'i, sonraki
8 dönem karşılaştırmasının 7'sinde al-tutun gerisinde kaldı. **Hiçbir kural doğrulamaya geçmedi.**
Ayrıntı: data/kazanc/evren_ozet.json

## Kapsam kararı (1 Aralık 2026, GPT ve İbrahim talebi)
Önceki araştırma katmanı duraklaması genişletildi: kazanç araştırması artık hisse kesiti, şirket açıklamaları,
piyasa yapısı, taşıma/nakit yönetimi, türevler, alternatif veri ve finans dışı kazanç alanlarını kapsar.
Kilitli deneyler, Ocak 2027 makro testi, 5 ve 28 Aralık gözlem noktaları ve satın alma pilotu korunur. İşlem yapılmaz.
Not: 2022–2026 dönemi çok sayıda deneyde görüldü; artık "görülmemiş" son sınav sayılmaz. Bundan sonra kesin
doğrulama ileriye dönük gölge kayıtla yapılır; tarihsel veride dönem bölmeleri her deney için ayrıca ilan edilir.

## Motor denetimi (sentetik veri, scripts/kazanc/denetim.py)
- Avantajsız 10 rastgele yol × 2.993 kural: SPA p hiçbirinde < 0,05 değil; StepM 20 testte 0 yanlış keşif. ✔
- Zamanlama: getirisi 1 gün önceki harekete bağlı yolda kural kazanamadı (yıllık −%4 … −%21), 2 gün öncekine bağlı yolda kazandı (+%29 … +%44): 1 günlük işlem gecikmesi doğru, geleceği görme yok. ✔
- Güç: 10 yılda 3.000 kural arasında tek kuralın yakalanabilmesi için gerçekleşen Sharpe ≈ 1,8–2 gerekiyor; Sharpe ≈ 0,9–1,5 avantajlar SPA'da sınırda (p ≈ 0,05–0,3) ve StepM'de görünmüyor.
  **Yorum:** F9'un "0 kural" sonucu "Sharpe'ı ~1,5'in üstünde basit kural yok" demektir; daha küçük avantajları dışlamaz. Geniş arama gücü düşürür; mekanizma odaklı tek hipotezler çok daha güçlüdür.
- Denetlenemeyenler (veri eksik): temettü/bölünme düzeltmesi Yahoo'nun ayarlı kapanışına bağlı; endeks bileşen değişimi, borsadan çıkan şirketler, gerçek işlem fiyatı (kapanış seansı), vergi (BIST hisse kazancı stopajı %0) ayrıca modellenmedi.

## F10 — JKP faktörleri Türkiye'de (veri görülmeden)
- Veri: JKP ülke faktör getirileri, Türkiye, aylık, sınırlı değer ağırlıklı (vw_cap); eşit ağırlıklı yalnız rapor. Faktör yönleri JKP'nin literatür yönüdür (yön seçimi yapılmaz).
- Dönemler: keşif başlangıç–2009, doğrulama 2010–2017, son 2018–son veri.
- H10a (tek hipotez, seçim yok): 13 temanın eşit ağırlıklı bileşimi Türkiye'de pozitif getirili; ölçüt doğrulama + son dönemde ortalama > 0 ve t > 2 (Newey–West 6 gecikme).
- H10b (tarama): keşifte tek yönlü t'lere Benjamini–Hochberg FDR q=%10; seçilenlerin eşit ağırlıklı portföyü doğrulamada t > 2.
- Uygulanabilirlik: JKP getirileri uzun-kısa ve maliyetsiz; açığa satış kısıtı nedeniyle uzun bacak (üst tercil − piyasa) ayrıca raporlanır, başa baş maliyet hesaplanır.

## F10 sonucu (aylık, USD, maliyetsiz uzun-kısa; NW t)
- H10a Türkiye 13 tema bileşimi: keşif %0,00 (t 0,01), doğrulama %0,17 (t 2,54), son %0,12 (t 1,22). **Geçmedi** (son dönemde t < 2).
  Rapor: gelişen piyasalar bileşimi her dönemde pozitif (t 2,8 / 9,5 / 3,6) ama aylık %0,12–0,23 (yılda ~%1,5–2,8, maliyet öncesi).
- H10b: 137 faktör, FDR %10 ile keşifte 5 seçildi (temettü verimi, mevsimsellik, nakit akışı/PD, aktif/PD, yatırım büyümesi);
  birleşik portföy keşifte %1,92 (t 4,7) → doğrulamada %0,16 (t 0,9). **Geçmedi.** Uzun bacak da %0,07 (t 0,7).
- Gözlem (sayılmaz, sonradan bakış): tek başına temettü verimi (div12m_me) doğrulamada %0,81 (t 2,6) tuttu.

## H10c — temettü verimi, bağımsız örnekte (gözlemden sonra, son dönem görülmeden yazıldı)
- Türkiye 2018–2025 (bu faktör için henüz bakılmadı) ve gelişen piyasalar 2010–2025: ortalama > 0 ve NW t > 2.
  İkisi de geçerse ileriye dönük gölge takibe alınır; tarihsel olarak "doğrulandı" denmez.
- H10c sonucu: Türkiye 2018–2025 aylık %0,18 (t 0,31); gelişen piyasalar 2010–2025 %0,23 (t 1,53). **Geçmedi.**

## A3'ün gerçek parasal karşılığı (tasarruf, gelir değil)
Opet İstanbul motorin, 53 sinyal (2010–2025, yılda 3,3). Kural: sinyal günü sonraki 14 günün yakıtını şimdi al.
Ölçüm sinyal başına: fiyat avantajı ort. %0,92, erken ödemenin mevduat fırsat maliyeti %0,25, **net %0,67**
(medyan −%0,10: kazancın çoğu birkaç büyük zamdan geliyor; sinyallerin yarısında küçük kayıp).
Bugünkü fiyatla (54,25 TL/L) yıllık net: özel araç (2 haftada 40 L) ≈ **50 TL**; ticari araç (150 L) ≈ **180 TL**;
depolu şantiye/filo (5.000 L) ≈ **6.000 TL**. Bireye anlamsız, depolu filoya küçük ama gerçek.

## Mekanizma kataloğu
data/kazanc/mekanizma_katalogu.csv — GPT'nin 196 adayı + 12 yeni aday (Y1–Y12), her biri için durum, avantaj
kaynağı, neden kapanmadığı, veri, Türkiye'den erişim, risk ve en ucuz yanlışlama testi.

## F11 — Küresel faktör paneli (JKP, 95 ülke; veri indirildi, analiz öncesi yazıldı)
- Birim: ülke × ay × 13 tema, sınırlı değer ağırlıklı, USD, maliyetsiz uzun-kısa.
- Gruplar (MSCI'nin bugünkü sınıflaması, tarihsel değişiklikler yok sayıldı — sınırlılık): Gelişmiş 23 ülke; Gelişen
  (Türkiye HARİÇ) 23 ülke; Türkiye ayrı. Ortak küresel şok: her ay grup içinde ülkelerin eşit ağırlıklı ortalaması alınır,
  testler bu tek zaman serisi üzerindedir (ülkeler bağımsız gözlem sayılmaz).
- Dönemler: keşif 1990–2009, doğrulama 2010–2025.
- S1 (ortak çalışan tema): iki dönemde ortalama > 0 ve doğrulamada NW t'ye Holm (13 tema × 2 grup = 26) uygulandıktan sonra p < 0,05.
- S2 (yapıya bağlı): doğrulamada her tema için pozitif ülke oranı; S3 likidite: ülke tema ortalaması (2010–25) ile ülkenin
  ortalama hisse sayısının logu arasındaki eğim (tema başına, rapor).
- S5: Gelişmiş − Gelişen farkı (doğrulama, NW t, rapor). Türkiye: gelişen ülkeler içindeki sıra (rapor, ölçüt değil).

## GPT ikinci denetim — düzeltmeler (1 Aralık 2026 akşam)
- **F9 hükmü düzeltildi:** "kazanç yok" değil, "belirlenen araştırma evreninde (4 varlık, 2.993 kapanış kuralı/varlık, 2005–14 keşif,
  belirtilen maliyetler) istatistiksel olarak doğrulanmış kazanç bulunamadı". Güç eğrisine göre yalnız Sharpe ≳1,5 avantajları dışlıyor.
- **A3 rakamları varsayımsaldır:** tarihsel veriden hesaplanan tasarruf; gerçekleşmiş tasarruf değil. Sinyaller arasında en az 28 gün var
  (çakışma yok); 14 günlük yakıtın önceden depolanabildiği varsayıldı (özel araçta depo hacmi sınırı içinde).
- **F8** kapanış fiyatlı stop/hedef; gün içi stop emirlerine genellenemez (gün içi boşluk ve kayma modellenmedi).
- **F10/F11** USD bazlı, maliyetsiz uzun-kısa getiriler; TL cinsinden küçük yatırımcı getirisi değildir.
- **F7:** etkinin yayın sonrası kaybolması, yayının nedeni olduğunu kanıtlamaz (yalnız zamansal eşleşme).
- **Endeks ≠ ürün:** XU100/XBANK testleri endeks üzerinden; gerçek araç (BIST30 ETF, VİOP) takip farkı ve masrafı ayrıca hesaplanmadı.
- **Stopaj sabit %17,5 kabulü hatalı:** gerçek oranlar dönemle değişti (2013'ten itibaren vadeye göre farklı; 2020–2024 indirimli oranlar;
  fonlarda 23.12.2020–30.04.2024 arası %0, sonra %7,5 → %10 → %15 → %17,5). 2020–2024'te mevduat getirisi olduğundan düşük
  hesaplandığı için mevduata göre ölçülen stratejiler o dönemde **iyimser** görünmüş olabilir; olumsuz hükümler bundan etkilenmez.
  Ayrıca bu fark kendi başına bir nakit yönetimi mekanizmasıdır (para piyasası fonu %0 stopaj vs mevduat).
- **Mevduat 1/252 günlük:** hafta sonu/tatil faizi ve gerçek vade/yeniden yatırım modellenmedi; günlük para piyasası fonu yaklaşımına
  denk. Vadeli mevduatta kırılma maliyeti yok sayıldı (stratejiler lehine).

## Güç eğrisi (HAT 8, data/kazanc/guc_egrisi.json)
Yöntem: gerçek XU100 kural evreninin (2.991 kural) korelasyon ve kalın kuyruk yapısı korunarak sıfır hipotezi kuruldu (ortalama yalnız
işlem günlerinden çıkarıldı), yollar durağan bootstrap ile yeniden üretildi, tek kurala bilinen Sharpe gömüldü; 40 tekrar.
Not: ilk kurguda tüm günlerden ortalama çıkarmak seyrek kurallarda sıfır oynaklık yaratıp yanlış alarm üretti (%87); düzeltildi.
Düzeltilmiş kurguda sıfır avantajda yanlış alarm %2–15 (nominal %5; 40 tekrarla belirsiz, hafif iyimser olabilir).

| Yakalama olasılığı (10 yıl) | Sharpe 0,5 | 0,75 | 1,0 | 1,5 | 2,0 |
|---|---|---|---|---|---|
| Önceden kaydedilmiş tek hipotez | %40–48 | %68–88 | %82–100 | %100 | %100 |
| 3.000 kural içinde StepM (istikrarlı) | %0 | %5 | %32 | %78 | %98 |
| ... koşullu (zamanın ~%30'unda çalışan) | %2 | %0 | %12 | %50 | %68 |
| ... seyrek / zayıflayan | %0–5 | %5 | %18–30 | %68–78 | %90–95 |
| 3.000 bağımsız kural içinde | %0 | – | %20 | %75 | %100 |
5 yılda evren içi yakalama Sharpe 2'de bile %10–70. **Sonuç:** geniş taramada Sharpe < 1 avantajlar pratikte görünmez;
aynı avantaj tek, önceden kaydedilmiş hipotezle %70–100 olasılıkla yakalanır. Bu, mekanizma odaklı tek hipotez stratejisini doğrular.

## F11 sonucu (USD, maliyetsiz uzun-kısa, aylık; grup ortalaması tek seri)
S1 Holm sonrası geçen (iki dönemde pozitif, doğrulama t): Gelişen (TR hariç): momentum %0,62 (t 7,1), kâr büyümesi %0,30 (6,4),
kârlılık %0,30 (4,7), kalite %0,31 (4,0), değer %0,28 (3,5). Gelişmiş: momentum %0,48 (4,5), borç ihracı %0,18 (4,4), kâr büyümesi %0,22 (3,7).
Geçmeyen: düşük kaldıraç (iki grupta negatif), kısa vadeli dönüş, büyüklük, yatırım (gelişen), mevsimsellik ve tahakkuk (doğrulamada ~0).
S2: geçen temalar ülkelerin %91–100'ünde pozitif (ortak mekanizma). S3: ülke likiditesi (hisse sayısı) ile ilişki zayıf (|r| ≤ 0,29).
S5: gelişmiş−gelişen farkı anlamlı değil (yalnız borç ihracı t 2,0). Türkiye (rapor): büyüklükte 24 ülke içinde 2., momentumda 17.,
kârlılıkta 21.; Türkiye'de momentum pozitif (%0,43) ama gelişen ortalamasının altında.
**Uygulanabilirlik açık soru:** bu getiriler uzun-kısa ve maliyetsiz; TR yatırımcısı için yol yurtdışı uzun-yalnız faktör ETF'leri
(gelişen piyasa momentum/kalite) — maliyet ve takip farkıyla ayrı test edilmeli (Y11).

## F12 — Hipotez üreticilerinin karşılaştırması (ayrı araştırma ortamı: scripts/uretici/; test motoru değişmedi)
- Görev: 30 küresel varlık (döviz, emtia, endeks; Yahoo günlük kapanış, 2002–2026) üzerinde aylık kesitsel sinyal; her ay
  sinyale göre üst üçte bir al, alt üçte bir sat (eşit ağırlık), sonraki ay getirisi; dönüş başına %0,10 maliyet.
- Pencereler: **geri bildirim** 2004–2013 (üreticiler yalnız bunu görür); **doğrulama** 2014–2019 (seçim kapısı, üreticiye kapalı);
  **mühürlü son** 2020–2026 (hiçbir kola gösterilmez; en sonda tek sefer).
- Her kol en fazla 10 hipotez teslim eder (yalnız geri bildirim penceresine göre seçer).
- Kollar: A insan/literatür (10 önceden yazılmış hipotez); B rastgele formül (2.000 değerlendirme, en iyi 10);
  C evrimsel/genetik programlama (2.000 değerlendirme, en iyi 10); D–F dil modeli kolları — ücretli API gerektirdiği için onay bekliyor.
- Ölçütler: (1) doğrulamada Holm (kol içi 10) sonrası t > 2 geçen hipotez sayısı; (2) kolun 10 hipotezinin eşit ağırlıklı
  portföyünün doğrulama ve mühürlü dönem net Sharpe'ı; (3) değerlendirme sayısı ve işlemci süresi; (4) birim maliyet başına değer.

## F12 sonucu (A, B, C kolları; data/kazanc/f12_arena.json)
| Kol | Değerlendirme | Süre | 10 hipotezin portföyü: geri bildirim Sharpe (t) | doğrulama | mühürlü son | Holm geçen |
|---|---|---|---|---|---|---|
| A insan/literatür | 10 | <1 sn | 0,32 (1,0) | −0,01 (0,0) | 0,11 (0,3) | 0 |
| B rastgele formül | 2.000 | 52 sn | 1,48 (4,9) | **−0,88 (−2,3)** | 0,41 (0,9) | 0 |
| C genetik programlama | 2.007 | 89 sn | 1,52 (5,2) | **−0,76 (−2,0)** | 0,29 (0,7) | 0 |
- Geri bildirim penceresindeki performans aramanın genişliğiyle büyüdü (A < B < C), doğrulamada ise **tersine döndü**: B ve C
  anlamlı biçimde negatif. Seçim yanlılığının ölçülmüş bedeli: aylık ~%1–1,6 "görünür" getiri.
- C'nin en iyi 10'u neredeyse aynı formülün kopyaları (zskor(63) × işaret(...) / tepe_orani(5)) — kalabalıklaşma; AlphaAgent'ın
  özgünlük ve FactorMiner'ın korelasyon kısıtlarının çözmeye çalıştığı sorun.
- A'da "oynaklığa göre momentum" mühürlü dönemde t 2,0 ama doğrulamada 0,24 — sonradan bakış, sayılmaz.
- **Hiçbir kol doğrulanmış hipotez üretmedi.** D–F (dil modeli kolları) ücretli API gerektiriyor; onay bekliyor.

## Kapsam kararı 2 (1 Aralık 2026, İbrahim): sermaye kısıtı kaldırıldı
"Küçük sermaye" artık bir şart ya da eleme ölçütü değildir. Her mekanizma, sermaye ölçeğinden bağımsız araştırılır; sonuç
raporunda kapasite (hangi tutara kadar çalıştığı) ve gereken asgari sermaye ayrıca gösterilir.
Bu karar şunları açar: açığa satış/uzun-kısa portföyler (VİOP, yurtdışı aracı kurum), kaldıraçlı taşıma ve türev stratejileri
(teminat ve kuyruk riski modellenerek), kurumsal ölçekte nakit yönetimi (repo, DİBS, eurobond), büyük tutarlı satın alma/stok
zamanlaması (A3'ün depolu filo ölçeği), toplu ticari işlemler.
Değişmeyen: F9 ve F12'deki olumsuz sonuçlar sermayeden değil istatistikten kaynaklanır (geniş formül taramasının doğrulamada
tersine dönmesi); sermaye kısıtının kalkması bu hükümleri değiştirmez. Yapısal küçük yatırımcı avantajları (halka arz eşit
dağıtımı) araştırmada kalır, ama kapasitesi sınırlı bir mekanizma olarak işaretlenir.

## Donmuş araştırma ortamı v1.0 (scripts/donmus/, data/kazanc/sicil.jsonl)
SignalLab ilkesi: üretici fikir seçer, test kurallarını değiştiremez; bütün denemeler (başarısızlar dahil) sicildedir.
- **Sicil:** 20 geçmiş doğrulayıcı test (8 geçti) ve 9 tarama ailesi (16.177 hipotez) aktarıldı.
- **Çevrimiçi yanlış keşif kontrolü (LORD++, α=0,05):** Bundan sonraki her doğrulayıcı teste sırayla anlamlılık bütçesi verilir;
  ilk test p < 0,00125 (t ≈ 3,0), keşif olmadıkça sonrakiler p ≈ 0,0003–0,0001 (t ≈ 3,4–3,7). Keşifler bütçeyi yeniler.
  Bedeli: güç eğrisine göre tek hipotezde Sharpe ~1 avantaj 10 yılda ancak ~%50 olasılıkla geçer. Bu, toplam geçmişi hesaba katmanın fiyatı.
- **Hakem:** olay (plasebo tarihli), sinyal ve kesit testleri; geliştirme ≤2013, doğrulama 2014+ yalnız kayıtlı hipotezde, bir kez.
- Kesin doğrulama bundan sonra ileriye dönük gölge kayıtla yapılır.

## F13 — Halka arz eşit dağıtım (fiyatlar görülmeden yazıldı; sicil: F13-IPO)
- Veri: halkarz.com, 2020–2026 arzları (244 sayfa): fiyat, dağıtım yöntemi, bireysel katılımcı, kişi başı lot/TL, ilk işlem tarihi.
  Fiyat: Yahoo günlük kapanış (KOD.IS), ilk 30 işlem günü.
- Örneklem: yalnız "Eşit Dağıtım" arzları, kişi başı tahsis bilgisi olanlar.
- Kural R1 (birincil): ilk işlem günü ve sonrasında kapanış tavan (günlük getiri ≥ %9,5) olduğu sürece tut; tavan olmayan ilk
  günün kapanışında sat (en fazla 30 gün). R0 (rapor): ilk gün kapanışında sat. Maliyet: gidiş-dönüş %0,4 (komisyon + makas).
- Ölçüt: arz başına net getiri; doğrulayıcı test 2023-01-01 – 2026-11-30 arzlarında ortalama > 0, arz düzeyinde bootstrap
  (2000), tek yönlü p, LORD++ ile. 2020–2022 keşif/rapor.
- Ekonomik sonuç: kişi başı yıllık TL kazanç (tahsis TL × net getiri, yıl içinde toplam); yıl yıl seyir; kapasite = kişi başı
  tahsis (aile bireyleri ayrı kişi sayılır, yasal).
- Bilinen sınırlar: tahsis sonucu ilan tarihindeki katılımla belirlenir (katılan herkes aynı lotu alır); talep sırasında bloke
  tutarın fırsat maliyeti (birkaç gün) ihmal edildi, ayrıca raporlanacak.
- **F13 ek (getiriler görülmeden):** 196 eşit dağıtımlı arzın yalnız 95'inde kişi başı tahsis yazılı. Diğerlerinde sonuç tablosundan
  türetilir: kişi başı lot ≈ bireysel dağıtılan lot / bireysel kişi sayısı (yuvarlama artıkları nedeniyle yaklaşık). Örneklem buna göre genişletildi.

## F13 sonucu — **sicilde ilk LORD++ keşfi** (doğrulayıcı test 1: p 0,0005 ≤ α 0,00125)
Fiyat: İş Yatırım herkese açık geçmiş veri, düzeltilmemiş (HG_) kapanışlar; 239/244 arzda veri var. Elle kontrol: ALVES, ATATR, VBTYZ, ESEN.
| Yıl | Arz (eşit) | R1 ortalama | R1 medyan | R0 (ilk gün) | Zararlı arz | Ort. tavan günü | Kişi başı tahsis (ort.) | **Kişi başı yıllık net kazanç (R1)** |
|---|---|---|---|---|---|---|---|---|
| 2021 | 28 | %34 | %24 | %7,7 | %18 | 3,3 | 3.704 TL | ~43.700 TL |
| 2022 | 21 | %62 | %42 | %8,6 | %10 | 4,8 | 1.914 TL | ~21.000 TL |
| 2023 | 50 | %101 | %61 | %8,9 | %10 | 7,0 | 506 TL | ~23.900 TL |
| 2024 | 32 | %54 | %27 | %8,5 | %16 | 4,6 | 1.031 TL | ~9.200 TL |
| 2025 | 18 | %27 | %9 | %5,8 | %28 | 2,6 | 3.691 TL | ~10.500 TL |
| 2026 (Kas.) | 35 | %46 | %40 | %7,4 | %20 | 4,1 | 1.949 TL | ~19.300 TL |
(Nominal TL; 2020'de yalnız 2 arz.) Doğrulama penceresi 2023–2026: n=135, ortalama %65, medyan %44.
**Ekonomik yorum:** yüzde getiri çok yüksek ama mutlak tutar kişi başı tahsisle sınırlı: kişi başı yılda ~9–24 bin TL
(varsayımsal, geçmiş veriden; gerçekleşmiş değil). Bağlanan sermaye birkaç bin TL ve birkaç gün → ölçeği sermaye değil
**kişi sayısı** belirler (her yetişkin aile bireyi ayrı tahsis alır, yasal). Risk: arzların %10–28'i zararla kapanıyor
(en kötü −%10,4: ilk gün taban). Eğilim: 2025'te zayıfladı, 2026'da toparlandı.
Sınırlar: talep sırasında bloke tutarın fırsat maliyeti, kurum komisyon farkları, gelecekte SPK dağıtım kuralı değişikliği.
**Sonraki adım:** ileriye dönük gölge kayıt (her yeni eşit dağıtımlı arz önceden kaydedilir, R1 sonucu sonradan işlenir).

## Nakit yönetimi — stopaj kaması (scripts/kazanc/nakit_stopaj.py)
Stopaj tarihçesi (bireysel, TL): mevduat ≤6 ay %15 → 30.09.2020 %5 → 01.05.2024 %7,5 → 01.11.2024 %10 → 01.02.2025 %15 →
09.07.2025 %17,5. Para piyasası/borçlanma araçları fonu: %10 → 23.12.2020 %0 → 01.05.2024 %7,5 → %10 → %15 → %17,5
(Eylül 2026'dan itibaren kurumların para piyasası fonu kazancı %0 → %10). Kaynaklar: banka vergi tabloları ve Resmî Gazete haberleri.
Aynı brüt getiri varsayımıyla fonun vergi avantajı (yıllık puan): 2015–2019 0,46–0,89; 2020 0,19 (Ekim–Aralık mevduat avantajlı);
2021 0,83; 2022 0,78; 2023 1,28; 2024 0,78 (yalnız Ocak–Nisan); **2025–2026: 0**. 1 milyon TL için 2023'te ≈12.800 TL/yıl.
**Hüküm:** vergi kaması gerçek ve kesindi (fiyat tahmini gerektirmez) ama Mayıs 2024'ten beri bireyler için kapalı. Kalan nakit
yönetimi değeri brüt getiri farkı (banka/ürün) ve likiditede; bunun için TEFAS fon getirisi verisi gerekiyor (API değişti, yeni yol aranacak).
Öneri: Resmî Gazete hattına "stopaj kararı" dedektörü eklenmeli — kama yeniden açıldığında sistem bildirir.

## F14 — Satmama taahhüdünün bitişi (Claude önerisi; fiyatlar görülmeden yazıldı; sicil F14-LOCKUP)
- Mekanizma: ana ortakların 1 yıllık satış yasağı bitince arz baskısı (ABD'de Field–Hanka 2001: bitiş etrafında negatif anormal getiri).
- Örneklem: halkarz.com'da "Satmama Taahhüdü … 1 Yıl, Ortaklar" yazan, ilk işlem tarihi 2020–2025 olan arzlar; bitiş = ilk işlem + 365 gün,
  bitişi 2026-10-31'den önce olanlar.
- Ölçüt: piyasaya göre düzeltilmiş birikimli getiri CAR(0,+20) (hisse − XU100, işlem günü); doğrulayıcı H: ortalama < 0, olay düzeyinde
  bootstrap (2000), tek yönlü p, LORD++ (sıra 2). Rapor: CAR(−10,−1), ortalama ve medyan, olay sayısı.
- Ekonomik kullanım: taahhüt bitişinden önce satış (kaçınılan kayıp) ya da bu dönemde alımdan kaçınma.

## F14 sonucu — **karar vermeye yetmeyen veri** (doğrulayıcı test 2: p 0,157 > α 0,0015)
93 olay (bitişi 2024–2026; daha eski arzların sayfalarında taahhüt metni bu biçimde yok). Piyasaya göre CAR(0,+20): ortalama −%2,11,
medyan −%1,90, olayların %55'i negatif; CAR(0,+5) −%0,81; bitiş öncesi CAR(−10,−1) +%0,21. Yıllara göre: 2024 −%0,3, 2025 −%5,5, 2026 −%0,5.
Yön ABD literatürüyle aynı, büyüklük ekonomik olarak anlamlı (yaklaşık −%2), ama tek yönlü t ≈ 1,0; %95 aralık kabaca −%6 ile +%2.
GPT'nin üç durumlu sınıflamasıyla: ne avantaj kanıtı ne de avantajı dışlayan kanıt. Ek veri değeri yüksek ve ucuz: her yeni bitiş
halka arz gölge defterinden otomatik izlenebilir.

## Altyapı (2 Aralık 2026)
- **Stopaj kararı dedektörü:** Resmî Gazete günlük taramasına tevkifat/stopaj/GVK geçici 67/2006/10731 başlıkları eklendi;
  yakalanan karar Telegram'a bildirilir (aynı başlık bir kez). Nakit kaması yeniden açılırsa sistem haber verir.
- **F14 ileriye dönük:** halka arz gölge işine satmama taahhüdü defteri eklendi (data/halkarz_golge/kilit.csv). Tohum: bitişi
  2026-12-02 sonrasında olan 37 arz; yeni arzlar sayfadan otomatik eklenir. Bitişten 5 gün önce bilgi, 35 gün sonra CAR işlenir.

## F15 — Halka arzda talep yoğunluğu (Claude önerisi; özellik–getiri ilişkisine bakılmadan yazıldı; sicil F15-TALEP)
- Mekanizma: eşit dağıtımda talep/arz oranı yükseldikçe ilk günlerde karşılanmamış talep büyür → tavan serisi uzar.
- Ölçü (işlem öncesi bilinir): talep yoğunluğu = bireysel katılımcı sayısı / halka arz büyüklüğü (TL). Katılımcı sayısı sonuç ilanında,
  ilk işlem gününden önce açıklanır.
- Doğrulayıcı H: 2023-01-01 – 2026-11-30 eşit dağıtımlı arzlarda log(talep yoğunluğu) ile R1 arasında Spearman korelasyonu > 0;
  permütasyon testi (5000), tek yönlü p, LORD++ (sıra 3). Rapor: yoğunluk üçte birliklerine göre R1 ortalaması/medyanı ve zarar oranı;
  karar değeri = en düşük üçte biri atlamanın ortalama getiriye etkisi.

## F15 sonucu — **sicilde ikinci LORD++ keşfi** (doğrulayıcı test 3: p 0,0002 ≤ α 0,0005)
2023–2026, 126 eşit dağıtımlı arz: talep yoğunluğu ile R1 arasında Spearman 0,455.
| Talep yoğunluğu (katılımcı / milyon TL arz) | n | R1 ortalama | medyan | zararlı |
|---|---|---|---|---|
| Düşük (< 403) | 42 | %29 | %17 | %29 |
| Orta (403–1.194) | 42 | %52 | %42 | %12 |
| Yüksek (> 1.194) | 42 | %104 | %81 | %10 |
**Karar değeri:** düşük üçte biri atlamak arz başına ortalamayı %62 → %78'e çıkarır ama düşük grubun ortalaması da pozitif olduğu için
toplam TL kazancı azalır → kural "hepsine katıl" kalır. Yoğunluk, beklenen getirinin büyüklüğünü işlem başlamadan söyler; canlı bildirime
eklendi (katılım sonucu ilan edilince sınıf ve tarihsel beklenti gönderilir). Eşikler sabittir (2023–2026 üçte birlikleri), sonradan değiştirilmez.

## F16 — Gelişen piyasa faktörleri, erişilebilir araçla (fiyatlar görülmeden yazıldı; sicil F16-ETF)
- Soru: F11'de geçen gelişen piyasa temaları (momentum, kalite, değer, kârlılık) Türkiye'den alınabilen, yalnız alım yapan ETF'lerle
  pazara göre fazla getiri veriyor mu?
- Araçlar (Nasdaq herkese açık geçmiş veri, son ~10 yıl, fiyat + temettü): birincil portföy = EEMO (S&P EM momentum) ve EMGF (iShares EM
  çok faktörlü) eşit ağırlık, aylık; kıyas = EEM (MSCI EM). Rapor: EEMV (düşük oynaklık; F11'de geçmemişti).
- Ölçüt: aylık toplam getiri farkı (portföy − EEM), USD; tek yönlü NW t (6 gecikme); LORD++ sıra 4. Masraf oranları fiyata gömülü;
  al-tut stratejisi olduğu için işlem maliyeti bir kez (giriş/çıkış) ve ihmal edilebilir. Türk yatırımcı için kur çevrimi ve vergi ayrıca not edilir.
- Sınır: ~10 yıl → güç düşük; tek yönlü t ≈ 2,8 gerekir.

## F17 — Türkiye'de kâr sürprizi (literatür önceliği; 2010+ değerleri görülmeden yazıldı; sicil F17-SUE)
- Gerekçe: Sabancı CEF (Atılgan) raporunda Borsa İstanbul'da çoklu test sonrası en sağlam değişken standartlaştırılmış kâr sürprizi.
  F10 taramasında (keşif 1990–2009, FDR) seçilmedi; 2010 sonrası değerine bakılmadı.
- Veri: JKP Türkiye, niq_su (çeyreklik net kâr sürprizi), aylık, sınırlı değer ağırlıklı, USD, maliyetsiz uzun-kısa.
- Doğrulayıcı H: 2010-01 – 2025-12 ortalama > 0, NW t (6), tek yönlü, LORD++ sıra 5. Rapor: uzun bacak (üst tercil − tercil ortalaması), eşit ağırlıklı sürüm, saleq_su.
- Not: açığa satış gerektirir (sermaye kısıtı kaldırıldı); maliyetsiz olduğu için başa baş maliyet raporlanır.
- **F17 sonucu (doğrulayıcı test 4: p 0,0073 > α 0,0029) — geçmedi, kanıt eşik altında güçlü:** 2010–2025 aylık %0,84 (t 2,44);
  eşit ağırlıklı %0,66 (t 3,85); satış sürprizi %1,19 (t 3,6); uzun bacak %0,57 (t 2,83); 2010–17 %0,56 (t 2,7), 2018–25 %1,12 (t 1,7).

## F17b — Kâr sürprizi gelişen piyasalarda (bağımsız örnek; değerlere bakılmadan yazıldı; sicil F17b-SUE-EM)
- JKP "emerging" niq_su, sınırlı değer ağırlıklı, 2010–2025, ortalama > 0, NW t, LORD++ sıra 5. Not: gelişen grup Türkiye'yi küçük
  ağırlıkla içerir (tam bağımsız değil). F11'de "kâr büyümesi" teması (niq_su içerir) zaten geçmişti; bu test tek faktörü sınar.

## F17b sonucu — **üçüncü LORD++ keşfi** (test 5: p ≈ 1e-9 ≤ α 0,0009)
Gelişen piyasalar kâr sürprizi (niq_su) 2010–2025: aylık %0,46, t 6,0. Mekanizma gelişen piyasalarda sağlam; Türkiye'deki eşik altı
sonuç (t 2,44) bununla tutarlı. Uygulama için hisse bazında KAP çeyreklik kâr verisi + fiyat gerekir (bir sonraki veri işi).

## F16 sonucu — geçmedi (test 6)
**Sapma:** Nasdaq kaynağı Nasdaq dışı ETF'lerin temettü geçmişini vermiyor; ön kayıttaki toplam getiri yerine fiyat getirisi kullanıldı,
temettü farkı için ±1,5 puan/yıl duyarlılık uygulandı. 2016-12 – 2026-11 (119 ay): (EEMO+EMGF)/2 − EEM aylık −%0,085, t −0,49
(duyarlılık bandında t −1,2 … +0,23); p 0,687. Tek tek: EEMO −%0,21/ay, EMGF +%0,04, EEMV −%0,20.
Yıllık fiyat getirisi: EEM %5,5, EEMO %2,0, EMGF %6,1, EEMV %3,8. En büyük düşüş: EEM −%38, EEMO −%49, EMGF −%35, EEMV −%27.
**Hüküm:** F11'deki uzun-kısa faktör primi, yalnız alım yapan ETF'lerle yatırımcıya ulaşmamış. EEMV risk azaltımı sağlıyor (oynaklık
%12 vs %17, düşüş −%27 vs −%38) ama getiriden fedakârlıkla.

## Nakit — gerçek para piyasası fonu getirileri (TEFAS, 2 Aralık 2026; scripts/kazanc/nakit_brut.py)
TEFAS'ın eski API'si kapalı ve otomatik erişim bot korumalı (aşılmadı). Veri, TEFAS'ın herkese açık "Fon Getirileri" sayfasından tarayıcıda
normal görüntülemeyle alındı (Para Piyasası Şemsiye Fonu, 52 fon; bölünme/birim değişikliği nedeniyle −%99 görünen ve %0 sabit fonlar dışarıda).
| Dönem (bitiş 30.11.2026) | Fon medyanı brüt | Fon net (alış tarihindeki stopaj) | 1 aylık mevduat, her ay yenilenen (EVDS TP.TRY.MT01), net |
|---|---|---|---|
| 1 yıl (alış Aralık 2025) | %44,9 (aralık %38,3–50,3; n=22) | %37,0 (stopaj %17,5) | **%44,1** |
| 3 yıl (alış Aralık 2023) | %258,5 (aralık %241,8–274,0; n=13) | **%258,5** (stopaj %0: 23.12.2020–30.04.2024 alımı) | %254,3 |
TLREF vekili de aynı yönü gösteriyor: 2022'den beri mevduat, TLREF − %1 ücretli fonun yılda 3–9 puan önünde.
**Hüküm:** bugün (Mayıs 2024 sonrası eşit stopaj) TL nakitte her ay yenilenen 1 aylık mevduat, medyan para piyasası fonundan yılda ~7 puan
fazla net getirdi; 1 milyon TL için ≈70.000 TL/yıl. Fonun üstünlüğü yalnız likiditede (günlük çıkış) ve vergi kaması açıkken.
Sınır: EVDS oranı yeni açılan mevduatların ağırlıklı ortalamasıdır; küçük tutarlarda banka teklif ettiği oran daha düşük olabilir →
karar için bankanın güncel 32 günlük oranı medyan fon getirisiyle (TEFAS 1 ay) karşılaştırılmalı. Bu karşılaştırma aylık otomatikleştirilebilir.

## Nakit — aylık otomatik karşılaştırma (canlı)
.github/workflows/nakit.yml, her ayın 2'si: EVDS 1 aylık mevduat vs TLREF tabanlı para piyasası fonu vekili (TEFAS medyanına göre −2,0 puan kalibre);
güncel stopajla net getiri farkı ve 1 milyon TL karşılığı Telegram'a. İlk çalışma (2.12.2026): mevduat net %41,5, fon vekili %37,7, fark 3,8 puan (~38 bin TL/yıl/1M).
TEFAS yeni API'sine otomatik istek, otomatik güvenlik denetiminden izin almadı; kalibrasyon tarayıcıyla elle yenilenir.

## F18 — Borsa İstanbul'da hisse bazında kâr sürprizi, uygulanabilir sürüm (veri görülmeden yazıldı; sicil F18-SUE-BIST)
- Gerekçe: F17b (gelişen piyasalar, t 6,0) ve F17 (Türkiye JKP, t 2,44). Amaç uygulanabilir bir aylık sinyal.
- Veri: İş Yatırım herkese açık mali tablolar (XI_29, sanayi şirketleri; bankalar/finansallar hariç), "Ana Ortaklık Payları" (3Z),
  yıl başından birikimli → çeyreklik net kâr; 2014–2026. Fiyat: İş Yatırım HisseTekil düzeltilmiş kapanış, aylık.
  Evren: bugün listelenen 629 kod (hayatta kalma yanlılığı: borsadan çıkanlar yok — sınırlılık).
- Sinyal: SUE_q = (K_q − K_{q−4}) / std(son 8 mevsimsel farkın; en az 4). Erişim tarihi (ihtiyatlı, yasal süre + pay):
  Ç1 → 20 Mayıs, Ç2 → 20 Ağustos, Ç3 → 20 Kasım, Ç4 → 15 Nisan (enflasyon muhasebesi uzatmaları dahil). Her ay sonu en son erişilebilir SUE kullanılır.
- Portföy: her ay sonu SUE'ye göre üçte birlik; birincil = üst üçte bir (eşit ağırlık) − evrenin eşit ağırlıklı ortalaması, sonraki ay
  getirisi; devir × %0,3 maliyet düşülür. Dönem 2016-01 – 2026-10. Doğrulayıcı: ortalama > 0, NW t (6), tek yönlü, LORD++.
  Rapor: uzun-kısa (üst − alt), yıllara göre, aylık işlem sayısı.
- Sınırlar: hayatta kalma yanlılığı, TMS 29 (2023 sonrası enflasyon düzeltmesi) mevsimsel farkları bozabilir; erişim tarihi KAP zaman damgası yerine yasal süreye göre.

### F18 sonucu (2 Aralık 2026) — GEÇTİ (LORD++ sırası 7, α 0,00315; dördüncü keşif)
Veri: 587 şirket, 2014–2026 çeyreklik kâr; 126 ay (2016-01 – 2026-10), ayda ortalama 382 hisse.
| Ölçü | Aylık | NW t |
|---|---|---|
| Üst üçte bir − evren (birincil, maliyet sonrası) | **%0,644** | **4,8** (p≈0) |
| Uzun-kısa (üst − alt) | %1,147 | 4,47 |
| Aylık maliyet (devir × %0,3) | %0,116 | — |
Yıllara göre (üst − evren, yıllık toplam %): 2016 5,4 · 2017 9,8 · 2018 1,0 · 2019 12,4 · 2020 5,4 · 2021 15,7 · 2022 8,2 · 2023 5,4 · 2024 13,2 · 2025 5,3 · 2026 1,5 — **11 yılın hepsi pozitif.**
Tanı testleri (sonuç sonrası, kayıt dışı; karar değiştirmez):
- Plasebo (SUE aynı erişim tarihindeki hisseler arasında karıştırıldı): −%0,29 (t −2,0) → yapının kendi yanlılığı negatif; gerçek sinyal plaseboya göre ~%0,94/ay.
- Gecikme: erişim +45 gün → %0,23 (t 2,2); +90 gün → %0,13 (t 1,1). Etki zamanla sönüyor = kazanç sonrası sürüklenme (PEAD) imzası; geç veri sinyali öldürüyor.
Sınırlar: hayatta kalma yanlılığı (bugün listelenenler), TMS 29 dönemi, erişim tarihi yasal süreden. Gerçek KAP zaman damgası sinyali hem keskinleştirir hem öne çeker.
**Hüküm:** BIST'te uygulanabilir ilk hisse seçimi sinyali. Aylık canlı liste + ileri defter (scripts/sue_canli.py, .github/workflows/sue.yml) ile gerçek-zamanlı doğrulanacak; geçmiş sonucu ileri defterde tekrar etmeden "kanıtlanmış kazanç" sayılmaz.

## F19 — Kâr sürprizi × fiyat momentumu birleşimi (veri görülmeden yazıldı; sicil F19-SUE-MOM)
- Gerekçe: Chan–Jegadeesh–Lakonishok (1996): kâr sürprizi ve fiyat momentumu ayrı bilgi taşır; ikisi birlikte daha güçlü. GPT III (zayıf sinyal birleşimi).
  F11'de gelişen piyasa momentumu güçlü (t 7,1), F10'da Türkiye JKP momentumu zayıftı → katkı belirsiz, test edilmeli.
- Kural: her ay sonu F18'in üst SUE üçte biri içinde, 12-1 ay momentumu (t−12 → t−1 kapanış getirisi; en az 12 ay fiyat) o ayın
  geçerli evren medyanının üstünde olanlar, eşit ağırlık. Maliyet devir × %0,3.
- Birincil ölçü: D19 = birleşik portföy − F18 üst üçte bir portföyü (ikisi de maliyet sonrası), aynı aylar. Doğrulayıcı: ort > 0, NW t (6), tek yönlü, LORD++.
- Rapor: birleşik − evren, yıllar, ortalama hisse sayısı. Dönem 2016-01 – 2026-10 (momentum için en az 12 ay fiyatı olmayanlar o ay dışarıda;
  F18 portföyü de aynı hisse kümesinde yeniden hesaplanır ki fark yalnız momentum filtresinden gelsin).

### F19 sonucu (2 Aralık 2026) — GEÇMEDİ (LORD++ sıra 8, α 0,0036; p 0,089)
Birleşik (SUE üst üçte bir ∩ momentum > medyan, ort. 76 hisse) − F18 portföyü: +%0,21/ay, t 1,35. Birleşik − evren %0,85/ay (t 3,75), F18 − evren aynı kümede %0,64.
Yıllık fark işareti 6/11 pozitif. **Hüküm:** momentum filtresi ortalamada biraz ekliyor ama kanıt yetersiz; canlı liste F18 kuralında kalır.
Momentum, canlı mesajda yalnız bilgi sütunu olarak gösterilmez (kanıtsız katman eklenmez).

## Kâr sürprizi — canlı aylık liste (2 Aralık 2026'dan beri)
.github/workflows/sue.yml, her ayın 1'i: İş Yatırım'dan son 2 yılın kârları güncellenir (tarihsel tohum data/kazanc/sue_kar_tohum.csv), F18 kuralıyla
üst üçte bir listesi sue-veri dalına (data/sue/listeler.csv) yazılır, önceki listenin bir aylık getirisi evrene karşı defter.csv'ye işlenir, Telegram'a gider.
İlk çalışma (2.12.2026): 541 geçerli hisse, üst üçte bir 181 hisse. bekçi izliyor (33 gün).
KAP açıklama zaman damgası için otomatik erişim yoklaması otomatik güvenlik denetiminden izin almadı; aşılmadı. Erişim tarihleri yasal süreye göre kalır.

### KAP erişimi (kullanıcı izniyle yeniden denendi, 2 Aralık 2026)
GitHub Actions'tan: robots.txt bile KAP güvenlik duvarı hata sayfası döndürdü (durum 666, "erişim problemi"), eski sorgu API'si zaman aşımı,
yeni liste uç noktası 405. Otomatik istemciye kapalı → aşılmadı.
Yerine: canlı iş haftada iki kez (pazartesi/perşembe) yalnız cari yılı tarar ve her çeyreğin İş Yatırım'da **ilk göründüğü günü** data/sue/ilk_gorulme.csv'ye yazar.
Bu ileriye dönük gerçek erişim tarihi; 2–3 raporlama dönemi birikince "yasal süre yerine ilk görülmede gir" kuralı ayrı ön kayıtla test edilecek
(gecikme tanısı erken girişin değerli olduğunu gösteriyor).

## GPT bağımsız kod denetimi (2 Aralık 2026) — düzeltmeler ve etkileri
Orijinal F18 sicil kaydı değiştirilmedi; düzeltilmiş sürümler ayrı hesaplandı (scripts/kazanc/f18_duzeltme.py → data/kazanc/f18_denetim.json).
| Sürüm | Üst − evren (aylık) | t | Uzun-kısa | Aylık maliyet | Pozitif yıl |
|---|---|---|---|---|---|
| 0 Orijinal | %0,644 | 4,80 | %1,147 | %0,116 | 11/11 |
| 1 Gelecek getiri koşulu kaldırıldı (evren yalnız t fiyatıyla) | %0,644 | 4,80 | %1,147 | %0,116 | 11/11 |
| 2 + çeyrek ardışıklığı denetimi (eksik ara çeyrekte SUE yok; 70 gözlem düştü) | %0,648 | 4,77 | %1,184 | %0,116 | 11/11 |
| 3 + sürüklenen ağırlıkla gerçek devir, kısa bacak ayrı | **%0,624** | **4,59** | %1,132 | %0,140 | 11/11 |
| 3 + aylık getiriler ±%50 kırpıldı | %0,541 | 4,44 | %1,026 | %0,138 | 11/11 |
| 3 + −%80 altı aylar eksik sayıldı | %0,614 | 4,47 | %1,109 | %0,140 | 10/11 |
- Sızıntı (I): kod hatası gerçekti ama bu örneklemde etkisi sıfır: veri yalnız bugün listelenen hisseleri içerdiği için gelecek ayı eksik hiçbir hisse yok
  (eksik getiri sayısı 0; −%30 ve −%100 senaryoları aynı sonucu verdi). Asıl risk sızıntı değil **hayatta kalma yanlılığı**: borsadan çıkanlar veride hiç yok.
  Başabaş hesabı: üst üçte bir ~127 hisse; yılda tam kayıpla çıkan her hisse farkı ~%0,066/ay düşürür → avantajı silmek için üst üçte birde yılda ~9 hissenin
  %100 kaybetmesi gerekir. BIST'te borsadan çıkışlar çoğunlukla birleşme/pay alımı (prim) ile olduğundan bu olası görünmüyor; yine de borsadan çıkanların
  listesiyle doğrudan ölçülmeli (açık iş).
- Eksik çeyrek (II): düzeltildi; etkisi önemsiz (+0,004 puan).
- Devir maliyeti (III): gerçek devir maliyeti %0,116'dan %0,140'a çıktı; fark %0,62'ye indi, t 4,6.
- Bağımlılığa dayanıklı denetim (IX): online Bonferroni (α·γ_j; her bağımlılık yapısında aile bazlı hata ≤ %5) eşikleriyle F13 (2,5e-3), F15 (4,6e-4),
  F17b (2,8e-4), F18 (2,5e-4) dört keşfin dördü de geçer. Daha sert sınama: o güne kadar taranan 16.185 hipotezin tamamına klasik Bonferroni uygulansa
  F18 (düzeltilmiş p 2,2e-6 × 16.185 = 0,036) ve F17b yine geçer; F13 ve F15 geçmez (onlar tarama ailesinden değil, ayrı ön kayıtlı tek testler).
- Mutlak kıyas (XII.9; scripts/kazanc/f18_kiyas.py): 126 ayda yıllık üst üçte bir %62,2, eşit ağırlık evren %51,0, XU100 (fiyat endeksi, temettüsüz) %28,7,
  mevduat (brüt) %27,6. Mevduata göre Sharpe: üst 0,86, evren 0,65, XU100 0,16. Beta 0,99; XU100'e göre alfa %2,1/ay (t 4,2). Mevduatı 7/11 yıl, XU100'ü 9/11 yıl geçti.
  En büyük düşüş (aylık) üst −%41, XU100 −%26. **Uyarı:** evren−XU100 farkının (yılda ~22 puan) büyük kısmı hayatta kalma yanlılığı ve küçük şirket
  etkisidir; anlamlı ölçü üst − evren (%0,62/ay ≈ yılda ~7,7 puan), mutlak rakamlar değil.
- TRHOL (V): SUE 122. Tera Finansal Yatırımlar Holding 2026 Ç2'de 4,53 milyar TL çeyreklik net kâr açıkladı (Ç1: 31 milyon; geçen yıl Ç2 zarar),
  esas faaliyet kârı ise −36,5 milyon TL; özkaynak çeyrekte ~%2.061 arttı. Yani faaliyet dışı, tek seferlik bir kalem (büyük olasılıkla grup içi
  pay/değerleme işlemi). Ayrıca geçmiş çeyrek farklarının oynaklığı çok küçük (on milyonlar) → payda küçük. Sinyal burada ekonomik iyileşmeyi değil
  muhasebe olayını ölçüyor. Hisse çıkarılmadı; bu bulgu VI'daki "faaliyet kârı sürprizi" hipotezinin gerekçesi. KAP açıklaması 7 Ağustos'tu;
  F18'in varsaydığı erişim 20 Ağustos → varsayım ihtiyatlı.
- F13 satış kuralı (VIII; scripts/kazanc/f13_cikis.py, sicil değişmez): n 135 (2023–2026), maliyet sonrası.
  | Kural | Ort. | Medyan | Zararlı |
  |---|---|---|---|
  | R0 ilk gün kapanışı | %8,0 | %9,6 | %11 |
  | R1 tavan olmayan ilk günün kapanışı (orijinal; aynı kapanışta satış varsayımı) | %65,5 | %44,3 | %16 |
  | R1b ertesi gün kapanışı, taban kilidinde bekle | **%58,2** | %31,3 | %22 |
  | R5 sabit 5. gün | %35,2 | %52,5 | %19 |
  | R10 sabit 10. gün | %54,4 | %37,5 | %25 |
  Düzeltme: F13'teki %65 **ilk gün getirisi değil**, tavan serisi bitene kadar tutmanın getirisidir; ilk gün getirisi ortalama %8. Gerçekleştirilebilir
  R1b, R1'den ortalama 7,3 puan düşük; 42 arzda ertesi gün taban kilidine takılındı. Kişi başı yıllık kazanç tahminleri R1b ile ~%11 aşağı çekilmeli.
  Gün içi veriyle "tavan bozulduğu an sat" kuralı veri olmadığından test edilemedi.
- F15 (VIII): talep yoğunluğu tahsisten sonra öğrenilir → katılım kararında kullanılamaz. Ekonomik kullanımı: tahsis sonrası tutma süresi/risk değerlendirmesi.
  "Yüksek talepte daha uzun tut" ayrı bir hipotezdir, henüz test edilmedi.
- Canlı defter (IV): scripts/sue_canli.py sürüm 2. Ay sonu karar, sabitlenmiş evren (evren_v2.csv), ay sonu → ay sonu getiri (tarihsel ile aynı) ve ayrıca
  liste günü kapanışından gerçekleştirilebilir getiri, sürüklenen ağırlıkla maliyet, eksik fiyat sayımı + −%100 duyarlılığı, tarih sıralı fiyat,
  aynı ay için tekrar yazmama, kâr sürümleri (kar_surum.csv). 2 Aralık listesi (listeler.csv, sürüm 1) değiştirilmeden korunuyor.
  Telegram ifadesi: "doğrulamak amacıyla izliyor; henüz doğrulama sonucu yok". Sahte ağ verisiyle uçtan uca test edildi (tekrar çalıştırma korundu).

## Dış kaynak taraması (2 Aralık 2026; GPT'nin listesi) — katalog karşılaştırması
Kaynaklar: Quantpedia tarayıcısı (kategori/strateji listesi), QuantConnect strateji kütüphanesi, AQR Insights ve Cohen–Frazzini "Economic Links",
WorldQuant BRAIN ve Man Insights ana sayfaları, finance-paper-tracker (JF/JFE/RFS 2000–2025, OpenAlex tabanlı, replikasyon paketi bayrağı),
awesome-alternative-data, OECD ICIO 2025, NEP (RePEc), OpenAlex API (pilot). interactinganomalies.com erişilemedi (robots okunamadı).
Bulgular:
- **Katalogda olmayan, gerçekten farklı mekanizmalar** (X1–X8 olarak eklendi): açıklama dönemi primi, sektör düzeyinde müşteri momentumu (girdi-çıktı
  tablolarıyla), petrol → hisse gecikmesi (ithalatçı ülke), Ramazan etkisi, faaliyet kârı/satış sürprizi ile net kâr sürprizinin ayrımı,
  kâr ile nakit akışının birlikte iyileşmesi, sürprizin önceden tahmini (dış ticaret/ürün fiyatı → sektör kârı), anomali etkileşimleri (SUE × küçük/likit olmayan).
- Quantpedia/QuantConnect listelerinin büyük bölümü (momentum, dönüş, değer, düşük beta, carry, takvim, çift işlem) katalogda var ya da F9/F10/F11'de
  test edildi; teknik varyasyonlar tekrar edilmeyecek.
- Erişim: ICIO 2025 Türkiye dahil 81 ülke × 50 sektör, 1995–2022, ücretsiz → X2 için kullanılabilir. Alternatif veri listesindeki Türkiye kapsamı
  yalnız ücretli emlak verisi; ücretsiz ve Türkiye'ye uygun olanlar GDELT (haber), UN Comtrade (ticaret), Copernicus/NASA (uydu), OpenStreetMap.
  İş ilanı, uygulama indirme, web trafiği için ücretsiz kaynak yok.
- WorldQuant BRAIN ve Man sayfaları yöntem ayrıntısı vermiyor (platform içi); AQR'ın son çalışmaları vergi/ML/opsiyon yüzeyi ağırlıklı — opsiyon verisi
  Türkiye'de sığ, uygulanamaz.
- Bilimsel yayın takibi (OpenAlex/NEP/NBER): OpenAlex'te serbest metin araması çok gürültülü (25 sonucun 2'si ilgili); değer ancak dergi/konu filtresi +
  replikasyon paketi bayrağıyla (finance-paper-tracker bunu JF/JFE/RFS için hazır yapıyor) çıkıyor. Hüküm: ayrı modül kurulmayacak; ayda bir
  NEP-FMK + NBER asset pricing başlıkları elle/oturumda taranıp yalnız "Türkiye'den veriyle test edilebilir, kodu açık" olanlar kataloğa alınacak.

## F20 — Ramazan etkisi, BIST 100 (veri görülmeden yazıldı; sicil F20-RAMAZAN)
- Gerekçe: Białkowski, Etebari, Wisniewski (2012): Müslüman ülkelerde Ramazan ayında getiriler yüksek, oynaklık düşük (örneklem 1989–2007, Türkiye dahil).
  Örneklem dışı dönem: 2008-01-01 – 2026-11-27.
- Veri: XU100 günlük kapanış (eko.db a_xu100), mevduat (v245, günlük = yıllık/365). Ramazan günleri Diyanet başlangıç tarihleri, 30 gün (bayram arifesi dahil).
- Ölçü: Ramazan günleri ortalama günlük log getiri − diğer günler (mevduat üstü), NW t (lag 10), tek yönlü (>0), LORD++.
- Rapor: yıllara göre Ramazan dönemi getirisi vs aynı uzunlukta diğer dönemler; strateji: yalnız Ramazan'da BIST 100, kalan zamanda mevduat; yılda 2 işlem × %0,2.

## F21 — Petrol fiyatı → BIST gecikmesi (veri görülmeden yazıldı; sicil F21-PETROL)
- Gerekçe: Driesprong, Jacobsen, Maat (2008): petrol fiyatı değişimi sonraki ay hisse getirilerini negatif öngörür (gecikmeli yayılım); Türkiye net enerji ithalatçısı.
- Veri: Brent aylık (FRED DCOILBRENTEU, ay sonu), XU100 USD bazında (a_xu100 / a_usdtry), dönem 2008-01 – 2026-10 (makalenin örneklemi dışında).
- Ölçü: r_XU100USD(t+1) = a + b · Δlog Brent(t) regresyonunda b < 0, NW t (lag 6), tek yönlü, LORD++.
- Rapor: işaret stratejisi (petrol önceki ay yükseldiyse mevduat, düştüyse BIST) maliyetli getirisi.

### F20 sonucu — GEÇMEDİ (LORD++ sıra 9, α 0,0015; p 0,73)
Ramazan günleri − diğer günler: −5,8 bp/gün (t −0,61); Ramazan'da oynaklık daha düşük değil (%1,79 vs %1,65). 19 Ramazan'ın 10'unda mevduat üstü.
Örneklem dışında (2008–2026) etki yok; strateji mevduatın gerisinde.

### F21 sonucu — GEÇMEDİ (LORD++ sıra 10, α 0,0013; p 0,91)
Brent Δ(t) → XU100 USD (t+1) eğimi +0,053 (t 1,32): beklenen negatif yönün tersi. Petrol düşünce BIST, yükselince mevduat stratejisi log toplam 2,06
(XU100 3,25, mevduat 3,34). Gecikmeli petrol bilgisi bu dönemde BIST'e yayılmıyor.

## F22 — Net kâr sürprizinin faaliyet kârıyla teyidi (veri görülmeden yazıldı; sicil F22-FAALIYET; GPT VI)
- Soru: piyasa sürdürülebilir faaliyet kârındaki sürprize mi, nominal net kâr rakamına mı gecikmeli tepki veriyor?
- Veri: İş Yatırım XI_29 gelir tablosu kalemleri; "Esas Faaliyet Karı (Zararı)" kalemi (itemDescTr ile eşleştirilir), birikimli → çeyreklik
  (ardışıklık denetimli), SUE_faal F18 ile aynı formül ve aynı erişim tarihleri. Fiyat ve evren F18 düzeltilmiş sürümü (sürüklenen devir, %0,3).
- Birincil ölçü: her ay, net kâr SUE'si üst üçte birdeki hisseler içinde SUE_faal'ı o kümenin medyanının üstünde olanlar (teyitli) − altında olanlar
  (teyitsiz), eşit ağırlık, sonraki ay getirisi farkı, maliyetli. Doğrulayıcı: ort > 0, NW t (6), tek yönlü, LORD++. Dönem 2016-01 – 2026-10.
- Rapor (keşif, karar değiştirmez): SUE_faal tek başına üst üçte bir − evren; satış ve brüt kâr sürprizleri tek başına; faaliyet nakit akışı ile teyit (X6).
- Açık beklenti yok: "teyitsiz" grubun daha çok kazandırması (piyasanın tek seferlik kârı geç fiyatlaması) da mümkün; test tek yönlü olduğu için o durumda geçmez.
Canlı defter sürüm 2 ilk çalışma (2.12.2026, karar 30.11.2026): 541 hisse, üst üçte bir 181; sürüm 1 listesiyle aynı 181 hisse. listeler.csv (sürüm 1) korunuyor.

## GPT üçüncü değerlendirme (2 Aralık 2026 öğleden sonra) — kararlar
- **Kapsam düzeltmesi:** dış kaynak bölümündeki "yalnız Türkiye'den veriyle test edilebilen, kodu açık olanlar" süzgeci kaldırıldı. Kapsam küresel;
  bir mekanizmanın araştırılabilirliği (herhangi bir ülkede, herhangi bir açık veriyle) ile Türkiye'de uygulanabilirliği ayrı sütunlarda değerlendirilir.
  Kodu olmayan ama yöntemi yeterince tarif edilen çalışmalar bağımsız olarak yeniden üretilebilir; yayımlanmış başarısız/tekrar edilemeyen sonuçlar da kataloğa girer.
- **Canlı doğrulama tanımı:** canlı kazanç yalnız liste üretildikten sonra gerçekleştirilebilir fiyatlardan ölçülür. sue_canli.py birincil ölçüsü artık
  liste günü kapanışı → bir sonraki çalışmadan önceki son kapanış (üst üçte bir ve sabit evren aynı biçimde). Ay sonu → ay sonu getirisi yalnız
  tarihsel testle kıyas sütunudur (aysonu_fazla_kiyas). 2 Aralık listesinin 30 Kasım kapanışından itibaren getirisi canlı sonuç sayılmaz;
  o liste için ilk geçerli fiyat 2 Aralık kapanışıdır.
- **Hayatta kalma yanlılığı, doğrudan ölçüm (veri işi: scripts/tarihsel/hayatta_veri.py):** İş Yatırım "Temel Değerler" sayfasının Wayback Machine
  arşiv kopyalarından (aylık, 2014–2026) geçmiş hisse evreni çıkarılır; bugün listede olmayanların fiyat ve kâr geçmişi alınır. Böylece çıkanlar
  F18 evrenine eklenip (çıkış öncesi performansları, SUE sıralamasındaki yerleri, çıkış biçimi) sonuç yeniden hesaplanacak. Aynı veriyle piyasa değeri
  ve işlem hacmi aylık → büyüklük × likidite (ve sektör, sayfadan çıkarılabilirse) eşleştirilmiş kıyas portföyleri ve piyasa değeri ağırlıklı
  toplam getiri evreni (düzeltilmiş kapanış temettüyü içerir) kurulacak. Bu, XU100 fiyat endeksi kıyasının yerini alır.
- **Öncelik:** ekonomik ağlar (X2 tedarik zinciri/girdi-çıktı yayılımı, X7 dış ticaret ve ürün fiyatlarından şirket performansı tahmini) bir sonraki
  ön kayıtlı araştırma hattı. F22 sürüyor; ölçüt "faaliyet kârı daha iyi gösterge mi" değil, "piyasa hangi bilgiyi ne kadar geç fiyatlıyor".
- Yeni altyapı yok: mevcut sicil, hakem, canlı gölge kayıt ve veri işleriyle ilerlenir. Başarı ölçütü değişmedi: gerçekleştirilebilir, maliyet ve risk sonrası kazanç.
Dış kaynak taraması, ikinci tur (küresel, başarısızlar dahil):
- **Open Source Asset Pricing (Chen–Zimmermann; Federal Reserve/Köln):** 319 karakteristik, 205 tahminci için ABD aylık uzun-kısa getirileri ve kod,
  ücretsiz; orijinal makalelerde anlamlı olan 180 tahmincinin %98'i yeniden üretilmiş. Bizde olmayan yetenek: yayın tarihi bilinen yüzlerce
  mekanizmanın yayın sonrası davranışı → hangi mekanizma ailelerinin yayından sonra yaşadığını ölçmek (F7'deki "yayın sonrası çöküş"ün sistematik
  sürümü) ve üretici arenası (F12) için hazır, belgeli bir "literatür kolu" kütüphanesi. Veri ABD; mekanizma araştırılabilirliği küresel kapsam ilkesine uygun.
- **Müşteri momentumu, bağımsız tekrarlar:** Cohen–Frazzini (2008) ABD 1981–2004; 2004 sonrası örneklem dışı tekrar etkinin küçüldüğünü ve
  anlamlılığını yitirdiğini buluyor (arXiv 2301.11394). Shahrur–Becker–Rosenfeld (2010) 22 gelişmiş ülkede ABD girdi-çıktı tablolarıyla
  sektör düzeyinde müşteri→tedarikçi öncülüğü buluyor; etki küçük tedarikçilerde güçlü, en büyüklerde anlamsız. Albuquerque–Ramadorai–Watugala
  43 ülkede ticari kredi bağlarıyla ülkeler arası tahmin edilebilirlik buluyor. **Çıkarım (X2 ön kaydı için):** ABD'de büyük şirketlerde yayın sonrası
  zayıflamış; beklenti sınırlı dikkat alan küçük piyasa/küçük tedarikçi tarafında (BIST bu tanıma uyuyor). Test bu yüzden sektör düzeyinde
  ve ülkeler arası kurulacak (ICIO 2025, Türkiye'nin yabancı müşteri sektörleri).

### F22 sonucu (2 Aralık 2026) — GEÇMEDİ (LORD++ sıra 11, α 0,0011; p 0,099)
Sapma notu: ön kayıttaki "Esas Faaliyet Karı (Zararı)" kalemi İş Yatırım XI_29'da "FAALİYET KARI (ZARARI)" (3DF) adıyla var; o kullanıldı.
Veri: 629 şirket, 2014–2026, gelir tablosu ve nakit akış kalemleri (scripts/tarihsel/mali_veri.py). 126 ay.
- Birincil: net kâr SUE üst üçte biri içinde faaliyet SUE'si medyan üstü (ort. 63 hisse) − medyan altı (64): +%0,39/ay, t 1,28; 11 yılın 6'sında pozitif.
  Faaliyet kârıyla teyit, net kâr sürprizine kanıtlanabilir bir katkı yapmıyor.
- Keşif (karar değiştirmez; aynı makine, sürüklenen devirli maliyet sonrası üst üçte bir − evren):
  | Sürpriz tanımı | Aylık | t |
  |---|---|---|
  | Net kâr (F18 düzeltilmiş) | %0,624 | 4,59 |
  | Brüt kâr | %0,474 | 3,42 |
  | Faaliyet kârı | %0,457 | 3,20 |
  | Satış geliri | %0,275 | 2,25 |
  | Faaliyet nakit akışı | **−%0,257** | **−2,04** |
  | Nakit akışıyla teyit (teyitli − teyitsiz) | %0,03 | 0,09 |
- **GPT'nin sorusuna cevap (keşif düzeyinde):** BIST'te gecikmeli fiyatlanan bilgi en çok açıklanan **net kâr** rakamı; faaliyet ve brüt kâr sürprizleri
  daha zayıf, satış en zayıf. Nakit akışı sürprizi ise ters işaretli: nakit akışı beklenmedik iyileşen şirketler sonraki ay evrenin gerisinde kalıyor.
  Bu, piyasanın "sürdürülebilir" ölçüye değil manşet rakama gecikmeli tepki verdiği görüşüyle tutarlı; ama bu sıralama aynı veride görüldü,
  yeni bir doğrulayıcı test olmadan kural değiştirmez. Nakit akışı işaretinin tersliği (tahakkuk etkisinin tersi gibi görünüyor) ayrı bir hipotez adayıdır.

## F23 — Mekanizma meta-analizi: hangi hipotezlerin yayından sonra kazanç üretme ihtimali yüksek? (getirilere bakılmadan yazıldı; sicil F23-META)
- Veri: Open Source Asset Pricing (Chen–Zimmermann, Ekim 2025 sürümü) orijinal makale yapısında aylık uzun-kısa getiriler (ABD, 1926–2024)
  + SignalDoc (yayın yılı, örneklem yılları, veri türü, ekonomik kategori, ağırlık, tutma süresi, orijinal t). Yalnız "Predictor" (212 sinyal).
- **Çift bölme (GPT uyarısı: aynı veride öğrenip aynı veride doğrulamamak):** öğrenme kümesi = 2004 ve öncesi yayımlanan sinyaller, sonuç = 2005–2012
  getirileri; test kümesi = 2005 ve sonrası yayımlanan sinyaller, sonuç = 2013–2024 getirileri (yalnız yayın yılından sonraki aylar). Sinyaller de
  sonuç dönemleri de ayrık.
- Özellikler (önceden sabit; atıf sayısı 2025 ölçümü olduğu için ileriye bakış sayılır ve dışarıda): veri türü (Muhasebe / Fiyat / Analist / diğer),
  değer ağırlıklı mı, tutma süresi ≥ 12 ay mı, log(orijinal t), "1_clear" mi, örneklem uzunluğu, ve **o güne kadarki örneklem dışı başarı**
  (örneklem bitişinden kesim yılına kadar ortalama uzun-kısa getiri; öğrenme için ≤2004, test için ≤2012).
- Model: öğrenme kümesinde OLS (sonuç: dönem ortalama aylık uzun-kısa getiri). Tahmin test kümesine uygulanır.
- Doğrulayıcı: test kümesinde Spearman(tahmin, gerçekleşen 2013–2024 ortalaması) > 0, permütasyon (10.000), tek yönlü, LORD++.
- Ekonomik rapor: tahmine göre en üst beşte bir sinyallerin eşit ağırlıklı portföyü − tüm test sinyallerinin ortalaması, 2013–2024 aylık, NW t.
- Betimleyici (karar değil): kategori bazında yayın sonrası koruma oranı (yayın sonrası / örneklem içi), McLean–Pontiff tipi düşüş.

### F23 sonucu (2 Aralık 2026) — GEÇMEDİ (LORD++ sıra 12, α 0,00097; p 0,031)
Öğrenme 65 sinyal (≤2004, sonuç 2005–12), test 118 sinyal (≥2005, sonuç 2013–24, yalnız yayın sonrası aylar).
- Tahmin ile gerçekleşen arasında Spearman 0,17 (permütasyon p 0,031): yön doğru, ama LORD++ eşiğinin (0,001) çok uzağında.
- Ekonomik: tahmine göre en üst beşte bir (24 sinyal) − tüm test sinyalleri: +%0,13/ay (t 2,3); test sinyallerinin yayın sonrası ortalaması %0,29/ay.
- Öğrenilen ağırlıklar (standart): orijinal t (+0,10), o güne kadarki örneklem dışı başarı (+0,09), örneklem uzunluğu (−0,09); veri türü etkileri küçük.
**Betimleyici (tüm 212 sinyal, karar değil):** yayın sonrası getiri, örneklem içinin ortalama **%47'si** (McLean–Pontiff'in ~%50–60 düşüşüyle uyumlu).
| Ekonomik kategori (≥5 sinyal) | Koruma oranı |
|---|---|
| Kârlılık | 0,92 |
| Dış finansman (ihraç/geri alım) | 0,91 |
| Açığa satış kısıtı | 0,70 |
| Değerleme | 0,67 |
| Uzun vadeli dönüş / risk | 0,56–0,66 |
| Momentum | 0,43 |
| Kâr tahmini/sürprizi (analist) | 0,31 |
| Oynaklık | 0,24 |
| **Öncü-gecikmeli (lead-lag, ekonomik bağlar dahil)** | **0,22** |
| Likidite | 0,16 |
| Alternatif yatırım ölçüleri, satış büyümesi, varlık bileşimi | −0,10 … 0,09 |
Veri türüne göre: 13F (kurumsal pozisyon) 1,21, olay 0,70, muhasebe 0,50, analist 0,40, fiyat 0,39, opsiyon 0,37, işlem 0,38.
**Çıkarımlar (mevcut bulgularla birlikte):**
1. ABD'de yayından sonra en iyi yaşayan mekanizmalar kârlılık, finansman davranışı ve değerleme — F11'de gelişen piyasalarda geçen temalarla (kârlılık,
   kalite, değer, kâr büyümesi, momentum) örtüşüyor. Bu aileler gelecekteki hipotezlerde öncelikli.
2. ABD'de çabuk kaybolan kâr sürprizi/analist ailesi Türkiye'de (F18, t 4,6) ve gelişen piyasalarda (F17b, t 6,0) güçlü → "az dikkat alan piyasada
   mekanizma yaşar" görüşüyle tutarlı. Bu, küresel ama Türkiye'de uygulanabilir araştırmanın gerekçesi.
3. Öncü-gecikmeli/ekonomik bağ ailesi ABD'de yayın sonrası %78 kayıp veriyor → X2 için beklenti düşük tutulmalı; ancak (2)'deki dikkat argümanı
   X2'yi Türkiye ve ülkeler arası bağlarda yine test edilebilir kılıyor.
4. Seçim modeli zayıf ama doğru yönde; LORD++ geçmediği için hipotez sıralamasında kullanılmaz, yalnız betimleyici öncelik bilgisi olarak tutulur.

### X2 verisi — erişim sorunu
OECD ICIO 2025 dosya sunucusu (webfs-sti.oecd.org) GitHub sunucusundan indirmeyi 403 ile reddetti (standart tarayıcı kimliğiyle de). Aşılmadı.
Alternatif: Eurostat FIGARO (ülkeler arası girdi-çıktı) ve OECD Data Explorer'daki TiVA göstergeleri denenecek. GPT'nin sürüm uyarısı kaydedildi:
girdi-çıktı tabloları sonradan revize edilir; test, her ay için yalnız o tarihte yayımlanmış olabilecek en eski yapı yılını (≥ 3 yıl gecikmeli)
kullanacak ve sektör düzeyindeki bağın şirkete aynen geçtiği varsayılmayacak (yalnız sektör portföyleri). Ortak piyasa, sektör momentumu,
emtia ve kur etkileri kontrol değişkeni olacak.

## F18 hayatta kalma ve eşleştirme tanısı (2 Aralık 2026 akşam; sicil değiştirilmedi; scripts/kazanc/f18_hayatta.py)
**Arşiv kapsamı (eksikler açıkça):** Wayback Machine'de İş Yatırım "Temel Değerler" sayfasının yalnız **19 kopyası** var ve hepsi **2018–2020** arasında
(2018: 4, 2019: 9, 2020: 6 kopya; 411–419 kod). 2014–2017 ve 2021–2026 dönemine ait arşiv kopyası yok → bu dönemlerde borsadan çıkan şirketler
**görülemedi** (yokluk "o tarihte borsada değildi" anlamına gelmez). Bugün listede olmayan 69 aday kodun yalnız **28'inin** fiyatı, **26'sının** kârı
İş Yatırım'dan alınabildi; 41 kod için kayıt bulunamadı (kod değişikliği, birleşme ya da veri kaynağında tutulmama — ayrıştırılamadı).
Bulunanların çoğu birleşme/devralma: OYAK çimento birleşmesi (ADANA, ADBGR, ADNAC, ASLAN, UNYEC, 2020), Şişecam birleşmesi (TRKCM, ANACM, SODA, DENCM, 2020),
KIPA (Migros), EGCEY/EGCYO/EGCYH; yani hisse değeri çoğunlukla başka paya dönüştü, sıfırlanmadı.
**Sonuç (düzeltilmiş F18 makinesi, maliyet sonrası üst üçte bir − evren):**
| Senaryo (çıkış ayı getirisi) | Aylık | t | Pozitif yıl |
|---|---|---|---|
| Çıkanlar eklenmeden (önceki düzeltilmiş) | %0,624 | 4,59 | 11/11 |
| Çıkanlar eklendi, çıkış ayı 0 | %0,628 | 4,67 | 11/11 |
| Çıkanlar eklendi, çıkış ayı −%100 | %0,647 | 4,77 | 11/11 |
Görülebilen çıkanlar sonucu değiştirmiyor; −%100 senaryosunun farkı büyütmesi, çıkanların üst SUE üçte birinde değil diğerlerinde yoğunlaştığını gösteriyor.
Ancak arşiv boşlukları nedeniyle hayatta kalma yanlılığı **tamamen ölçülmüş değil**, yalnız 2018–2020 penceresi için.
**Büyüklük × likidite eşleştirmesi** (her ay piyasa değeri ve aylık TL hacim üçte birlikleriyle 9 kova; her hisse kendi kovasının ortalamasına göre, maliyet öncesi):
%0,839/ay, t 6,57 (126 ay). Devir maliyeti (%0,14) düşülünce ~%0,70. → Fazla getiri küçük/az işlem gören hisselerde yoğunlaşmanın sonucu değil.
**Piyasa değeri ağırlıklı toplam getiri evreni** (düzeltilmiş kapanış, temettü dahil): yıllık %36,2; eşit ağırlık evren %54,4; üst üçte bir (brüt) %64,7.
Üst − piyasa değeri ağırlıklı: %1,79/ay brüt (t 3,0). XU100 fiyat endeksi kıyasının yerine bu kullanılmalı; ancak evren hâlâ büyük ölçüde hayatta kalanlardan oluşuyor.
Sektör eşleştirmesi: güncel sayfa HTML'inde sektör alanı ayrıştırılmadı (açık iş). X2 (ICIO) verisi alınamadı (OECD 403); FIGARO denemesi ayrı görevde.

### X2 verisi — Eurostat FIGARO alındı (2 Aralık 2026 akşam)
OECD ICIO yerine Eurostat FIGARO endüstri × endüstri tabloları (açık API, 2026 sürümü) Türkiye satıcılı dilimler: 2010, 2015, 2019 yapı yılları
(scripts/tarihsel/figaro_veri.py → scripts/kazanc/figaro_baglar.py → data/kazanc/figaro_tr_baglar.csv; 64 Türk sektörü, yabancı alıcı ülke-sektör/nihai talep payları ≥ %0,1).
Yabancıya giden çıktı payı (2019): deniz taşımacılığı %63, motorlu taşıt %55, diğer ulaşım aracı %49, elektrikli teçhizat %46, makine %44; sektör medyanı %5,8.
Sınırlılık (GPT sürüm uyarısı): tablolar 2026 sürümü, geçmiş yılların revize değerleri; test ayı için ≥3 yıl gecikmeli yapı yılı kullanılacak.
**Bilinçli karar:** X2 ön kaydı ve testi bu akşam yazılmadı. GPT ilk otonom araştırma oturumunun yönünün etkilenmemesini istedi; veri hazır,
X2'yi sürdürüp sürdürmemek otonom oturumun kendi kararı (diğer açık işlerle birlikte).

## F24 — İnşaat demiri/çelik: hurda$×kur maliyet sinyaliyle alım erteleme (veri görülmeden yazıldı, 3 Aralık 2026; sicil F24-INSAAT)
Otonom oturum 2026-12-03. Seri **değerleri** bu commit'te yok; yalnız 2 Aralık yoklamasının metaverisi (seri adı, kapsam, sıklık) görüldü.
Analiz kodu (`scripts/kazanc/f24_insaat.py`) ve veri çekim betiği (`scripts/tarihsel/insaat_veri.py`) bu ön kayıtla aynı commit'te.
- **Mekanizma:** Türkiye inşaat demirinin büyük kısmı elektrik ark ocağında ithal hurdadan üretilir; maliyet ≈ hurda $ fiyatı × USD/TRY (+ enerji).
  Üretici fiyatı bu maliyete gecikmeyle uyum sağlıyorsa, karar anında bilinen maliyet değişimi sonraki ayın fiyat değişimini öngörür.
  Avantaj: küçük/orta alıcı (müteahhit) ücretli hurda–demir marj servisini (Argus, Platts, SteelOrbis) izlemez; karşı taraf gecikmeden marj alan
  üretici/bayi. Kazanç işlem değil harcama zamanlaması (aylık ihtiyacı bir ay öne/sonraya kaydırma).
- **Seriler (tek tek; yedek yok):** bağımlı P = EVDS `TP.TUFE1YI.T74` (Yİ-ÜFE 3.15.1 Ana demir-çelik ve ferro alaşımlar, aylık; yoklamada adında
  demir-çelik geçen fiyat serileri arasında inşaat demirini kapsayan tek ana kalem). Maliyet H = FRED `WPU1012` (ABD ÜFE demir-çelik hurdası, NSA;
  Türkiye'nin ithal hurda fiyatı (HMS 1&2 CFR Türkiye) ücretli olduğu için vekil). Kur K = EVDS `TP.DK.USD.A.YTL` günlük → aylık ortalama.
  Faiz MT = EVDS `TP.TRY.MT01` (TL mevduat, yıllık %) → aylık ortalama. **Yedek seçim kuralı:** dördünden biri alınamaz ya da 2014 öncesini
  kapsamazsa test ertelenir; başka seri denenmez (çatallanan yol yok — eleştiri 2026-12-02 önemli 4). Yoklamadaki diğer adaylar (ör. T75 çelik boru,
  Sanayi Üretim Endeksi C241, inşaat maliyet endeksi malzeme alt kalemi) yalnız betimleyici olarak, test sonucundan sonra raporlanabilir.
- **Zamanlama (gerçek zamanlı bilgi):** karar ayı m'nin başında (Yİ-ÜFE m−1 ayın ~3'ünde yayımlanır) bilinen: P_{m−1}'e kadar, K_{m−1}'e kadar,
  H yalnız m−2'ye kadar (ABD ÜFE ~ayın ortasında). Sinyal S_m = log C_{m−2} − log C_{m−4}, C = H×K. z_m = (S_m − son 24 ay S ortalaması) /
  son 60 ay S std'si (≥36 gözlem); yalnız geçmiş kullanılır (TL değer kaybının rejim değişiminden kaynaklanan sürüklenmeyi ayıklamak için).
- **Sonuç:** y_m = log P_{m+1} − log P_m; r_m = log(1 + MT_m/100)/12. Ertelemenin şimdi almaya göre kazancı ≈ r_m − y_m.
- **Doğrulayıcı test (tek):** x_m = z_m·(y_m − r_m), karar ayları 2014-01 → son (hakem doğrulama penceresi); H: ort(x) > 0
  (maliyet yükseliyorsa öne al, düşüyorsa ertele işe yarar). `hakem.kesit` (Newey–West 6 gecikme), tek yönlü p ≤ LORD++ α_i (kayıt anında sıradaki α ≈ 0,00086).
- **Ekonomik ölçüt (gerçekleştirme, ayrı):** kural "z_m < 0 ise bu ayın alımını gelecek aya ertele, değilse şimdi al". Kazanç G_m = 1[z<0]·(r−y),
  aylık alım tutarının oranı. "Kazanç" denebilmesi için: doğrulayıcı test geçer **ve** ort(G) > max(0, ort(r−y)) (hiç ertelememe ve her ay erteleme
  kıyaslarının ikisini de yener). Brüt mevduat (stopaj düşülmedi; ertelemeyi hafif kayırır), stok/depolama ve bayi iskontosu yok sayıldı.
- **Tanılar (karar değil):** kendi gecikmesiyle (y_{m−1}) aynı yapı ve ikisi birlikte NW regresyon (maliyet sinyali fiyatın kendi momentumuna ek
  bilgi taşıyor mu); 2014–2019 / 2020–son alt dönemleri; %1 kırpılmış ortalama (2018 ve 2021 kur şoku ayları uç değer üretebilir).
- **Güç (sentetik simülasyon, veri yok; scripts/kazanc/f24_guc.py):** n ≈ 150 ay, α 0,00086, z AR(1) 0,5, normal ve t(4) hata:
  korelasyon ρ(z, y−r) = 0,1 → güç %4; 0,2 → %25–28; 0,3 → %66–69; 0,4 → %93–94.
- **Önsel:** ρ için dağılım 0,3 (<0,1), 0,25 (0,1–0,2), 0,25 (0,2–0,3), 0,15 (0,3–0,4), 0,05 (>0,4) → beklenen güç ≈ 0,32. Gecikmeler 2–4 ay
  (gerçek zamanlılık zorunlu) geçişin hızlı kısmını (Akman 2016: haftalık veride tepki 1. haftada başlıyor) kaçırabilir → **on_inanc 0,25**.
  **on_etki:** ρ ≈ 0,2; ort(x) ≈ +%0,8/ay (z'nin 1 std'si başına); kural kazancı ≈ ertelenen aylarda %0,5–1.
- **Literatür (3 Aralık; WebSearch 2 arama + OpenAlex veri betiğinde):** Akman (2016, EcoForum) "Impacts of EURO/USD Volatility on Steel Prices of
  Turkey" — ölçülen değişken **EUR/USD paritesi oynaklığı** (USD/TRY değil); haftalık demir/sıcak hadde fiyatı. Sektör yayınları (Argus "Turkish
  scrap-rebar margins", Platts günlük Türk inşaat demiri yorumu, SMM haftalık "cost-push materializes in long steel") hurda→demir geçişini günlük
  izliyor (ücretli). Küçük alıcı için açık resmi seriyle alım zamanlama kuralı test eden yayın bulunmadı. F23 koruma oranları bir fiyat tahmini
  olmayan fiziksel alım için doğrudan uygulanmaz.
- **Bilinen sınırlılıklar:** Yİ-ÜFE fabrika çıkış fiyatıdır, bayinin İbrahim'e verdiği fiyat değil; ABD hurda ÜFE Türkiye ithal hurdasının vekili;
  FRED güncel sürümü kullanılır (ABD ÜFE 4 ay revize edilir → küçük ileriye bakış; ALFRED sürümü kullanılmadı).

### F24 sapma notu (3 Aralık 2026, ikinci otonom oturum — eleştiri 2026-12-03 K1; F24 verisi hâlâ açılmadı)
Bu not yazılırken `tarihsel-sonuc-insaat` dalı bu oturumda **çekilmedi**; seri değerleri, `veri_ozet.json` dahil, görülmedi.
- **F24-INSAAT sonuçlandırılmayacak (iptal).** Gerekçe K1: `ort(z·(y−r))` + NW(6) normal yaklaşımı, aylık öngörü yokken de nominal α'nın üstünde
  geçebiliyor. Kendi sentetik ölçümüm (`scripts/kazanc/f24b_boyut.py`, R 20000, `data/kazanc/f24b_boyut.json`): α 0,000863'te yanlış geçme
  bağımsız seride 0,0015 (1,7×), kalıcı seride (φS 0,9, φu 0,7) 0,0043 (5×), ortak rejim yükü 0,45'te 0,0072 (8×). Sicil kodu kayıt iptali
  içermiyor ve `sonuclandir` ile sahte p yazmak LORD++ sırasını tüketip yanlış sonuç bırakır; bu yüzden kayıt `kayitli` durumda kalır ve
  **hiçbir zaman** `--dogrula` ile sonuçlandırılmaz. `scripts/kazanc/f24_insaat.py` değiştirilmedi.
- **"Vekil seri sahte geçiş üretmez" ifadesi düzeltildi** (eleştiri küçük 3): vekil seri tek başına gücü düşürür; ama testin kendisi (K1) sahte
  geçiş üretebiliyordu.
- **Aday düzeltilmiş tasarım (F24b, KAYDEDİLMEDİ):** `scripts/kazanc/f24b_insaat.py` — u = y − r; karar istatistiği u ~ 1 + z + u_{m−1} + z_{m−1}
  NW(6) regresyonunda z eğiminin t'si; p = önceden sabit 19 senaryoluk H0 ızgarasında (φS ∈ {0,5; 0,8; 0,9}, φu ∈ {0,3; 0,7}, rejim yükü
  λ ∈ {0; 0,3; 0,45}, normal hata + en elverişsiz köşe t(4) hata) R 50000 simülasyonla en büyük p (sup-p; `scripts/kazanc/f24b_kalibre.py`);
  kendi-momentum tanısı own = log P_{m−1} − log P_{m−2} (önemli 1); r_m = MT_{m−1}'den (küçük 4).
  Neden bu istatistik: sekiz aday aynı üretim süreçlerinde karşılaştırıldı (`f24b_boyut.json`); sabitli regresyon (B) ve yalnız-geçmişle
  merkezleme (C–F) boyutu **kötüleştirdi** (λ 0,45'te 0,026–0,048), gecikmeli kontroller (G) en iyi boyut/güç dengesini verdi (λ 0,45'te 0,009;
  β 0,3'te güç 0,54–0,68). Normal yaklaşım G'de de 3–10× fazla reddettiği için p simülasyondan alınır.
  Eleştirinin önerdiği "z'yi 12+ ay kaydırarak eşleştirme" boş dağılımı n ≈ 150'de en fazla ~126 farklı kaydırma verir → en küçük p ≈ 0,008 >
  α 0,00086; bu α'ya ulaşamadığı için alınmadı.
- **Düzeltilmiş tasarımın gücü (sentetik, `f24b_kalibre.json`):** sup kritik t = 4,78 (normal yaklaşımda 3,13). Güç: β(≈ρ) 0,1 → 0,001–0,002;
  0,2 → 0,013–0,032; 0,3 → 0,09–0,21; 0,4 → 0,33–0,62. F24'teki ρ önseliyle beklenen güç ≈ **0,10** (F24'ün 0,32'si boyutu bozuk testin
  gücüydü). D-guc-aylik kuralı (beklenen güç < 0,2 → önce daha güçlü tasarım aranır) nedeniyle F24b **bu oturumda sicile yazılmadı**.
- **Sonraki tasarım adayı:** aynı mekanizmanın (ithal girdi $ fiyatı × kur → Türk üretici fiyatı, gecikmeli geçiş) birden çok Yİ-ÜFE kaleminde
  **tek hipotez** olarak paneli (ör. demir-çelik, alüminyum, bakır, plastik ham madde, kağıt; kalem ve girdi serileri veri görülmeden tek tek
  yazılarak). F24 verisi açılmadığı için demir-çelik kalemi panelde yer alabilir. Panel kalemleri ortak kur şokunu paylaştığından güç kazancı
  √k'dan az olur; kalibrasyon aynı sup-p yaklaşımıyla, kalemler arası korelasyon ızgaraya eklenerek yapılmalı.

### F13/F15 boyut denetimi — plan (4 Aralık 2026, otonom oturum; eleştiri 2026-12-03-2 önemli 4; bu oturumda halka arz verisi henüz yüklenmeden yazıldı)
Sicil değişmez; bu yeni doğrulayıcı test değil, iki geçmiş "geçti"nin zaman kümelenmesine dayanıklılık denetimidir. Veri önceki oturumlarda
görüldü (F13/F15 sonuçları biliniyor); körlük iddiası yok, yalnız yöntem ve karar kuralı önceden sabitleniyor.
- **Ön not (kod okuması, veri değil):** eleştiri, D-uc-alfa'daki "NW normal yaklaşımı fazla reddediyor" bulgusunu bu iki teste bağladı; ama
  F13 normal yaklaşım değil arz düzeyinde **iid bootstrap** (2000, p tabanı 1/2000), F15 **iid permütasyon** (5000, p tabanı 1/5000) kullandı.
  Asıl risk aynı: iki yöntem de arzları bağımsız sayar; aynı dönemdeki arzlar ortak piyasa koşulunu paylaşır.
- **Veri:** `origin/tarihsel-sonuc` dalı `halkarz/tablo.csv`, `halkarz/fiyat.csv`, `halkarz/sayfalar.json`; R1 ve yoğunluk orijinal betiklerle
  (`f13_ipo.py`, `f15_talep.py`, değiştirilmeden) üretilir; önce orijinal n (135 / 126) ve istatistikler (ort %65,47; ρ 0,455) yeniden üretilmeli —
  üretilmezse denetim durur ve fark raporlanır.
- **F13 (H0: ort R1 ≤ 0), birincil:** ilk işlem **takvim ayı** kümeli bootstrap: aylar yerine koyarak örneklenir, R1 genel ortalamaya merkezlenir,
  B = 200000, p = P(boot ort ≥ gözlenen ort), taban 1/B. Duyarlılık: (i) çeyrek kümeleri; (ii) küme-sağlam t (ay kümeleri), t(G−1);
  (iii) ay ortalamalarının ortalaması (her ay eşit ağırlık) için aynı bootstrap.
- **F15 (H0: dönem içinde yoğunluk ile R1 ilişkisiz), birincil:** **takvim çeyreği içinde tabakalı permütasyon** (R1 yalnız aynı çeyrekteki arzlar
  arasında karıştırılır; ortak dönem etkisini dışlar), istatistik tüm örneklem Spearman ρ, B = 200000, tek yönlü. Duyarlılık: (i) takvim ayı
  içinde tabakalı permütasyon; (ii) ay ortalamasından arındırılmış R1 ve yoğunluk sıralarıyla kısmi Spearman; (iii) ay kümeli bootstrap ile ρ'nun
  %99,9 güven aralığı.
- **Karar kuralı (her test için birincil yöntemle):** p ≤ sicildeki α_i (F13 0,00125; F15 0,000504) → "kümelenmeye dayanıklı"; değilse
  "boyut riski" notu ön kayıt raporuna ve derse işlenir (sicil yine değişmez). Duyarlılıklar karar değil, rapordur.
- **Ön inanç (denetim için, sicile yazılmaz):** F13 dayanıklı 0,9 (yüksek ortalama, aylar arası işaret tutarlılığı beklenir); F15 dayanıklı 0,55
  (ρ'nun bir kısmı sıcak dönemlerde hem katılımın hem getirinin yüksek olmasından gelebilir).
- **Güç (F15, normal yaklaşım):** n 126, çeyrek içi ilişki ρ_w için H0 sd ≈ 1/√125 ≈ 0,089; α 0,000504 → z 3,29 → eşik ρ ≈ 0,29.
  ρ_w 0,30 → güç ≈ 0,55; 0,35 → ≈ 0,75; 0,45 → ≈ 0,96. Tabakalama ρ_w'yi düşürür ama boş dağılımı da daraltır.

### F13/F15 boyut denetimi — sonuç (4 Aralık 2026; `scripts/kazanc/f13_f15_boyut.py`, `data/kazanc/f13_f15_boyut.json`, B 200000)
- **Plandan sapma (1):** R1, `origin/tarihsel-sonuc` dalındaki `tablo.csv` ile yeniden üretilemedi (dalda yalnız 95 arzda kişi başı tahsis var →
  n 94); F13 ekindeki genişletilmiş örneklem yalnız depodaki çıktıda (`data/kazanc/f13_arzlar.csv`, ffed690 — 5 Aralık notu: commit tam geçmişte var, F13 sonucuyla aynı commit; eleştirmen sığ klonda görememiş). Bu dosya kullanıldı: n 135,
  ort %65,47, medyan %44,35 ve F15 n 126, ρ 0,455 birebir yeniden üretildi. (Genişletme kodu depoda yok — yeniden üretilebilirlik açığı.)
- **Plandan sapma (2), güç hesabı:** tam örneklem ρ'su çeyrek içi permütasyonda sıfır etrafında değil, çeyrekler arası bileşen etrafında dağılır
  (boş ortalama 0,350, sd 0,043, %99,9 kantil 0,480). Plandaki "sd ≈ 0,089" yanlış çerçeveydi; karar istatistiği ve kuralı değişmedi.
- **F13-IPO — kümelenmeye dayanıklı.** Ay kümeli bootstrap (34 ay): 200000 tekrarda sıfır aşım, p ≤ 5e-6 (α 0,00125). Çeyrek kümeli 1,5e-5;
  küme-sağlam t 6,02 (t(33) p 4e-7); aylara eşit ağırlıkla ort %62,0, p ≤ 5e-6; 34 ayın 2'sinde ortalama negatif. Orijinal p 0,0005
  bootstrap çözünürlüğünün tabanıydı (1/2000), gerçek p daha küçük.
- **F15-TALEP — boyut riski.** Çeyrek içi tabakalı permütasyon p **0,0071** > α 0,000504 (ay içi 0,011). Dönem ortalamasından arındırılmış
  ρ: ay 0,22, çeyrek 0,24 (tam örneklem 0,455); 13 çeyreğin ortalamaları arasında ρ 0,43; ay kümeli bootstrap %99,9 aralığı 0,01–0,72.
  Yorum: ilişkinin yaklaşık yarısı dönem etkisi (sıcak piyasada hem katılım hem getiri yüksek); dönem içi ilişki olağan düzeyde var
  (p ≈ 0,007) ama LORD++ α'sında kanıtlanmadı. **Sicil değişmez** (F15-TALEP "gecti" kalır); bu not raporlarda F15'in yanında anılır.
  (5 Aralık, eleştiri 2026-12-04 küçük 1:) dönem etkisinin payı dönem tanımına bağlı: arındırılmış ρ yıl 0,337 / çeyrek 0,236 / ay 0,219 →
  tam örneklemin %26–%52'si dönem etkisi; yıl tabakasında p α'nın altında. "Yarıya yakın" kesin değil, bu aralık olarak okunmalı.
- **F13 yeniden üretimi (5 Aralık, eleştiri 2026-12-04 önemli 3):** `scripts/kazanc/f13_tahsis.py` tablo.csv'de boş kişi başı tahsisi
  sayfalar.json'daki "Yurt İçi Bireysel / Yurtiçi Bireysel / Yurt İçi Gerçek Kişi" satırından (bireysel lot ÷ bireysel kişi × fiyat)
  türetir; ardından `f13_ipo.py`. Sonuç: `data/kazanc/f13_arzlar.csv`'nin 186 satırının **186'sı birebir** (kisi_tl, R1, R0, tavan_gun farkı 0);
  ek 1 satır (DNISI, 2020 — test penceresi dışı). Pencere (2023-01 – 2026-11): n 135, ort %65,47, medyan %44,35 — aynı. Açık kapandı.
- Ekonomik sonuç: F13'ün kişi başı kazanç tahmini etkilenmez. F15'e dayanacak "yüksek talepte daha uzun tut" kuralı için beklenti yarıya
  yakın düşürülmeli; böyle bir test açılırsa birincil yöntem dönem içi tabakalama olur (D-zaman-kumesi).

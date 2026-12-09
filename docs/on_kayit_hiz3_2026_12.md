# E-HIZ-3 — Önceden konulmuş vadeli satış limit emri + spot koruma, OKX'teki tüm USDT vadeli sözleşmeler, 72 saatlik sanal deney

Ön kayıt: 6 Aralık 2026 ~03:30 TSİ (00:30 UTC). Olay verisi çekilmeden yazıldı. Önceki tek çağrı yalnız API biçim yoklamasıydı:
`scripts/tarihsel/okx_bicim_yoklama.py`, yalnız BTC, olay sayımı ve prim hesabı yok.

Onay: İbrahim (GPT notu, 6 Ara 03:17 TSİ) deneyi başlattı ve koşulları belirledi. Gerçek emir ve harcama yok. P1, P2 ve diğer deneyler değişmez.

Tür: sanal deney. Aile büyüklüğü 1: tek birincil kural kararı belirler. Diğer kollar duyarlılık olarak raporlanır.

## Gerekçe

K-HIZ-2'de bu mekanizma 6 büyük coinde 2022–23'te güçlüydü (+%1,2…2,3), 2025–26'da negatifti (−%0,8, n ≈ 27). Olay sayısı %93 azalmıştı.

Uç prim olayları asıl olarak defteri ince küçük coinlerde olur ve bunlar hiç sınanmadı. Bu deney o boşluğu ucuz ve geriye dönük olmayan biçimde ölçer.

## Evren ve veri (yalnız herkese açık OKX uç noktaları)

**Evren**
- Çalışma anında `state=live` olan tüm USDT teminatlı SWAP sözleşmeleri (yoklamada 544).
- Spot karşılığı: `uly`, örneğin `ABC-USDT`, canlı SPOT listesinde varsa "korunabilir". Yoksa "spotsuz"; bu coinler ayrı değerlendirilir, portföye girmez.

**Pencereler**
- Her pencere 4 saattir: W_k = [T0 + 4s·k, T0 + 4s·(k+1)).
- T0 = 6 Aralık 2026 04:00 UTC, yani ön kayıttan sonraki ilk 4 saatlik sınır.
- 18 pencere = 72 saat. Son pencere 9 Aralık 04:00 UTC'de biter.
- Bir pencere, bitişinden en az 4 saat 5 dakika sonra işlenir. Bu 4 saat, pozisyonların izlenip kapatılması içindir.
- Kaçırılan bir çalışma sonraki çalışmada telafi edilir; bunun için 1 dk mumların 24 saatlik erişim sınırı içinde kalınmalıdır. Telafi edilemeyen pencere "eksik" yazılır, sonuçtan çıkarılmaz ve raporda gösterilir.

**Veri**
- Vadeli 1 dk mum, endeks 1 dk mum: pencereden 4 saat önce başlayıp işleme anına kadar.
- Spot 1 dk mum: önceki 4 saat (likidite süzgeci) ve tutma süresi.
- İşlem geçmişi (`history-trades`): yalnız aday dakikalar ve korumanın kurulduğu aralık için.
- Fonlama geçmişi: yalnız pozisyon açılan coinler için.

## Sanal emir (fiyat ve miktar gelecek görülmeden belirlenir)

- θ = **%1,0** (birincil). Duyarlılık için %0,75 ve %1,5.
- Dakika t'nin emir fiyatı: L_t = I(t−1) kapanışı × (1+θ), tickSz'ye yukarı yuvarlanır. I = OKX endeksi. L_t yalnız t'den önce bilinen veriye dayanır.
- Emir yalnız-yapıcıdır (post-only). Vadeli kapanışı C(t−1) ≥ L_t ise o dakika emir konmaz, çünkü emir karşı tarafı alırdı.
- Miktar Q (kontrat) = taban((q / L_t) / ctVal, lotSz). q, pencere başındaki sermayeden belirlenir (aşağıda). Q < minSz ise emir yok.
- Dolum varsa kalan emir iptal edilir. O coinde pozisyon kapanana kadar yeni emir konmaz.

## Dolum senaryoları (garantili dolum yok)

- **Teorik (yalnız sayım):** dakika yükseği ≥ L_t ise tam dolum. Kapasite sınırı yok. Yalnız "teorik fırsat sayısı" olarak raporlanır.
- **Temel (birincil):**
  - Yalnız fiyatı **L_t'nin üzerinde** (eşit değil) gerçekleşen işlemler sayılır. Fiyat-zaman önceliğinde, L_t'nin üzerinde işlem olduysa L_t'deki tüm satış emirleri tükenmiştir.
  - Dolum = min(Q, bu işlemlerin toplam hacmi). Kısmi dolum minSz altındaysa dolum yok.
  - Dolum fiyatı L_t. Dolum anı, L_t'yi aşan ilk işlemin zamanıdır.
- **Kötümser:**
  - Dolum = min(Q, 0,25 × L_t'nin üzerindeki hacim). Sıranın önünde başkaları olduğu ve bizim emrimizin piyasayı caydırdığı varsayılır.
  - Dolum anı, L_t'yi aşan son işlemin zamanıdır.
- İşlem geçmişi sayfa sınırı yüzünden dakikanın tamamı okunamazsa yalnız okunan işlemler sayılır. Bu ihtiyatlı yöndedir.

## Koruma (spot alış)

**Gecikme**
- d ∈ {5 sn, **60 sn (birincil)**, 120 sn, 300 sn}.

**Fiyat**
- Koruma fiyatı, [dolum + d, dolum + d + 10 sn] aralığındaki spot işlemlerin **en yükseğidir**.
- Bu aralıkta işlem yoksa, sonraki ilk işlem fiyatı × 1,001 alınır.
- İşlem geçmişi okunamazsa, o dakikanın spot mum yükseği alınır.

**Likidite süzgeci (önceden)**
- Emir konacak coin, pencereden önceki 4 saatte spot 1 dk hacim medyanı ≥ 20 × q olmalıdır. Bu bilgi pencereden önce bellidir.

**Likidite denetimi (sonradan)**
- Koruma dakikasının spot hacmi ≥ 5 × koruma tutarı olmalıdır.
- Değilse işlem yine sayılır, ama "spot sığ" işaretlenir ve koruma fiyatı [koruma dakikası, +2 dk] mum yükseklerinin en yükseğine çekilir. Ayrıca ayrı raporlanır.

Koruma kurulana kadarki fiyat riski böylece fiyatların içinde yer alır.

## Çıkış ve maliyet

**Çıkış kuralı**
- Korumadan sonraki dakikalarda vadeli kapanışı / endeks kapanışı − 1 ≤ %0,1 olan ilk dakika tetikler. En geç 230 dakika tutulur.
- Çıkış, tetikten sonraki dakikada yapılır: vadeli o dakikanın **yükseğinden** geri alınır, spot o dakikanın **düşüğünden** satılır.

**Komisyon (OKX temel kademe)**

| Bacak | Oran |
|---|---|
| Vadeli giriş (yapıcı) | %0,02 |
| Vadeli çıkış (alıcı) | %0,05 |
| Spot alış | %0,10 |
| Spot satış | %0,10 |

**Fonlama**
- Tutma süresi içindeki her fonlama anında gerçek oran × vadeli tutarı eklenir. Pozitif oranda kısa taraf alır, negatifte öder.

**Getiri tanımı**
- Net getiri = (vadeli P&L + spot P&L + fonlama − komisyonlar) / (Q·ctVal·L_t).

## Portföy (1.000 $, kronolojik, aynı sermaye iki kez kullanılmaz)

**Slotlar**
- 20 slot. Her slot pencere başında q = özsermaye / (20 × 1,2) ayırır.
- 1,2 katsayısı = spot alış tutarı + 5× kaldıraçla vadeli teminatı (q/5).
- Bir slotun ayırdığı tutar, ancak pozisyonu kapanınca serbest kalır.
- Önceki pencereden taşan açık pozisyon, kapanana kadar slotunu tutar.

**Slot ataması**
- Atama her pencere başında yapılır.
- Aday coinler: korunabilir ve likidite süzgecini geçen coinler.
- Sıralama, pencereden önceki 4 saatte "vadeli yükseği > I(t−1)×(1+θ/2)" olan dakika sayısına göredir. Eşitlikte en yüksek prim kullanılır.
- En üstteki coinler, taşan pozisyonlardan kalan slotları alır.

**Hesaplama**
- Özsermaye yalnız kapanan işlemlerle değişir.
- Her (θ, gecikme, senaryo) kolu kendi portföyünü ayrı hesaplar.

**Spotsuz coinler**
- Ayrı tablo: teorik sayı ve temel dolumla korumasız açığa satışın getirisi. Portföye girmez.

## Ön eleme ölçütü (kesin kârlılık kanıtı değildir)

**Ölçüt**
- Birincil kol: θ %1,0, temel dolum, 60 sn koruma.
- 72 saatin sonunda üç koşulun hepsi aranır:
  - uygulanabilir işlem ≥ 20;
  - net ortalama ≥ %0,3 (tutara göre);
  - kârlı işlem ≥ %60.
- Ek olarak aynı θ ve gecikmede kötümser kolun net ortalaması > 0 olmalıdır.

**Sonuç**
- Geçerse daha uzun bir sanal deney önerilir: süre ve ölçüt ayrıca ön kayıtla belirlenir. Gerçek para kararı yine ayrıdır.
- Geçmezse yön kapanır. Daha düşük θ veya başka coin kümesiyle "kurtarma" yapılmaz.

## Rapor (72 saat sonunda, Telegram ve `docs/hiz3_rapor_2026_12.txt`)

**Birincil kol**
- uygulanabilir işlem sayısı;
- başlangıç ve bitiş sermayesi;
- net kazanç ($ ve %);
- en kötü tek işlem;
- portföyün en derin düşüşü;
- isabet oranı.

**Karşılaştırma ve ek tablolar**
- Teorik fırsat sayısı, kapasite sınırsız temel dolum sayısı ve uygulanabilir sayı yan yana gösterilir.
- Gecikme ve senaryo tablosu.
- θ duyarlılığı.
- Spot sığ ve spotsuz coinler ayrı gösterilir.
- Eksik pencereler.

## Kod

**Dosyalar**
- Betik: `scripts/hiz3.py`.
- İş akışı: `.github/workflows/hiz3.yml`. 4 saatte bir çalışır, ayrıca elle tetiklenebilir. Veri `hiz3-veri` dalına yazılır.
- İş akışı yalnız okur; emir uç noktası çağırmaz ve anahtar kullanmaz. Tek istisna Telegram raporudur.

**Değişiklik kuralı**
- Kod hatası düzeltmeleri bu dosyaya ek olarak yazılır. Kural değişikliği yapılmaz.

## Kod notu 1 (6 Ara ~04:20 TSİ; deney penceresi başlamadan, kural değişikliği değil)

Çağrı sayısını azaltmak için bir uygulama değişikliği yapıldı. Spot işlem geçmişi önce tek sayfada [aday dakika, +380 sn] aralığı olarak denenir.

Sıvı coinlerde aralık tek sayfaya sığmaz. Bu durumda yalnız her gecikmenin [h, h+10 sn] penceresi hedefli çekilir.

Hedefli pencerede hiç işlem yoksa "sonraki ilk işlem × 1,001" bilgisi elde olmaz. Bu durumda ön kayıttaki ihtiyatlı yedek kural kullanılır: o dakikanın spot mum yükseği.

Değişiklik, deney penceresi başlamadan (04:00 UTC'den önce) işlendi.

## Kapsam notu 2 (6 Ara ~05:10 TSİ = 02:10 UTC; deney penceresi başlamadan, yalnız işletim sayıları görülerek)

**Duman testinde görülen işletim sayıları**
- Pencere: deney öncesi 5 Ara 16–20 UTC.
- Getiri hesaplanmadı ve gösterilmedi.
- 544 sözleşmenin yalnız **219'unun** OKX'te spot karşılığı var.
- 4 saatte θ ≥ %0,75 için 2.601 aday dakika çıktı.
- İşlem geçmişi çağrıları (OKX sınırı ~10/sn) 20 dakikada bitmedi.

**Neden kapsam daraltıldı**

Depo gizli; GitHub Actions dakikaları P1/P2 ve v3 ile ortaktır. Pencere başına 40+ dakikalık bir iş bu sistemleri tehlikeye atar. Bu yüzden işletim kapsamı daraltıldı.

**Birincil kolun kuralı değişmedi:**
- Korunabilir coinlerde işlem geçmişi yalnız şu eşiği geçenler için çekilir:
  - ölçüt: önceki 4 saatte spot 1 dk hacim medyanı ≥ 20 × (1.000/24) × 0,8 ≈ 667 $;
  - %0,8 payı, özsermaye %20 düşmedikçe portföy süzgecinden geçebilecek her coini kapsar.
- Bu eşiğin altındaki coinler portföye zaten giremez. Kapasite sınırsız karşılaştırma da yalnız bu kümede yapılır; dışarıda kalan aday dakikalar `likitsiz_dk` olarak sayılır.
- Özsermaye %20'den fazla düşerse bu durum raporda belirtilir.

**Spotsuz coinler**
- İşlem geçmişi çekilmez.
- Ayrı tablo mumlardan hesaplanır: dokunmada tam dolum (iyimser) ve korumasız açığa satış.
- Bu tablo yalnız "spot karşılığı olmayan fırsat ne kadar büyük" sorusuna üst sınır verir; portföye girmez.

**Süre bütçesi**
- Betik içi süre bütçesi 38 dakika. Aşılırsa pencere "eksik (süre)" yazılır ve raporda gösterilir; kısmi veri kullanılmaz.
- İş akışı 45 dakikada kesilir.
- Yedek cron kaldırıldı: atlanan bir çalışma 4 saat sonra telafi edilir.

## Kapsam notu 3 (6 Ara ~05:30 TSİ = 02:30 UTC; deney penceresi başlamadan, yalnız işletim sayıları görülerek)

**Gerekçe:** Kapsam notu 2'den sonraki duman testinde likit korunabilir coinlerde 434 aday dakika çıktı ve işlem geçmişi çağrıları yine 20 dakikayı aştı. Getiri görülmedi.

**Daraltmalar**
1. İşlem geçmişi, her θ için yalnız şu coinlerde çekilir:
   - korunabilir;
   - likit (≥ 667 $ spot dk medyanı);
   - **sıralamadaki ilk 40** coin içinde.

   Sıralama pencereden önceki 4 saate dayanır. Portföy en çok 20 yeni coine emir koyabildiği için ilk 40 portföy kümesini kapsar. Kapasite sınırsız karşılaştırma da bu 40 coinle sınırlıdır ve raporda böyle adlandırılır. Kapsam dışındaki geçme dakikaları `ust_k_disi_dk` olarak sayılır.

   Bilinen küçük eksik: özsermaye artarsa süzgeç sıkılaşır. Ayrıca önceki pencereden taşan bir coin bu pencerede ilk 40'ta değilse, kapandıktan sonra o pencerede yeniden işlem açamaz. İkisi de işlem sayısını azaltır, artırmaz.
2. Tüm senaryo × gecikme tablosu (temel ve kötümser × 5, 60, 120, 300 sn) yalnız birincil θ = %1 için hesaplanır. θ %0,75 ve %1,5 duyarlılığı yalnız temel dolum ve 60 sn koruma ile hesaplanır. Raporda gösterilen kollar zaten bunlardı.
3. Sayfa sınırları:
   - vadeli işlem geçmişinde dakika başına en çok 15 sayfa;
   - spot aralık denemesinde 1 sayfa;
   - hedefli koruma penceresinde 3 sayfa.

   Okunamayan kısım için ön kayıttaki ihtiyatlı kurallar geçerlidir: yalnız okunan hacim sayılır; koruma fiyatı olarak mum yükseği kullanılır.

## İşletim notu 4 (6 Ara 15:50 TSİ = 12:50 UTC; ilk pencere işlenmeden, hiçbir sonuç görülmeden)

GitHub zamanlayıcısı `hiz3.yml` cron'unu hiç tetiklemedi. 04:17, 08:17 ve 12:17 UTC çalışmalarının hiçbiri başlamadı (eleştiri 2026-12-06 önemli 1).

**Yapılanlar**
- İş akışı 12:50 UTC'de elle tetiklendi. Betik bekleyen pencereleri telafi eder.
- İş akışı artık her v3 çalışmasından ("Deneysel kripto uyarisi", günde ~12 kez) sonra da başlar. İşlenecek pencere yoksa yaklaşık 1 dakikada biter.

**Geçerlilik koşulu (kural değişikliği değil)**
- 18 pencereden 5'i veya daha fazlası (> %25) işletim nedeniyle "eksik" kalırsa sonuç **"işletim nedeniyle geçersiz"** yazılır.
- Bu durumda ön eleme hükmü (geçti/geçmedi) ve "yön kapanır" kararı **verilmez**.
- 4 veya daha az eksik pencerede işlem sayısı ölçütü (≥ 20) aynen uygulanır ve eksik pencereler raporda gösterilir.

## Sonuç (9 Ara 2026, 72 saat tamamlandı)

Kaynak: `hiz3-veri` dalı, `data/hiz3/rapor.txt` (08:51 UTC çalışması). Tam rapor: `docs/hiz3_rapor_2026_12.txt`.

- **Pencere:** 18/18 işlendi, eksik 0. Geçerlilik koşulu sağlandı; hüküm verilebilir.
- **Birincil kol (θ %1, temel dolum, 60 sn koruma):** 466 uygulanabilir işlem (teorik korunabilir dokunma epizodu 1.277; kapasite sınırsız temel dolum 495). Net ortalama **−%2,03**, kârlı işlem **%9** (40/466). Sermaye 1.000 $ → **683,10 $**, net **−316,90 $ (−%31,69)**. En kötü işlem −7,10 $ (−%50,63), en derin düşüş −%31,69.
- **Kötümser kol:** n 465, ortalama −%2,05.
- **Gecikme × senaryo:** 5–300 sn arası 8 kolun hepsi −%1,9 ile −%2,3 arasında. Gecikme sonucu değiştirmiyor.
- **θ duyarlılığı:** %0,75 → −%1,78, %1,5 → −%2,23. Hiçbir eşik sıfırın yakınına gelmiyor.
- **Ön eleme: GEÇMEDİ.** İşlem sayısı (≥ 20) dışındaki üç koşulun üçü de açık farkla tutmadı.

**Karar (ön kayda göre):** Yön kapandı. Daha düşük θ ya da başka coin kümesiyle kurtarma denemesi yapılmayacak. Sicilde `E-HIZ-3` sonuçlandırıldı.

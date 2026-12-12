# Ön kayıt — B-ENDEKS-1: BIST 100'e alınan paylarda duyuru → yürürlük net artık getiri (12 Aralık 2026, otonom oturum)

Bu belge, test kodu (`scripts/tarihsel/bist_endeks_v6.py`, birim testleri `tests/test_bist_endeks_v6.py`) ve sicil kaydı `B-ENDEKS-1`
ile **aynı commit'te**, olay pencerelerinin fiyatı hiçbir aşamada okunmadan yazıldı. Önceki oturumlar (7–11 Ara) yalnız metaveri ve
pencere DIŞI günlük çiftleri okudu (v4 `bolunme_dogrulama`, v5 `tani`); pencere içi getiri hiçbir çıktıda yok. Körlük beyan düzeyindedir
(D-veri-korlugu): okuma iz bırakmaz; kanıt, `tarihsel-sonuc-bist` dalında `bist_endeks6/` klasörünün bu commit'ten sonra oluşmasıdır.
Kilitli deneylerden (config/kilit.json, Ocak 2027 makro testi) ayrıdır ve onları değiştirmez.

## 1. Mekanizma (katalog 37, C grubu "zorunlu akış")
BIST 100'ü izleyen endeks fonları/BYF'ler ve VİOP endeks vadeli arbitrajcıları, endekse alınan payları yürürlük gününden önceki son kapanışta
fiyattan bağımsız almak zorundadır. Duyuru (≈ yürürlükten 10–19 takvim günü önce; medyan 13) ile yürürlük arasında bu talep önceden bilinir.
Avantaj: talebin zamanı ve yönü kesin. Neden kapanmamış olabilir: Türkiye'de pasif fon payı küçük ve dağınık, etki küçük ölçekli
paylarda likidite sınırlı, bireysel yatırımcı ilgisi düşük. Karşı taraf: önceden konumlanan likidite sağlayıcılar ve yürürlükte satan
erken konumlananlar. D-zamanlama ölü bölgesinin kapsamı dışında (zorunlu akış, olay bazlı).

## 2. Literatür yenilik kontrolü
- 7 Ara (OpenAlex + WebSearch): "The effects of changes in index composition on stock prices and volume: Evidence from the Istanbul stock
  exchange" (2006); "Effects of Changes in Index Composition on Stock Market: Evidence from the ISE" (2001); Boğaziçi tezi (BIST 100/30
  endeks bileşen değişiklikleri); Aydıner & Altay (Ankara SBF Dergisi); "Is there an index effect in frontier markets?" (2026).
- 12 Ara (iki WebSearch): ayrıca TR Dizin "Endeks etkisi: getiri oranlarının endeks değişimlerine olan reaksiyonunun Borsa İstanbul'da
  analizi" ve DergiPark'ta birden çok olay çalışması. Bulgu sayıları okunmadı (yalnız başlık; gözetimsiz oturumda WebFetch kullanılmadı).
- Sonuç: mekanizma Türkiye'de yayımlanmış (2001, 2006 ve sonrası); 2015 sonrası BISTECH dönemi için duyuru→yürürlük penceresinde net,
  maliyet sonrası, dönem kümeli bir test görmedim. F23 koruma oranlarına göre gelişmiş piyasalarda endeks etkisi yayından sonra
  belirgin zayıfladı (S&P 500); bu (b) için niteliksel girdidir, olasılık değildir. Yayımlanmış olması beklentiyi düşürür, elemez.

## 3. Evren ve dışlamalar (sayılar metaveriden; sonuç verisi değil)
Kaynak: `tarihsel-sonuc-bist` v4 `bist_endeks4/kapsam_nedeni.csv` (1c6acf8), endeks "BIST 100", tür "alinacak";
yürürlük 2015-10-01 … 2026-10-01: **40 dönem, 303 olay**. Takvime göre beklenen 45 dönem; eksik 5 dönem (2025T1, 2025T2, 2025T4, 2026T1,
2026T2; yalnız KAP'ta, otomatik erişime kapalı) **sonradan eklenmez**. Dışlamalar, bu sırayla, ayrı satırlar olarak sayılır:

| Dışlama | Önceden bilinen sayı | Tanım |
|---|---|---|
| birlesme | 1 (ADANA 2020T1) | mekanik değişiklik |
| **seri_yok (borsadan çıkmış; hayatta kalma dışlaması)** | 4 (KIPA 2015T4, DGKLB 2018T1, KERVT 2019T1, KERVT 2023T1) | Yahoo'da hiç seri yok. Tüm BIST 100 ana örneklemde 17 olay (alınacak 4, çıkarılacak 5, yedek 8). Eleştiri 2026-12-10 küçük 2 |
| **yahoo_kesimi (sabit liste)** | 4: INVES 2022T3, KLRHO 2023T1, ASGYO 2024T1, REEDR 2024T2 | v4'ün 14 kodluk sabit listesi (ARTMS, ASGYO, AVPGY, BINHO, GRTHO, INVES, KLRHO, KTLEV, MOGAN, ODINE, PASEU, REEDR, RGYAS, SKYMD) içindeki kodların, v4'te kapsamı tam olmayan alınacak olayları. Liste kural değil; v4'ün (B) kolu metaveri görülerek eklendi (eleştiri 2026-12-10 küçük 3), bu yüzden burada sabit liste olarak donduruldu. Listedeki kodların kapsamı tam olan diğer olayları (BINHO, KTLEV, ODINE, RGYAS alınacakları) dahildir |
| endeks_yok / pencere_yok / endeks_kirik | beklenen 0 | XU100.IS kapanışı yok; giriş ≥ çıkış; pencerede XU100 günlük |Δ| > %50 (yeniden ölçekleme) |
| seri_yok_istek / fiyat_eksik | bilinmiyor | istek başarısız (çalıştırmada 19 kodda 404 görülmüştü; bu evrende hiçbiri beklenmez); payın E ya da X gününde kapanışı yok (işlem durdurma). Yedek seçim YOK: eksik olay dışlanır, başka gün ya da başka seri kullanılmaz |
| kayitsiz_sicrama (v5) | bilinmiyor (pencere dışı orana göre ~3/303) | [duyuru −30 g, yürürlük +30 g] içinde ardışık iki işlem günü, aralık ≤ 5 takvim günü, ±3 günde bölünme kaydı yok, |r−1| > T(t); T = %21 (t ≥ 2015-11-30, sınır veriyle doğrulandı), %30 (öncesi). İki yön |

Beklenen birincil örneklem: ≤ 294 olay, ≤ 40 dönem.

### 3.1 Bilinen kör nokta — küçük kayıtsız bedelsizler (eleştiri 2026-12-11 önemli 1 i)
%21 eşiği yalnız f ≥ 1/0,79 = 1,266 bedelsiz/bölünmeleri görür. 2015-11-30 sonrası 317 kayıtlı bölünmenin **58'i (%18) f < 1,266**
(tüm dönemde 444'ün 136'sı, %31). Büyük işlemlerde kayıtsız/kayıtlı ≈ 66/181 = 0,36 oranı küçüklere uygulanırsa evrende **~21 kayıtsız küçük
işlem** beklenir; v5 bunların hiçbirini dışlayamaz. Oran: ~21 / 547.802 kod-gün ≈ 3,8·10⁻⁵ / gün; elde tutma ≈ 8 işlem günü →
olay başına ≈ **3·10⁻⁴**, 294 olayda beklenen ≈ **0,09 bozuk olay**. Tek bir bozuk olay (f = 1,15) o olayın getirisini ≈ −%13 bozar;
en küçük dönemde (2 olay) m'ye etkisi ≈ −%13 / 2 / 40 = −%0,16. Yön: yalnız aşağı (test için tutucu). Ayrıca duyarlılık s3.

## 4. Değişkenler ve seriler
- **Kullanılacak seriler (Yahoo chart v8, günlük, 2014-01-01'den):** XU100.IS (piyasa) ve şu 174 pay (`<kod>.IS`): ADEL, ADESE, AFYON, AGHOL,
  AGROT, AHGAZ, AKCNS, AKFGY, AKFYE, AKGRT, AKSGY, ALBRK, ALCTL, ALFAS, ALKIM, ALTNY, ANELE, ANHYT, ANSGR, ARASE, ARDYZ, ASTOR, ASUZU, AVOD,
  AYDEM, AYEN, AYGAZ, BAGFS, BALSU, BANVT, BASGZ, BERA, BFREN, BIENY, BINHO, BIOEN, BIZIM, BJKAS, BOBET, BRISA, BRSAN, BRYAT, BTCIM, BUCIM,
  CANTE, CEMAS, CEMTS, CIMSA, CLEBI, CRFSA, CWENE, DEVA, DGATE, DOAS, DOCO, DSTKF, ECZYT, EGEEN, EGGUB, ENERY, ENKAI, ENTRA, ERBOS, ESEN,
  EUPWR, EUREN, FENER, FLAP, GENIL, GENTS, GEREL, GESAN, GLRMK, GLYHO, GOLTS, GOODY, GRSEL, GSDHO, GSRAY, GWIND, HDFGS, HEKTS, HLGYO, HURGZ,
  ICBCT, IEYHO, IHLAS, IHLGM, IMASM, INDES, ISDMR, ISFIN, ISGYO, ISMEN, IZENR, IZMDC, JANTS, KAREL, KARSN, KARTN, KATMR, KAYSE, KCAER, KLGYO,
  KLMSN, KLSER, KMPUR, KONTR, KONYA, KORDS, KRONT, KRVGD, KTLEV, KUTPO, KUYAS, KZBGY, LMKDC, LOGO, MAVI, MIATK, MPARK, NTHOL, NUGYO, NUHCM,
  OBAMS, ODINE, OYAKC, OZGYO, OZKGY, PAPIL, PARSN, PEKGY, PENTA, PETUN, PNSUT, POLHO, PRKAB, PSGYO, QUAGR, RGYAS, RTALB, RYGYO, RYSAS, SARKY,
  SASA, SAYAS, SDTTR, SELEC, SKBNK, SMRTG, SNGYO, TABGD, TATEN, TATGD, TCKRC, TKNSA, TMSN, TRCAS, TRENJ, TRGYO, TRILC, TSPOR, TTRAK, TUKAS,
  TUREX, TURSG, ULUUN, VERUS, VESBE, YATAS, YEOTK, YYLGD, ZOREN, ZRGYO. Kod eşlemesi v3 `kod_esleme.csv` "kabul" (YAZIC→AGHOL, GUSGR→TURSG,
  IPEKE→TRENJ ve diğerleri v4 `fiyat_kodu` sütunu).
- **Yedek seçim kuralı:** yok. XU100.IS alınamazsa çalıştırma durur ve aynı kodla yeniden çalıştırılır (XU030 vb. ikame edilmez); bir pay serisi
  alınamazsa olay `seri_yok_istek` ile dışlanır ve sayılır.
- Giriş **E** = duyuru tarihinden sonraki ilk XU100 işlem günü kapanışı (duyuru saati bilinmediği için aynı gün kapanışı kullanılmaz).
  Çıkış **X** = yürürlük başlangıcından önceki son XU100 işlem günü kapanışı (pasif fonların alım yaptığı kapanış).
- AR = C_X/C_E − I_X/I_E (Yahoo `close`, fiyat getirisi; XU100 fiyat endeksi). **net = AR − %0,30** (komisyon + yayılma, gidiş-dönüş).
- Birincil istatistik **m** = dönem (yürürlük çeyreği) içi eşit ağırlıklı net ortalamaların, dönemler arası eşit ağırlıklı ortalaması
  (her çeyrek sabit sermaye; 2020T1 22 ve 2026T4 27 olay ağırlığı şişirmez).

## 5. Test ve karar
- H0: m ≤ 0; H1: m > 0 (tek yönlü). D-zaman-kumesi: birincil dönem kümeli bootstrap.
- **p = max(p_boot, p_t)**: p_boot = dönem ortalamalarının merkezlenmiş bootstrap'ı (B = 1.000.000, tohum 20261212); p_t = tek yönlü t (df = D−1).
  İkisinin büyüğü alınır, çünkü güç simülasyonunda bootstrap küçük örneklemde hafif liberal çıktı (aşağıda). m ≤ 0 ise p = 1.
- **Karar:** `sicil.sonuclandir("B-ENDEKS-1", p, etki)` LORD++ ile (bugün sıra 14, lord_alfa 0,000777). **Tutucu α (bugün 0,000609) bağlayıcıdır:**
  p bu ikisi arasında kalırsa "boyut riski sonrası geçmedi; uygulamaya alınmaz".
- Raporlanan, ölçüt olmayan duyarlılıklar: s1 maliyet %0,60; s2 penceresinde bölünme kaydı olan olaylar hariç (v4: 16 olay); s3 pencerede kayıtsız
  tek günlük düşüşü < −%10 olan olaylar hariç (eleştiri 2026-12-11 önemli 1 ii; ana karar değişmez); s4 Yahoo `adjclose` (temettü düzeltmeli;
  fiyat getirisi temettü günü nedeniyle aşağı yanlıdır); s5 giriş E günü açılışı (Yahoo açılış kalitesi bilinmiyor); s6 2019T4 (duyuru 11632,
  `endeks_cikarim` etiketli) hariç; s8 alt dönemler 2015T4–2020T4 ve 2021T1–2026T4 (ikisinde de işaret pozitif mi).
- Betimsel: brüt AR; yürürlükten sonraki 5 işlem günü geri dönüş (X → X+5); çıkarılacaklar (maliyetsiz AR; açığa satış bireysel için sınırlı,
  test değil); uzun boşluklu olay sayısı; pencere dışı mutlak bantlar (eleştiri 2026-12-11 küçük 2b).
- Sonuçtan sonra tanım, dışlama, pencere, maliyet ya da istatistik değiştirilmez. Kod hatası bulunursa düzeltme ayrı commit + eski/yeni
  çıktı karşılaştırması ile ve sicile yeni satır olarak yazılır.

## 6. Güç ve boyut (veri değil; `scripts/tarihsel/bist_endeks_guc.py`, tohum 20261212)
Model: net_AR = μ + s_p·z_dönem + s_i·t₃/√3; dönem olay sayıları gerçek metaveri (40 dönem, 294 olay). Varsayım ızgarası (veri değil):
s_i ∈ {%6, %9} (≈ 8 işlem günü, günlük özgün oynaklık %2–3), s_p ∈ {%1, %2,5}. Boyut 400 simülasyon (B = 4.000), güç 200 (B = 20.000), α = 0,0006:

| s_i | s_p | Boyut α=0,05 | Boyut α=0,01 | Güç μ=%0,5 | μ=%1 | μ=%2 | μ=%3 |
|---|---|---|---|---|---|---|---|
| %6 | %1 | 0,045 | 0,010 | 0,04 | 0,24 | 0,92 | 1,00 |
| %6 | %2,5 | 0,078 | 0,018 | 0,01 | 0,10 | 0,66 | 0,97 |
| %9 | %1 | 0,050 | 0,008 | 0,01 | 0,06 | 0,59 | 0,91 |
| %9 | %2,5 | 0,040 | 0,008 | 0,02 | 0,07 | 0,41 | 0,80 |

Yorum: net etki %1 ise güç 0,06–0,24 (düşük); %2 ise 0,41–0,92. Bir boyut hücresi liberal (0,078) → p = max(p_boot, p_t) kuralı.
D-guc-aylik'in "güç < 0,2 ise daha güçlü tasarım ara" kuralı aylık tek seri içindir; burada daha güçlü tasarım (BIST 30/50 olaylarını eklemek)
aynı payları tekrar eder (bağımlı), çıkarılacakları eklemek açığa satış gerektirir. Test bu gücüyle açılır; on_inanc gücü aşmaz.

## 7. Önsel inanç (sicile yazıldı)
- **on_inanc = 0,12** (P(gerçek net m ≥ ~%1,5) ≈ 0,25 × o bölgede güç ≈ 0,5).
- **on_etki = net m ≈ +%0,6 / olay (brüt ≈ +%0,9), 90% aralık −%1 … +%2,5.**

## 8. Gerçekleştirme (geçerse)
Bireysel yatırımcı: duyurudan sonraki gün kapanışa yakın alım, yürürlük öncesi son gün kapanış seansında satış; T+2 takas, komisyon ≈ %0,04–0,1
tek yön + yayılma. Kapasite: küçük paylarda günlük hacmin %1–2'si. Geçerse ayrı ileri test (2027T1–T2 duyuruları) sanal defterde açılır;
gerçek işlem yok.

## 9. Yeniden üretim
`tarihsel.yml` (betik `bist_endeks_v6`, grup `bist`) → `tarihsel-sonuc-bist` dalı `bist_endeks6/`. Girdi: aynı dalın `bist_endeks3/` (olaylar,
kod eşleme) ve `bist_endeks4/kapsam_nedeni.csv`. Yeniden üretim komutu (yerelde, dal `sonuc/` altına açılmışken):
`python scripts/tarihsel/bist_endeks_v6.py`. Yahoo verisi zamanla değişebilir (geçmiş düzeltmesi); çıktı dosyası çalıştırma zamanını yazar.

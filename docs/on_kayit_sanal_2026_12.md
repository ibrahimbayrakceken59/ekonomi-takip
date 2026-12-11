# K-SANAL-1 / E-SANAL-1 — otomatik sanal işlem aşaması (ön kayıt, 5 Ara 2026, ilk çalışmadan önce)

Amaç: 1.000 $'lık gerçek pilottan ÖNCE, mevcut 4 trend seçicinin (K-REJİM-1b modeli, 4 trend adayı; ileri test K-REJİM-1c ile aynı strateji)
gerçek vadeli piyasa fiyatları ve emir defteriyle, tamamen otomatik ve gerçek emir olmadan uygulanması. Yeni strateji/parametre YOK.
Mevcut deneyler (E-ARSİV-VADELİ, E-CANLI-SPOT v3.2, K-REJİM-1/1b/1c ileri, K-KESİT-1 M4) değiştirilmez.

## Uygulama
- Sinyal: canlı v3'ün trend adayları (model `secildi`), v3 defterinden okunur. v3 ile aynı spot veri ve model.
- Yürütme mekânı: OKX USDT perpetual (Actions'tan erişilebilen gerçek vadeli piyasa). Binance vadeli API'si (fapi) Actions'tan 451 ile engelli;
  www.binance.com üzerinden aynı veriye ulaşmak coğrafi engeli dolanmak olacağından KULLANILMAZ. Binance testnet erişilebilir ama defteri gerçek
  değil → yalnız emir mekaniği aynası (isteğe bağlı, sahte para, BINANCE_TESTNET_KEY/SECRET gizli değerleri varsa).
- Giriş: v3 çalışması bittikten hemen sonra (workflow_run), OKX gerçek defterinde taker yürüyüş; sinyal 1 saatten eskiyse alınmaz ("bayat").
- Boyut: 1b kuralları, k = 1, risk %1 × cüzdan (gerçekleşen) bakiyesi — ön kayıtlı 1b kuralı. Binance miktar adımı / en az nominal uygulanır.
- Stop: ilk 2 × ATR(sinyal mumu, OKX perp 4 s), her tamamlanmış 4 s mumdan sonra 3 × ATR iz süren (backtest sim_tek ile birebir; birim testli).
  Tetik 1 dk OKX mumlarıyla; dolum = stop (boşlukta dakika açılışı) × o anki defter etkisi. Ücret %0,05 taker iki taraf; gerçek OKX fonlaması.
- MTM: her çalışmada mark fiyatla; ayrıca son 4 saatin aleyhe fitilleriyle. Durdurma: MTM düşüş ≤ −%35 (k = 1; geçmişte saatlik en kötü −%29/−%45).

## Ölçüm
Sinyal eşliği (canlı spot tetikleri ↔ Binance perp arşivi tetikleri, Jaccard), yürütme eşliği (aynı işlemin Binance perp arşivinde backtest çıkışı ile R farkı),
maliyet (ücret + giriş defter etkisi + stop kayması; model 16 bp, stopta +5), gecikme/mekân farkı (OKX dolum − Binance perp mum açılışı), net R, MTM düşüş.

## Backtest referansı ve belirsizlik
Alınan 1.267 işlem (2023-07 – 2026-11): ort net R +0,087, işlem sd 1,61, ayda ~31 işlem. 100 işlemde standart hata ≈ 0,16–0,18 R:
100 işlem küçük bir avantajı kanıtlayamaz, ancak büyük bozulmayı yakalar. Bu yüzden karar iki parçalıdır: (a) zarar testi H0: μ = 0,087 (tek yönlü),
(b) şüpheci önsel μ ~ N(0,044, 0,087²) (backtestin yarısı; önsel P(μ>0) = %69) ile sonsal P(μ > 0). Standart hata haftaya kümeli.

## Karar kuralları
- **30 işlem (operasyonel):** eşlik ≥ %90, maliyet ≤ 1,5 × model, durdurma yok → DEVAM; değilse DÜZELT (motor/otomasyon; strateji değişmez). Performans yalnız betimsel.
- **100 ve 300 işlem:**
  - DURDUR: zarar testi p ≤ 0,05 VEYA sonsal P(μ>0) < 0,5 VEYA maliyet > 1,75 × model VEYA durdurma sınırı.
  - PİLOT ÖNERİLİR (1.000 $, 0,5×; kullanıcı onayı şart): maliyet ≤ 1,25 × model, eşlik ≥ %90, zarar testi p > 0,10, sonsal P(μ>0) ≥ 0,75.
  - Aksi: SANAL DEVAM.
- Gerçek sermaye (pilot sonrası, > 1.000 $): pilotta ≥ 100 gerçek işlemle aynı ölçüler ve birleşik (sanal + pilot) sonsal P(μ>0) ≥ 0,90.
  Bu, ortalama R backtest düzeyinde kalırsa birkaç yüz ek işlem gerektirir; tarih sözü verilmez.
- Kurallar sonuç görüldükten sonra değiştirilmez; değişiklik yeni sürüm + zaman damgasıyla ayrı deney olur.

## s1.1 eki (5 Ara 2026 ~17:45 TSİ, ilk gerçek sanal işlemden ÖNCE; GPT incelemesi)
- **Çıkış maliyeti TAHMİNDİR:** stop tetiklendiği andaki defter ölçülemez (motor 4 saatte bir çalışır). Çıkış etkisi, sembolün kayıtlı defter görüntülerinin
  (her çalışmada alınan) medyan etkisinden nominale göre ara değerle tahmin edilir ve `cikis_maliyet_kaynak` ile etiketlenir. Giriş etkisi ÖLÇÜLÜR.
  Ayrıca kötümser sınır: tetik dakikasının aleyhe ucundan dolum → `R_kotumser`; değerlendirmede ikisi birlikte raporlanır.
- **Giriş öncesi hareket:** giriş mumunda iz süren stop yalnız giriş SONRASI dakikaların uçlarıyla güncellenir.
- **Boşluk:** girişten sonra herhangi bir dakikanın açılışı stopun ötesindeyse (eksik dakika sonrası dahil) temel dolum = o açılış; stoptan garantili dolum yok.
- **Eksik veri:** bir 4 s mumda dakika kapsaması < %95 ise o mum işlenmez, sonraki çalışmada yeniden denenir; 24 saat sonra hâlâ eksikse backtest gibi 4 s mumla
  denetlenir ve `veri = 4s_yedek` işaretlenir. Mark fiyat alınamazsa son dakika kapanışı; o da yoksa MTM boş bırakılır (durdurma ve tepe güncellenmez).
  Fonlama sorgusu başarısızsa `fon_durum = bekliyor`, sonraki çalışmalarda tamamlanır ve cüzdana eklenir. Kısmi dolum: < %50 ise alınmaz, aksi hâlde dolan kısım.
- **Kümeli standart hata:** CR1, farklı büyüklükte haftalar için V = G/(G−1)·Σ_g(Σ_i∈g(R_i − R̄))²/n² (s1.0'daki haftalık toplamların varyansı formülü
  eşit olmayan haftalarda yanlıştı; birim testle bağımsız hesapla karşılaştırıldı).
- **Önsel duyarlılığı:** değerlendirmede P(μ>0) ortalama {0; 0,0435; 0,087} × sd {0,05; 0,087; 0,20} ve düz önsel için raporlanır.
  Karar kuralına ek koşul: PİLOT için düz önselle de P(μ>0) ≥ 0,60 (canlı verinin kendisi de olumlu yönde olmalı).
- **P2 (izleme):** aynı sinyallerle ayrı defter; oynaklık hedefi %30, üst 1,4×, risk %1·k × MTM özkaynak; σ = P1 günlük MTM getirisinin son 60 gün oynaklığı
  (20 günden azsa backtest tohumu 0,372). Karar yalnız P1 ile verilir; P2 boyut kuralı karşılaştırmasıdır.
- Her kapanan işlemde: net, pnl ($), cüzdan_sonra, maliyet_usd, risk_usd, R, R_kötümser, fonlama durumu, veri kaynağı kaydedilir.

## s1.2 eki (5 Ara 2026 ~18:00 TSİ, ilk gerçek sanal işlemden ÖNCE; GPT incelemesi)
- **Pilot maliyet ölçüsü = toplam yürütme farkı:** ücret + giriş defter etkisi (ölçülen) + stop kayması (dolum temeli ile stop arasındaki aleyhe fark,
  boşluklar dahil, 1 dk ile ölçülen) + çıkış defter etkisi (tahmin). Model 21 bp (16 + stop 5) ile karşılaştırılır.
- **Veri tamlığı şartı:** şunlardan biri varsa PİLOT ÖNERİSİ ÜRETİLMEZ ("VERİ EKSİK — kanıt yetersiz"): fonlaması bekleyen işlem; cüzdan ya da son MTM özkaynağı yok;
  son 7 günde eksik MTM; Binance perp arşivi eksik sembol; arşivde yürütme eşliği hesaplanamayan işlem; boş sinyal eşliği penceresi; ölçülemeyen stop kayması.
  30 işlem denetiminde de eksik veri "DÜZELT" sayılır. DURDUR koşulları veri eksikken de uygulanır.
- **Pozisyon adımı** saf fonksiyonda (`motor.pozisyon_adim`), birim testli: giriş dakikası (işlem öncesi fiyatlar içerebilir) stop taramasına ve iz süren
  güncellemeye girmez; giriş mumu önceki çalışmada kısmen tarandıysa iz süren stop giriş sonrası TÜM dakikaların uçlarıyla hesaplanır (s1.1'de yalnız taranmamış
  kısım kullanılıyordu — hata); diğer kısmen taranmış mumlarda iz süren 4 s mumun tamamıyla, stop taraması yalnız taranmamış kısımla; oluşmakta olan mumda
  yalnız kesintisiz dakikalar taranır (eksik dakika atlanmaz).
- Bilinen sınır: giriş dakikasının giriş SONRASI kısmı da taranmaz (en fazla < 1 dk; stop ≥ 2 ATR uzakta).

## s1.3 eki (5 Ara 2026 ~18:15 TSİ, ilk gerçek sanal işlemden ÖNCE; GPT incelemesi)
- **Eksik dakikada stop:** kapsama ≥ %95 olsa bile taranan pencerede eksik dakika varken mevcut dakikalar tetiklemediyse ve 4 s mumun ucu stopa ulaştıysa
  tetik eksik dakikadadır: çıkış ilk eksik dakikada, temel = stop (pencere mum başında başlıyor, ilk dakika eksik ve mum açılışı stopun ötesindeyse açılış),
  kötümser = mum ucu, `veri = eksik_dakika_tetik`. Giriş mumunda mum ucu giriş öncesine ait olabilir; muhafazakâr olarak tetik sayılır.
- **Yedek çıkış zamanı:** giriş mumunda çıkış zamanı girişten sonraki ilk dakikadan önce olamaz.
- **Eşik değerlendirmesi veri bekler:** 30/100/300 değerlendirmesi her zaman İLK 30/100/300 kapanan işlemle yapılır. Veri eksikse (fonlama, arşiv gecikmesi,
  MTM, yürütme eşliği) eşik "bekleyen" olur, kısa bir bildirim gider ve her çalışmada otomatik yeniden denenir; veri tamamlanınca rapor ve karar gönderilir.
  10 gün içinde tamamlanmazsa "VERİ EKSİK" olarak kesinleşir (pilot önerisi yok). Son işlemlerin Binance arşivi henüz yayımlanmadıysa bu da eksik sayılır.

## s1.4 eki (11 Ara 2026, otonom oturum; eleştiri 2026-12-10-2 önemli 2) — yürütme rejimi değişimi
Bu ek, 10 Ara 17:00Z sonrasındaki P1/P2 defter satırları, raporları ve bildirimleri OKUNMADAN yazıldı. Kaynak yalnız Actions çalışma metaverisidir (zaman damgaları).
- **Rejim A (zamanlama tesadüfi):** v3 yalnız GitHub zamanlayıcısıyla (`schedule`) başlıyordu; sinyalin "bayat" (> 1 sa) olup olmadığı GitHub'ın gecikmesine bağlıydı.
- **Rejim B (zamanında tetik):** Cloudflare bekçisi v3'ü her 4 s mum kapanışından 7 dk sonra `workflow_dispatch` ile başlatır (675b672).
  **Ayrım anı: 2026-12-10T20:07:15Z** — ilk başarılı Worker tetiği (`Deneysel kripto uyarisi` çalışması 48636171189, olay `workflow_dispatch`).
  Bir işlemin rejimi, sinyal mumunun kapanış zamanına göre atanır: kapanış ≥ 2026-12-10T20:00Z → B, öncesi → A.
- **Gecikme kanıtı (metaveri):** Rejim B'nin ilk dört tetiği 20:07:15Z, 00:07:14Z, 04:07:14Z, 08:07:14Z; ardından `Sanal islem (E-SANAL-1)` çalışmaları
  48636804213 (bitiş 20:11:16Z), 48679400761 (00:12:44Z), 48711353096 (04:12:16Z), 48742711103 (08:12:51Z) → mum kapanışından sanal işlem bitişine en çok 12 dk 51 sn (< 1 sa).
- **Karar kuralları DEĞİŞMEZ:** 30/100/300 değerlendirmesi s1.3'teki gibi ilk 30/100/300 kapanan işlemle, iki rejim birlikte sayılarak yapılır.
- **Rapor ayrımı (yeni, yalnız raporlama):** her aşama raporunda ayrıca (i) rejim başına işlem sayısı, net R ortalaması ve standart hatası; (ii) rejim başına "bayat" ret oranı
  (bayat ret / v3 trend sinyali); (iii) sinyal ve yürütme eşliği yalnız Rejim B işlemleriyle ayrıca verilir (A'daki işlemler zamanında çalışmaya şartlı bir alt örneklemdir).
  Rejim A ile B arasındaki fark için ayrı test yapılmaz (n küçük; çoklu test yok), yalnız betimsel.
- Gerekçe: Rejim A'da alınan işlemler "GitHub'ın tesadüfen zamanında çalıştığı mumlar" alt örneklemidir; Rejim B neredeyse tüm sinyalleri alır. Kural/eşik değişmediği halde
  alınan işlem kümesi değiştiği için iki rejimin karışımı raporda görünür olmalı.

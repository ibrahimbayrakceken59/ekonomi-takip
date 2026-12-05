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

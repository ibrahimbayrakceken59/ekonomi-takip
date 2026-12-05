# Ön kayıt — K-AKIS-1: profesyonel/algoritmik işlemcilerin yöntemleri, maliyet sonrası (5 Aralık 2026; commit saati esas, veri analizinden önce)

Amaç: popüler yöntemleri doğrulamak değil; ekonomik gerekçesi olanları ölçülebilir kurala çevirip maliyet sonrası test etmek.
Veri türleri AYRI etiketlenir: **[akış]** gerçek agresif işlem akışı (Binance mumlarındaki taker alış hacmi — işlemlerden toplanmış gerçek veri,
saatlik toplu), **[OI]** gerçek açık pozisyon (5 dk metrik arşivi, 6 sembol), **[defter]** gerçek emir defteri derinliği (Binance bookDepth arşivi),
**[mum]** yalnız fiyat mumlarından türetilen yaklaşık gösterge. Tasfiye kaydı arşivde yok → tasfiye yalnız [mum]+[OI] vekiliyle.

**Literatür dayanağı (5 Ara aramaları):** emir akışı dengesizliği kısa vadeli getiriyi açıklar, ama etki saniye–dakika ölçeğinde ve uç değerlerde
içbükey (Cont–Kukanov–Stoikov; kripto mikroyapı çalışmaları); Osler (NY Fed SR125/SR150): stop emirleri yuvarlak/destek-direnç seviyelerinde
kümelenir, seviye kırılınca trend hızlanır ("price cascade"), kâr-al emirleri seviyede dönüş yaratır; Binance BTCUSDT tasfiye kademeleri
üzerine 2026 çalışması: hiçbir fiyat/kaldıraç/akış göstergesi tek tek kademeleri önceden tutarlı uyarmadı.
Beklenti: çoğu yöntem maliyet sonrası sıfır ya da negatif; kenar varsa saatlik ölçekte küçük.

## Ortak tanımlar
Evren: K-KRIPTO-1'in 20 perp sembolü, 1 s mumlar ([OI] yöntemleri 6 sembol). IS 2022-01 – 2024-12, OOS 2025-01 – 2026-11 (OOS hiçbir yöntem için
görülmedi). Olay: aşağıdaki koşulun sağlandığı mumun kapanışı; giriş sonraki mumun açılışı; ufuk H ∈ {4, 24} saat, çıkış H sonraki açılış.
Aynı sembolde aynı yöntemin olayları H içinde çakışmaz (ilkinden sonra H boyunca yeni olay yok). Net = yön × getiri − %0,16 (gidiş-dönüş) + fonlama
(gerçek). ATR = 14 mumluk; ort hacim = önceki 48 mum. Ana ölçüt: OOS'ta gün-kümeli t ile tek yönlü p (net > 0); BH %5 tüm yöntem × H üzerinde.
Aday: OOS BH geçer + IS'te de net > 0. Parametreler aşağıda TEK değer; tarama yok.

## Yöntemler (tek başına)
1. **Likidite süpürme / stop avı [mum]:** mumun dibi önceki 72 mumun dibinin altına iner ama kapanış o seviyenin üstündedir → long; tepe için ayna → short.
2. **Kırılım devamı [mum]:** kapanış önceki 72 mumun tepesinin üstünde → long (ayna short). (Osler: seviye kırılınca hızlanma.)
3. **Sahte kırılım [mum]:** kırılımdan sonraki 3 mum içinde kapanış seviyenin içine döner → o kapanışta ters yön.
4. **Kırılım sonrası yeniden test [mum]:** kırılımdan sonraki 12 mum içinde dip kırılım seviyesine değer ve kapanış seviyenin üstünde → kırılım yönü.
5. **Akış devamı [akış]:** son 4 mumun delta oranı Σ(2·alış − hacim)/Σhacim, sembolün önceki 30 gününün %95'lik diliminin üstünde → long (%5'lik altı → short).
6. **CVD uyumsuzluğu [akış]:** kapanış 24 mumluk yeni tepe ama son 24 mumun kümülatif deltası önceki 24 mumdakinden küçük → short; dip için ayna → long.
7. **Emilim [akış+mum]:** mum hacmi > 2 × ort, alıcı payı < 0,40, mum aralığı < 0,5 × ATR, kapanış mumun üst yarısında → long (satış emildi); ayna → short.
8. **Tükenme [mum+hacim]:** mum aralığı > 2,5 × ATR ve hacim > 3 × ort → mum yönünün tersi.
9. **Piyasa yapısı CHoCH [mum]:** 4 s mumlarda 5 mumluk fraktal salınımlar; son iki salınım tepesi ve dibi düşüyorken kapanış son salınım tepesinin
   üstüne çıkar → long (ayna short). (BOS = yön devamı, 2 numara ile örtüştüğü için ayrı test edilmez.)
10. **Adil değer boşluğu (FVG) yeniden testi [mum]:** düşük[i] > yüksek[i−2] (yükselen boşluk); sonraki 24 mum içinde fiyat yüksek[i−2]'ye geri döner
    → o mumun kapanışında long (ayna short).
11. **Emir bloğu [mum]:** 4 s'te aralığı > 2 × ATR olan yükselen itki mumu; ondan önceki son düşen mumun aralığına 30 mum içinde geri dönüş → long (ayna).
12. **VWAP sapması [akış ağırlıklı fiyat]:** UTC gün başından çapalı VWAP (saatlik tipik fiyat × hacim); (kapanış − VWAP) / ATR > 2 → short, < −2 → long.
13. **Hacim profili POC mıknatısı [mum+hacim]:** önceki 7 günün saatlik hacim profili (fiyat 50 kova), POC'a uzaklık > 3 × ATR → POC yönü.
14. **Tasfiye kademesi vekili [OI+mum]:** saatlik |getiri| > 3 × σ(30 g) ve aynı saatte OI düşüşü > %2 → hareketin tersi.
15. **Kaldıraç birikimi [OI+fonlama]:** 24 s getirisi > 0, OI 24 s > +%5 ve fonlama son 3 gün ortalaması sembolün %90'lık diliminin üstünde → short (ayna).
16. **Emir defteri dengesizliği [defter]:** BTC ve ETH; ±%1 içindeki alış ve satış derinliği farkı / toplam, önceki 30 günün %95'lik diliminin üstü → long
    (%5 altı → short); 1 s ve 4 s ufuk (veri bulunabilirse; yoksa "veri yok" yazılır).

## Ekonomik gerekçeli kombinasyonlar (5)
K1 süpürme + emilim aynı mumda (stoplar alındı, agresif satış emildi) → ters yön. K2 kırılım + akış aynı yönde (delta oranı > 0,1) + OI 24 s > 0 → devam.
K3 tasfiye vekili + fonlama kalabalık yönde (%80 dilim) → ters (kalabalık temizlendi). K4 CHoCH + CVD uyumsuzluğu aynı yönde (son 24 mum içinde) → dönüş.
K5 VWAP sapması + tükenme aynı 4 mum içinde → dönüş.

## Çıkış yöntemleri (ayrı, yalnız tanımlayıcı)
OOS'ta BH'yi geçen yöntem varsa: sabit H ile karşılaştırma olarak 2×ATR stop + 3×ATR hareketli stop, ve 1R'de yarı kâr alma + kalan hareketli stop.
Geçen yoksa çıkış yöntemleri test edilmez (zayıf girişi çıkışla kurtarma araması yapılmaz).

Gerçek işlem yok, harcama yok. Sonuç ne olursa olsun yazılır.

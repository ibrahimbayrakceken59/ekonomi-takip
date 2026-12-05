# K-LİSTE-1 — Yerel borsada yeni listelenen coinin küresel fiyata göre primi (ön kayıt, 5 Aralık 2026 ~23:40 TSİ; veri çekilmeden)

Tür: **tarama (keşif)**, aile büyüklüğü 6 (θ ∈ {%3, %5, %10} × aktarma süresi ∈ {30, 60} dk). Doğrulama iddiası yok; aday çıkarsa canlı sanal izleme ayrıca ön kaydedilir.
Neden şimdi: GPT/İbrahim (5 Ara 23:07) saatler–günler içinde sonuçlanan, tahmin gerektirmeyen fırsat istedi. Aynı gece kontrol edilen yapısal adaylar
(dolar/TL ve BIST 30 vadeli ile sentetik TL getirisi, ~%31–35 yıllık) mevduatın vergi sonrası getirisine (~%35) eşit çıktı → avantaj yok; halka arz (F13) Eylül'den
beri arz olmadığı için şu an geri bildirim üretmiyor; kripto fonlama taşıması K-KRIPTO-1'de negatif.
Önceki başarısızlıktan farkı: K-CAPRAZ-1 BtcTurk↔Binance'in **olağan** BTC/USDT fiyat farkını sınadı; burada yalnız **listeleme olayı** (ilk 24 saat) sınanıyor.

## Mekanizma
Yerel TRY havuzu küresel havuzdan ayrık (para yatırma/çekme zaman alır, yerli perakende yeni listelenen coine ilk saatlerde yığılır). Coin küresel borsada zaten
işlem görüyorsa yerel fiyat ilk saatlerde küresel fiyatın (USDT × USDT/TRY) üstüne çıkabilir. Karşı taraf: listeleme heyecanıyla piyasa emriyle alan yerli alıcı.
Neden kapanmayabilir: aktarma süresi ve ağ riski, coin başına küçük derinlik, iki borsada hesap ve bakiye gereği.

## Veri (data.binance.vision ve BtcTurk herkese açık graph-api; GitHub Actions)
- Evren: BtcTurk'te pay = TRY olan çiftler; ilk BtcTurk günlük mumu 2023-01-01 – 2026-11-15 arasında; aynı coinin Binance spot XXXUSDT çifti BtcTurk listelemesinden
  en az 1 gün önce işlem görüyor. Stabil coinler ve BTC/ETH hariç.
- t0 = BtcTurk'teki ilk hacimli 1 dk mum. Pencere t0 – t0+72 s, 1 dk. Küresel referans: Binance XXXUSDT 1 dk × BtcTurk USDTTRY 1 dk (aynı dakika).
- Prim p(t) = BtcTurk kapanış / (Binance kapanış × USDTTRY kapanış) − 1.

## Strateji (gerçekleştirilebilir, kötümser)
İlk 24 saatte p ≥ θ olan ilk dakika m: Binance'te alım = m dakikasının **yükseği** × 1,0005; coin BtcTurk'e aktarılır; satış = m + Δ dakikasında BtcTurk **düşüğü** × 0,9995
(Δ ∈ {30, 60}). Getiri TL cinsinden, satış anındaki USDTTRY düşüğüyle (USDT'ye geri dönüş). Maliyet: Binance taker %0,10, BtcTurk taker %0,12, ağ ücreti %0,10
(1.000 $'lık işlemde ~1 $), USDT/TRY dönüşüm makası %0,10 → toplam %0,42 + yukarıdaki kayma.
Ayrıca betimsel: p(+1 dk, +15 dk, +1 s, +4 s, +24 s, +72 s), ilk saatteki en yüksek p, coin başına ilk saat hacmi (TL).

## Aday ölçütü (yalnız betimsel kanıt; hepsi birlikte)
θ = %5, Δ = 60 dk için: olay sayısı ≥ 15; net ortalama ≥ %2; olayların ≥ %60'ı pozitif; 2023–24 ve 2025–26 yarılarının ikisinde de ortalama > 0;
medyan ilk saat hacmi ≥ 1 milyon TL (1.000 $'lık işlem defteri bozmayacak kadar). Aday çıkarsa: E-LİSTE-1 canlı sanal izleme (BtcTurk listeleme duyurusu → aynı kurallarla).
Aday çıkmazsa: yön kapanır, nedeni (prim yok / aktarma süresinde kayboluyor / derinlik yetersiz) raporlanır.

## Bilinen sınırlar
Para yatırma kanalının listeleme anında açık olduğu varsayılır (değilse fırsat yok sayılmalı; raporda belirtilir). Türkiye'de yerleşik kişinin küresel borsaya
erişimi ayrı konu (Binance TR / OKX TR gibi lisanslı alternatifler). Ağ yoğunluğunda aktarma 60 dk'yı aşabilir.

## Sonuç (6 Aralık 2026 ~01:45 TSİ; `docs/liste_rapor_2026_12.txt`, `scripts/kazanc/k_liste.py`) — **ADAY DEĞİL**
99 olay (Binance'te önceden işlem gören coinin BtcTurk TRY listelemesi; 29 listeleme küresel olarak da ilk kez olduğu için dışarıda). Prim medyanı: +1 dk %0,9,
+15 dk %0,2, +1 s %0,1, sonrası ≈ 0 (ortalamalar %1–2, uç olaylarla). İlk saat en yüksek prim medyanı %2,6; ilk saat hacmi medyanı 12 milyon TL (derinlik sorun değil).
Strateji θ %5, Δ 60 dk: n 37, net ortalama +%4,2, **medyan −%0,2, pozitif %49** (ölçüt ≥ %60), 2023–24 +%7,2 (n 21) / 2025–26 +%0,4 (n 16).
Okuma: prim gerçek ama dakikalar içinde kapanıyor; 60 dakikalık aktarma süresinden sonra olayların yarısı zararda. Ortalamayı birkaç uç olay taşıyor (GAL %207 —
olası token geçişi/veri sorunu; incelenmedi çünkü karar medyan ve isabetle veriliyor). 2025'ten beri avantaj fiilen yok. Yön kapanır; canlı izleme açılmaz.

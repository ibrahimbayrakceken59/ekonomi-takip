# GÜNCEL YÖN — 5–12 Aralık 2026 (bu bölüm aşağıdakilerin önüne geçer)

7 günlük sınırlı araştırma dönemi: **kısa geri bildirimli (saniye–gün), doğrudan para kazancına dönüşebilen piyasa mekanizmaları.**
- Kapsam: kripto, hisse, emtia, döviz, tahmin piyasaları; spot–vadeli, fonlama, likidite, piyasalar arası fiyat farkı, bilgi yayılımı,
  istatistiksel arbitraj ve ötesi. Dakika/saniye verisi dışlanmaz (yüksek çözünürlük HFT gerektirmez).
- Her fırsat için zorunlu kayıt: tespit anında **gerçekleştirilebilir fiyat** (gerçekleşmiş işlem ya da defter fiyatı; kapanış değil),
  maliyet (ücret, kayma, fonlama), sonradan gerçekleşen sonuç. Negatif sonuç kabul; nedeni somut deneyle gösterilir.
- Kişisel finans (mevduat karşılaştırma, aile halka arz katılımı, harcama optimizasyonu) bu dönemde ÖNCELİK DEĞİL; aşağıdaki Kanal Y
  listesi askıda. İbrahim'in kişisel finans verisi ön koşul değildir.
- Otonom tur kendini denetlemekle değil ekonomik dünyayı incelemekle meşgul olur: tur başına en az bir somut veri deneyi (veri çek →
  ölç → sonuç), denetim işleri tur süresinin küçük bir kısmı.
- Başlangıç: `docs/on_kayit_kisa_2026_12.md` (K-KISA-1: Polymarket 5/15 dk kripto pazarları ↔ Binance 1 sn; BTCTRY üçgeni;
  BTC vadeli → altcoin dakika yayılımı). Sonuçlar ve sıradaki adaylar `docs/kisa_sonuc_2026_12.md` içinde.
- Değişmezler aynen: kilit, sicil, LORD++, hakem, keşif/bekletme ayrımı, gerçek işlem ve harcama yok.

---

# Araştırma yönü — ekonomik değer önceliği (4 Aralık 2026; İbrahim/GPT yönlendirmesi üzerine)

Soru: mevcut bilgi, veri, araç ve yapay zekâ kapasitesiyle bugün ve gelecekte nasıl para kazanılır?
Bu dosya yön içindir; değişmezler (kilit, sicil, LORD++, hakem, korunan testler) aynen geçerlidir.

## Teşhis (depo kanıtıyla)
- Gerçekleşmiş kazanç: **0 TL**. Doğrulanmış ve gerçekleştirilebilir tek mekanizma F13 (halka arz eşit dağıtım; kişi başı yılda ~9–24 bin TL
  varsayımsal, R1b ile ~%11 aşağı). Kullanılıp kullanılmadığı sistemde kayıtlı değil.
- Sicildeki 4 "geçti"nin 4'ü insanla birlikte oturumlardan; 3 otonom turun çıktısı denetim (F24 iptali, F15 zayıflaması), yeni fırsat 0.
- **Çekingenliğin asıl kaynağı eşik değil, kanal:** doğrulama altyapısı (ön kayıt + LORD++ α ≈ 0,0009) yalnız "fiyat/getiri tahmini" iddiaları
  için kurulu. Tahmin gerektirmeyen fırsatların (tasarruf, vergi/teşvik, ödeme vadesi, eşleştirme) doğrulama yolu tanımlı olmadığı için
  sistem bunlara hiç yönelmedi: katalogda N grubu (tasarruf) 16 mekanizmanın 2'si, O grubu (eşleştirme) 12'nin 2'si denendi.
  D-halka-arz dersi ("yapısal kural kaynaklı avantajlara öncelik") otonom turlarda hiç uygulanmadı.
- **En büyük darboğaz yöntem değil, girdi:** İbrahim'in kendi para akışları (işletme türü, nakit bakiyesi düzeyi, yıllık alım kalemleri,
  çalışan sayısı, hane yetişkin sayısı) sistemde yok → TL değeri her seferinde "bilinmiyor" çıkıyor.

## İki doğrulama kanalı
| | Kanal T (tahmin) | Kanal Y (yapısal / hesap) |
|---|---|---|
| İddia türü | gelecek fiyat/getiri hakkında | bugün var olan fiyat farkı, kural, vergi/teşvik, vade, tarife |
| Kanıt | ön kayıt + sicil + LORD++ (değişmez) | resmî kaynak (mevzuat, tarife, banka/fon sayfası) + açık hesap + karşı örnek kontrolü |
| Kabul ölçütü | p ≤ α_i | kaynaklar tarihli bağlantıyla, hesap çalıştırılabilir betikle, varsayımlar ayrı; "gerçekleştirme adımları" ve "nerede yanlış olabilir" yazılı |
| Kanıtsız iddia | yasak | yasak: kaynaksız oran, kaynaksız kural yazılmaz |
Kanal Y bulgusu sicile yazılmaz (tahmin değil); `docs/firsatlar/` altına fırsat kartı olarak yazılır.

## Önümüzdeki dönemin oranları (otonom ve insanla birlikte oturumlar için)
1. **Kanal Y — tahmin gerektirmeyen fırsatlar (öncelik):** her fırsat kartı: mekanizma; neden var / neden kapanmıyor; karşı taraf;
   İbrahim'in verisiyle TL formülü (veri yoksa formül + hangi bilgi gerekli); gerçekleştirme adımları; risk; kaynaklar.
   Başlangıç listesi (sıra beklenen TL değerine göre, İbrahim verisi gelince yeniden sıralanır):
   a. Nakit getirisi vergi sonrası (mevduat / para piyasası fonu / repo / kısa vadeli DİBS; bireysel ve kurum stopaj farkları — `nakit_stopaj.py` mevcut).
   b. Faizsiz taksit ve ödeme vadesi farkı (yüksek faizde vadeli ödeme + nakdi getiride tutma; peşin iskonto ↔ örtük faiz karşılaştırması).
   c. İşveren teşvikleri ve vergi indirimleri (SGK prim teşvikleri, yatırım teşvik belgesi, nakdi sermaye artırımı indirimi vb.) — işletme bilgisi gerekli.
   d. F13'ün tam kullanımı: hanede uygun her yetişkin, aracı kurum maliyetleri, bloke fırsat maliyeti, R1b satış kuralı.
   e. Kamu ihaleleri (EKAP/OCDS açık veri): az teklif alan iş türleri/bölgeler — İbrahim'in sektörüyle eşleşiyorsa.
   f. Toplu alım / tedarikçi fiyat farkı, akaryakıt (A3: filo ölçeğinde ~6.000 TL/yıl), enerji tarifesi.
2. **Kanal T — yeni hipotez keşfi devam eder**, ama her otonom tur en az bir **yeni fırsat kartı ya da test edilebilir hipotez** üretir;
   yöntem/denetim işi yalnız eleştirmenin *kritik* bulgusu varsa ya da bir testi doğrudan engelliyorsa turun ana işi olur
   (önemli/küçük maddeler aynı turda kısa kapatılır ya da gerekçeyle ertelenir).
3. **Mevcut bulguların bilgi sınırı sonrası kontrolü** (F13/F17b/F18, Temmuz–Kasım 2026) ve gölge defterler: düşük maliyetli, sürer.

## Bilinçli olarak ertelenenler (beklenen değer düşük ya da ölçüm kendini amaçlaştırıyor)
- Yİ-ÜFE paneli (F24 ailesi): güç belirsiz, TL değeri 20–150 bin varsayımsal ve İbrahim'in alım hacmine bağlı → alım hacmi bilinmeden açılmaz.
- "Ekilmiş sinyal" sınavı: yararlı ama yine sistemi ölçüyor, para bulmuyor → Kanal Y ilk kartları çıktıktan sonra.
- Dakikalık/saniyelik veri: bireysel maliyet ve etkili örneklem nedeniyle gerçekleştirme olasılığı düşük → ertelendi.

## İlerleme ölçütü (olcum.py'ye yeni alan eklemeden, elle raporlanır)
Fırsat kartı sayısı; kaynaklı TL değeri olan kart sayısı; İbrahim'in uyguladığı kart sayısı; gerçekleşmiş TL (İbrahim bildirirse).

## İbrahim'in girdileri (4 Aralık 2026, aynen özet) ve sonucu
- Tek başına çalışıyor (çalışanı yok) → işveren SGK teşvikleri (1c'nin bu kısmı) kapsam dışı.
- Şu an ayrılabilecek nakit ~200.000 TL; gerekçeli fırsat için daha büyük tutar bulunabilir.
- Belirli bir alım kalemi yok → tedarik/toplu alım/akaryakıt (1f) ve Yİ-ÜFE paneli öncelik dışı.
- Halka arza katılabilecek yetişkin: **4**.
- ihalebul.com üzerinden ihaleye girebilir; doğrudan kazanç olmadığı için karar sistemde → tek kişilik işletmede yürütme kapasitesi belirsiz; 1e park edildi.
**Yeni sıra:** (1) F13'ün 4 yetişkinle kullanımı ve gerçekleşen sonuçların defterde tutulması; (2) 200 bin TL nakdin vergi sonrası en iyi aracı
ve halka arz talebinde teminat olarak kullanımı (aracı kurum koşulları kaynaklı doğrulanacak); (3) vadeli/faizsiz taksitli ödeme kartı (düzenli
harcama varsa); (4) Kanal T yeni hipotezler.
- F13 bilgi sınırı sonrası ön kontrol (depodaki `f13_arzlar.csv`, ilk işlem 2026-07-01 – 2026-09-17, n 19): R1 ort %26,3, medyan %15,5, zararlı
  %37, kişi başı toplam ~8,7 bin TL (R1, aynı kapanışta satış varsayımı; R1b ~%11 düşük). 2023–26 ortalamasının (%65) çok altında ama pozitif;
  küçük örneklem, doğrulayıcı test değil.

# Otonom araştırma döngüsü — kaynak kodu incelemesi ve uygulama (2 Aralık 2026)

## 1. Kaynak kodundan bulgular (yalnız makale değil, depolar klonlanıp okundu)
| Proje (lisans) | Döngü kod düzeyinde | Sonraki konu seçimi | Başarısızlık hafızası | Araştırmacı/eleştirmen ayrımı | Bağımsız test | Tekrar önleme |
|---|---|---|---|---|---|---|
| **RD-Agent** (MIT) `components/workflow/rd_loop.py` | propose → exp_gen → coding → running → feedback → record; `Trace.hist` (deney, geri bildirim) listesi | `scenarios/qlib/proposal/bandit.py`: doğrusal Thompson örneklemesi "faktör mü model mi" kolunu IC/IR/MDD vektörüyle seçer | Trace geçmişi ve SOTA her istemde metin olarak verilir; "SOTA'ya benzer faktör üretme" istemi | Geri bildirimi aynı dil modeli verir ("Replace Best Result") | **Yok sayılabilir düzeyde:** varsayılan yapılandırmada geri bildirim 2017+ "test" dönemi backtest'inden gelir ve her turda yeniden kullanılır → uyarlanmış aşırı uyum | Yeni faktörün SOTA ile korelasyonu ≥ 0,99 ise atılır (`factor_runner.deduplicate_new_factors`) |
| **SignalLab** (MIT) `src/siglab/lab/` | propose → validate → evaluate → persist; her üretilen aday (seçilmese de) arşive girer | Görev ve nesil bazlı niyet; bütçe ve durma kuralı (`budget.py`) | **`lesson.py`: mekanizma inancı ile gerçekleştirme inancı ayrı**; destekleyen/karşı kanıt ve açık soru | `proposer_critic.py`: ayrı sistem istemli eleştirmen yeniden keşfi, hipotez-ifade uyuşmazlığını, önemsizliği işaretler; işaretlenenler revize edilir | Ortam önceden dondurulur; ajan test kurallarını değiştiremez; tüm arama çok testli çıkarıma girer (9.656 → 11 sağ kalan) | `normalize_expression` ile nesiller arası tekrar engeli |
| **AI-Scientist** (özel lisans; kullanım kısıtları var → kod aktarılmaz) | fikir → yenilik denetimi → deney → yazım → hakem | Fikir arşivi + yansıma turları | Önceki fikirler istemde | Hakem topluluğu + meta-hakem | Yok (kendi deneyini kendi değerlendirir) | **Semantic Scholar ile literatür yenilik denetimi** |
| **AlphaAgent** / **QuantaAlpha** | LLM + düzenlileştirme / yörünge düzeyinde mutasyon-çaprazlama | — | Yörünge arşivi | Hipotez–ifade anlamsal tutarlılık denetimi | Bildirilen sonuçlar bağımsız değil | AST benzerliği (özgünlük), karmaşıklık sınırı |
| **alpha-mining** (MIT; Claude benzeri ajan, cron'la başlatılan 63 oturum, açık başarısızlık arşivi) | Oturum başında durum dosyalarını oku → üret → test → raporla → bilgi dosyalarını güncelle | "Önce ekonomik mekanizma" kuralı; satisfice (ilk geçerli adayda dur) | **Dosya tabanlı bilgi bankası:** `dead_zones/`, `patterns/`, `rules/` — yazarın ifadesiyle birikimin neredeyse tamamı bundan geldi; durumsuz ajan çok daha kötüydü | İnsan her gönderimi onayladı | Platformun kendi denetimi | Platform öz-korelasyon sınırı; "negasyon" yönü geç keşfedildi |
| **Qlib** (MIT) | Veri, model, backtest altyapısı | — | Kayıt (recorder) | — | Sabit train/valid/test | — |

Eleştirel literatür (Huang vd. TACL 2024 "When Can LLMs Actually Correct Their Own Mistakes?"): güvenilir dış geri bildirim olmadan öz-düzeltme
güvenilmez. Bizim dış geri bildirimimiz: dondurulmuş hakem + LORD++ + ileriye dönük canlı defterler (gerçek veri) + ayrı oturumdaki eleştirmen.

## 2. Bizde olan / eksik olan
Var: dondurulmuş hakem ve sicil (SignalLab ilkesi, RD-Agent'tan sıkı), LORD++, mekanizma kataloğu, canlı gölge defterler, zamanlanmış
oturumlar (Claude), veri işleri (Actions). Eksikti: (a) ders hafızası (mekanizma/gerçekleştirme ayrımı, kural), (b) yön denetimi
(yoğunlaşma, ölü bölge, veri kolaylığı yanlılığı), (c) özgünlük kontrolü, (d) ayrı eleştirmen, (e) oturum protokolü, (f) ölçüm.

## 3. Aktarılan yöntemler (kod kopyalanmadı; ilkeler kendi altyapımızda yeniden yazıldı)
- SignalLab `lesson.py` → `data/kazanc/dersler.jsonl` (8 ders; her birinde zorunlu "kural").
- alpha-mining `dead_zones/` + AGENTS.md → ölü bölge kuralları + `docs/ARASTIRMA_PROTOKOLU.md`.
- SignalLab eleştirmen + Huang vd. uyarısı → `docs/ELESTIRMEN_PROTOKOLU.md` (ayrı taze oturum; sonuç üretmez, sicile yazmaz).
- AlphaAgent/SignalLab tekrar önleme → `scripts/donmus/ozgunluk.py` + katalog mekanizma numarası.
- RD-Agent bandit fikri → şimdilik aktarılmadı: test sayımız (12 doğrulayıcı) bir bandit'i eğitmeye yetmez; yön seçimi yön denetimi + ders kuralları + beklenen değer gerekçesiyle yapılır.
- Bilinçli olarak aktarılmayan: RD-Agent'ın test dönemini geri bildirimde yeniden kullanması; AI-Scientist kodu (lisans).

## 4. Küçük ölçülebilir deneyler (bugün)
1. **Yön denetimi** (`scripts/donmus/yon_denetimi.py`) sicilden otomatik çıkardı: son 10 testin %70'i Türkiye (tüm geçmiş %59); alan yoğunlaşması
   HHI 0,21 → 0,42; son 10 testin %70'i sistemde zaten olan veriyle (veri kolaylığı yanlılığı); "finansal piyasa zamanlama" 9 denemede 0 geçti
   ama son 10 testin 2'si yine oradaydı (F20, F21); **en yüksek isabetli alan fiziksel ürün fiyatları (10'da 7) son 10 testte hiç yok.**
   İbrahim'in fark ettiği BIST yoğunlaşmasını sistem artık kendisi tespit ediyor; ayrıca insanın fark etmediği bir ihmali (fiziksel fiyatlar) gösterdi.
2. **Özgünlük kontrolü geriye dönük ölçüm:** metin benzerliği (≥0,35) bilinen 6 varyasyondan 3'ünü yakaladı, 34 varyasyon olmayandan 4'ünü yanlış
   işaretledi. Katalog mekanizma numarasıyla birleşince 5/6. Ders: sözcük benzerliği mekanizma tekrarını yakalamakta zayıf; yapılandırılmış
   mekanizma kimliği şart (protokole yazıldı).
3. **Ölçüm temeli** (`scripts/donmus/olcum.py`, data/kazanc/olcum.jsonl): 12 doğrulayıcı test, 4 geçen, 7 ülke, alan HHI 0,206, ölü bölgede son 10'da 2,
   8 ders, 0 otonom oturum. Otonom döngü bu temele göre ölçülecek.

## 5. Teknik gereksinimler
- **Mevcut koşullarla yapılabilen:** otonom döngü, İbrahim'in Claude planındaki zamanlanmış oturumlarla çalışır (ek API ücreti yok). Araştırmacı ve
  eleştirmen ayrı, taze oturumlardır; hafıza depo dosyalarıdır (alpha-mining'in başarılı olduğu yapı). Ağır veri GitHub Actions'ta.
- **Ek kaynak gerektiren:** dışarıdan ikinci bir model eleştirmeni (GPT API, ücretli; anahtar GitHub'a İbrahim tarafından eklenir); F12 D–F dil
  modeli kolu; sürekli çalışan ajan (gerekmiyor). Actions dakikaları özel depoda sınırlı olabilir; ağır işler sırayla.
- **Kısıt:** otomatik güvenlik denetimi bazı işlemleri (bazı veri kaynakları, yinelenen otonom görev oluşturma) insan onayına bağlıyor; bu doğru bir
  güvence ve döngünün içinde kalır.

## 6. AutoDiscovery (Allen AI) — kod incelemesi ve küçük deney (2 Aralık 2026)
Kod: `src/beliefs.py` dil modelinden deney öncesi ve sonrası çoklu inanç örnekleri alır → Beta dağılımı; `mcts_utils.get_self_value` inanç değişimi ≥ 0,2
(ve/veya KL ölçeği) ise "sürpriz" sayar; `mcts.py` UCB1 ve aşamalı genişletmeyle sürpriz üreten dallara daha çok deney ayırır; `deduplication.py` tekrarları ayıklar.
Depoda lisans dosyası yok → kod alınmadı, yöntem `scripts/donmus/surpriz.py` olarak yeniden yazıldı.
**Deney (dil modeli inancı yerine nesnel önsel: aynı alandaki önceki sonuçlar):** 41 sonuçlanmış kayıtta 11 "sürpriz". Ancak sürprizlerin neredeyse tamamı
bir alandaki ilk ya da ikinci deneme (önsel 0,5 → 0,25/0,75). **Bulgu:** nesnel taban-oran önseli zayıf; sürpriz ödülü fiilen "yenilik bonusu"na indirgeniyor.
AutoDiscovery'nin gücü bilgili önselden (modelin deney öncesi inancı) geliyor. Sonuç: protokole `on_inanc` / `on_etki` zorunluluğu eklendi; her testten
önce araştırmacının tahmini kaydedilir → gerçek sürpriz ve araştırmacının kalibrasyonu (Brier) ölçülür ("kendi hatasını tespit" ölçütü).
UCB1 sıralaması (girdi, karar değil): hiç denenmemiş katalog K (beklenti–gerçekleşme farkı) > tek denemeli alanlar (mevzuat, makro tahmin, tüketici talebi,
meta) > piyasa yapısı > çoklu varlık > fiziksel ürün fiyatları > zamanlama > hisse kesiti en son. Yön denetimiyle aynı sonuç: hisse kesitinden uzaklaş.
Fark: UCB keşfi, yön denetimi beklenen değeri (fiziksel fiyatlarda 10'da 7) öne çıkarıyor — ikisi birlikte okunur.

## 7. Literatür yenilik kontrolü (OpenAlex) — ölçüm
Aynı sorgu ("post-earnings announcement drift emerging"): serbest metin + atıf sıralaması → 10 sonucun ~1'i konuyla ilgili; başlık+özet filtresi
(ekonomi/finans alanı) → 10'da 7 ilgili. Ayrı modül kurulmadı; protokolde her doğrulayıcı test öncesi zorunlu adım (WebFetch ile).
Sandbox'tan doğrudan API erişimi kapalı (proxy), oturum araçlarıyla erişiliyor.

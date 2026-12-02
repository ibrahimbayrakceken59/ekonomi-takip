"""Mekanizma kataloğu ve durum sicili -> data/kazanc/mekanizma_katalogu.csv
Durumlar: test edilmedi | veri bulunamadı | erişim mümkün değil | maliyet nedeniyle uygulanamaz |
test edildi, desteklenmedi | istatistiksel güç yetersiz | bağımsız doğrulama bekliyor | ileriye dönük doğrulamayı geçti | kısmen test edildi"""
import csv

G = {  # grup: (avantaj kaynağı, neden hemen kapanmıyor, tipik veri, Türkiye'den erişim, risk)
 "A": ("Riskin karşılığı ya da davranışsal hatalı fiyatlama (kesit)", "Sınırlı arbitraj, açığa satış kısıtı, kurumsal sınırlar", "Hisse bazında fiyat + bilanço (KAP); hazır faktör getirisi: JKP", "JKP ücretsiz (CC BY-NC); BIST hisse geçmişi Yahoo (sınırlı); bilanço KAP", "Faktör çöküşleri, yüksek devir maliyeti"),
 "B": ("Bilginin fiyata yavaş yansıması", "Dikkat sınırlılığı, küçük şirketleri takip eden analist azlığı", "KAP bildirim zaman damgası + günlük fiyat", "KAP sitesi açık; toplu tarihsel erişim belirsiz", "Olay sayısı az, likidite"),
 "C": ("Kural ve zorunlulukların yarattığı mekanik alım-satım", "Zorunlu aktörler fiyattan bağımsız işlem yapar", "Endeks değişiklik duyuruları, halka arz tahsisleri, vade takvimleri", "Borsa İstanbul duyuruları açık; halkarz.com erişilebilir", "Etki çok bilinir hale gelince küçülür"),
 "D": ("Ekonomik bağı olan fiyatların geçici ayrışması", "Yakınsama riski ve sermaye kısıtı", "Eşzamanlı fiyatlar (hisse, ETF, vadeli, döviz)", "Yahoo, VİOP günlük bülten (erişim kesik)", "İlişki kırılması (Do–Faff: yakınsamayan çiftler)"),
 "E": ("Taşıma/vade primi ve kurumsal fiyat farkları", "Bilgi ve zahmet maliyeti; banka/ürün çeşitliliği", "Faiz, kur, mevduat ve fon getirileri", "EVDS açık; TEFAS API değişmiş (404)", "Kur ve kredi kuyruğu; vergi değişiklikleri"),
 "F": ("Sigorta satıcısının primi (oynaklık primi)", "Kuyruk riski taşıma isteksizliği", "Opsiyon fiyatları, oynaklık endeksleri", "VİOP opsiyon geçmişi açık değil; Cboe strateji endeksleri sayfası açık", "Tek olayda büyük kayıp, teminat çağrısı"),
 "G": ("Kaldıraç talebi ve piyasa parçalanması", "Platform/karşı taraf riski, transfer kısıtları", "Borsa API'leri (fonlama oranı, açık pozisyon)", "Çoğu borsa API'si açık; Türkiye düzenlemesi kısıtlayıcı", "Platform iflası, kaldıraç tasfiyesi, vergi"),
 "H": ("Rejime göre değişen risk primleri", "Rejimler gerçek zamanda geç tanınır", "Makro seriler (gerçek zamanlı sürüm)", "EVDS, FRED/ALFRED (zaman aşımı yaşandı)", "Az rejim gözlemi, aşırı uyum"),
 "I": ("Fiyatlanmamış üretim/ticaret bilgisi", "Veri birleştirme maliyeti, dil engeli", "Liman, ihracat, şirket aylık gelirleri", "PortWatch kısmen açık; Tayvan/Kore resmi verisi açık", "Bilgi zaten fiyatlanmış olabilir"),
 "J": ("Talebin resmi veriden önce görülmesi", "Alternatif veri toplama maliyeti", "İlan, arama, tüketim, uydu", "Indeed, EPİAŞ açık; uydu verisi ağır", "Sinyal bozulması (Google Flu, EPİAŞ örneği)"),
 "K": ("Beklenti ile gerçekleşme farkı", "Beklenti verisinin pahalı olması", "Anket beklentileri, COT, tahmin piyasaları", "CFTC COT açık; Polymarket açık", "Kalabalıklaşma"),
 "L": ("İkinci el/perakende fiyat ayrışması", "Arama maliyeti, parçalı piyasalar", "Gerçekleşmiş satış verisi (Reverb, PriceCharting)", "Reverb, PriceCharting açık", "Envanter riski, insan zamanı"),
 "M": ("Önceden ilan edilen fiyat değişimleri", "Duyurunun dikkat çekmemesi", "Resmî Gazete, tarifeler", "Resmî Gazete taraması yapıldı", "Türkiye RG çalışması olumsuz"),
 "N": ("Tasarruf (fiyat tahmini gerekmeden ya da kısa pencereli)", "Bireyin zaman ve dikkat maliyeti", "Pompa, e-ticaret, banka ücret tarifeleri", "Opet arşivi, e-ticaret sepeti açık", "Küçük mutlak tutarlar"),
 "O": ("Eşleştirme ve koordinasyon hizmeti", "Arama maliyeti, güven", "Kamu alımları, ticaret verisi", "EKAP/OCDS kısmen açık", "Müşteri edinme (Gumroad deneyi olumsuz)"),
}

M = [  # (no, grup, mekanizma, durum, en ucuz yanlışlama testi / not, önceki ilişki)
 (1,"A","Değer faktörü","kısmen test edildi","JKP TR 'value' teması: keşif +%0,69, doğrulama +%0,46, son −%0,15 aylık (H10a içinde, tek başına ölçüt yok)","F10"),
 (2,"A","Şirket büyüklüğü","kısmen test edildi","JKP TR 'size': +%0,53/+%0,35/+%1,15 aylık; mikro hisse likiditesi sorunu; ayrı ön kayıt adayı","F10; Atılgan raporu"),
 (3,"A","Kârlılık faktörü","kısmen test edildi","JKP TR 'profitability': −%0,34/+%0,18/−%0,02","F10"),
 (4,"A","Nakit akışı getirisi","kısmen test edildi","ocf_me H10b'de seçildi, doğrulamada t 1,6","F10 H10b"),
 (5,"A","Finansal kalite","kısmen test edildi","JKP 'quality' TR: −%0,50/+%0,24/−%0,06","F10"),
 (6,"A","Düşük borçluluk","kısmen test edildi","JKP 'low_leverage' TR: −%0,26/+%0,03/+%0,04","F10"),
 (7,"A","Tahakkuk anomalileri","kısmen test edildi","JKP 'accruals' TR: +%0,83/+%0,30/−%0,20 — sönümleniyor","F10"),
 (8,"A","Varlık büyümesi","kısmen test edildi","JKP 'investment' teması içinde","F10"),
 (9,"A","Sermaye yatırımı verimliliği","kısmen test edildi","JKP faktörleri arasında (capex_abn vb.)","F10"),
 (10,"A","Hisse geri alımları","kısmen test edildi","JKP net ihraç faktörleri; olay bazlı test KAP ister","F10"),
 (11,"A","Hisse sulandırılması","kısmen test edildi","JKP 'debt_issuance'/eqnetis temaları","F10"),
 (12,"A","Düşük beta","kısmen test edildi","JKP 'low_risk' TR: +%0,04/+%0,26/+%0,16","F10"),
 (13,"A","Düşük oynaklık","kısmen test edildi","JKP 'low_risk' teması","F10"),
 (14,"A","Sektör içi göreli değerleme","test edilmedi","Sektör nötr değer portföyü; hisse bazında veri gerekir","—"),
 (15,"A","Şirketin kendi tarihine göre değerleme","test edilmedi","Hisse bazında F/K geçmişi gerekir","—"),
 (16,"A","Faktörlerin birlikte kullanılması","test edildi, desteklenmedi","H10a: TR 13 tema bileşimi son dönemde t 1,2","F10 H10a"),
 (17,"A","Faktör çeşitlendirmesi (ülkeler arası)","bağımsız doğrulama bekliyor","EM bileşimi her dönemde pozitif (t 2,8/9,5/3,6) ama yılda ~%2 maliyet öncesi; TR yatırımcısı için uygulanabilir araç (yurtdışı faktör ETF) araştırılmalı","F10 rapor"),
 (18,"A","Şirketler arası göreli momentum","kısmen test edildi","JKP 'momentum' TR: −%0,33/+%0,08/+%0,79; Atılgan: 12-1 momentum ≈0","F10; D5 (endeks)"),
 (19,"B","Kâr sürprizi (SUE)","GEÇTİ (F18)","BIST hisse bazında üst üçte bir − evren %0,64/ay t 4,8; 11/11 yıl pozitif; canlı aylık liste","F17, F17b, F18"),
 (20,"B","Gelir sürprizi","test edilmedi","JKP saleq_su","—"),
 (21,"B","Faaliyet kârı değişimi","test edilmedi","JKP faktörleri","—"),
 (22,"B","Kâr marjı değişimi","test edilmedi","JKP faktörleri","—"),
 (23,"B","Nakit akışı sürprizi","test edilmedi","KAP","—"),
 (24,"B","Yönetimin beklenti değişimi","veri bulunamadı","TR'de düzenli rehberlik az","—"),
 (25,"B","Sipariş birikimi","test edilmedi","KAP özel durum açıklamaları (metin)","—"),
 (26,"B","Yeni sözleşmeler (KAP iş ilişkisi bildirimi)","test edilmedi","KAP olay çalışması; erişim zamanı damgası gerekir","—"),
 (27,"B","Temettü politikası değişimi","test edilmedi","KAP; JKP div12m_me (temettü verimi) H10c'de geçmedi","H10c"),
 (28,"B","Geri alım duyuruları","test edilmedi","KAP olay çalışması","—"),
 (29,"B","Borç yapılandırması","veri bulunamadı","Olay sayısı az","—"),
 (30,"B","Sermaye artırımı (bedelli/bedelsiz)","test edilmedi","BIST'e özgü bedelsiz duyuru etkisi; KAP","—"),
 (31,"B","Birleşmeler","test edilmedi","Olay sayısı az","—"),
 (32,"B","Bölünme/yeniden yapılanma","test edilmedi","Olay sayısı az","—"),
 (33,"B","Yönetici işlemleri","test edilmedi","KAP içeriden işlem bildirimleri","—"),
 (34,"B","Derecelendirme değişiklikleri","test edilmedi","Ülke notu değişimi: az olay","—"),
 (35,"B","Düzenleyici kararlar","test edilmedi","SPK bültenleri","—"),
 (36,"B","Analist tahmin revizyonları","erişim mümkün değil","Ücretli veri (I/B/E/S)","—"),
 (37,"C","Endekse eklenen şirketler","test edilmedi","BIST 30/100 dönem değişiklik duyuruları; olay sayısı yeterli olabilir","—"),
 (38,"C","Endeksten çıkarılanlar","test edilmedi","Aynı","—"),
 (39,"C","Endeks ağırlık yeniden dengelemesi","test edilmedi","MSCI TR yeniden dengeleme günleri","—"),
 (40,"C","ETF/fon mekanik alım-satımı","test edilmedi","TEFAS akışları (API değişti)","—"),
 (41,"C","Halka arz tahsis mekanizması","ileriye dönük doğrulama bekliyor (tarihsel doğrulayıcı testi geçti)","F13: 2023–26 n=135, R1 ort. %65, medyan %44, p 0,0005 (LORD++ 1. keşif); kişi başı yılda ~9–24 bin TL varsayımsal. F15: talep yoğunluğu getiriyi öngörüyor (Spearman 0,455, p 0,0002; 2. keşif); canlı gölge kayıt + bildirim aktif","F13, F15"),
 (42,"C","Halka arz satış kısıtının bitişi","istatistiksel güç yetersiz","F14: 93 olay, CAR(0,+20) −%2,1, p 0,157 (LORD α 0,0015); ileriye dönük izleme önerildi","F14"),
 (43,"C","Fonların dönem sonu pozisyonları","test edilmedi","Ay/çeyrek sonu; F5 ay dönümü olumsuzdu","F5"),
 (44,"C","Vergi kaynaklı satış","test edilmedi","TR'de hisse kazancı stopajı %0 → mekanizma zayıf","—"),
 (45,"C","Kurumsal likidite zorunlulukları","veri bulunamadı","—","—"),
 (46,"C","Hisse arzı değişimi","kısmen test edildi","JKP net ihraç faktörleri","F10"),
 (47,"C","Vadeli kontrat vade sonu","test edilmedi","VİOP vade günleri; günlük bülten erişimi kesildi","—"),
 (48,"C","Opsiyon vade sonu","erişim mümkün değil","VİOP opsiyon geçmişi açık değil","—"),
 (49,"C","Fon fiyatı ile NAV farkı","test edilmedi","TR'de borsa yatırım fonları az; TEFAS fiyatı NAV","—"),
 (50,"C","Benzer ürünlerin masraf farkları","test edilmedi","TEFAS yönetim ücretleri: kesin tasarruf hesabı","—"),
 (51,"D","Eşleştirilmiş hisse (pairs)","test edilmedi","Literatür: maliyet sonrası 2002 sonrası kârsız (Do–Faff)","—"),
 (52,"D","Eşbütünleşme","test edilmedi","Aynı","—"),
 (53,"D","Sektör-şirket ayrışması","test edilmedi","—","—"),
 (54,"D","Hisse-tahvil ilişkisi","test edilmedi","—","—"),
 (55,"D","Emtia-üretici şirket","test edilmedi","Brent→TUPRS, altın→KOZAL; ön kayıtlı adaylar","—"),
 (56,"D","Döviz-ihracatçı şirket","test edilmedi","USD/TRY şoku → ihracatçı göreli getiri","—"),
 (57,"D","Döviz-ithalatçı şirket","test edilmedi","Aynı","—"),
 (58,"D","Aynı şirketin farklı borsadaki fiyatı (ADR)","test edilmedi","TR ADR'leri az ve likit değil","—"),
 (59,"D","ETF-dayanak farkı","test edilmedi","—","—"),
 (60,"D","Ülkeler arası sektör endeksleri","test edilmedi","F3 (ABD→BIST) olumsuz","F3"),
 (61,"D","Vadeli-spot farkı","test edilmedi","VİOP USD/TRY vadeli = faiz farkı; arbitraj bankalara ait","—"),
 (62,"D","Vade yapısı","test edilmedi","—","—"),
 (63,"D","Takvim spreadleri","test edilmedi","—","—"),
 (64,"D","Üretici-tüketici fiyat gecikmesi","ileriye dönük doğrulamayı geçti" if False else "bağımsız doğrulama bekliyor","A3 (akaryakıt) 3 ülkede geçti; canlı pencere takipte","A3"),
 (65,"E","Faiz farkı taşıma getirisi (TL carry)","kısmen test edildi","F2/F4: TL mevduat dolar tutmayı yendi (2005–14); kuyruk riski 2018/2021","F2, F4"),
 (66,"E","Göreli reel faizler","test edilmedi","—","—"),
 (67,"E","Getiri eğrisi değişimi","test edilmedi","—","—"),
 (68,"E","Vadeye yaklaşma getirisi","test edilmedi","DİBS verisi EVDS","—"),
 (69,"E","Kredi risk primi","test edilmedi","Özel sektör tahvil fonları vs mevduat","—"),
 (70,"E","Emtia taşıma getirisi","test edilmedi","Yahoo yakın/uzak vadeli zor; ücretsiz kaynak araştırılmalı","—"),
 (71,"E","Emtia vadeli eğrisi","test edilmedi","Aynı","—"),
 (72,"E","Bankalar arası mevduat faiz farkı","test edilmedi","Fiyat tahmini gerektirmez; banka faiz tablosu toplama gerekir","—"),
 (73,"E","Para piyasası fonu vs mevduat","kısmen test edildi","Stopaj kaması 2015–Nis 2024 yılda 0,5–1,3 puan, Mayıs 2024 sonrası 0. Gerçek TEFAS getirileri: son 1 yılda aylık yenilenen mevduat net %44,1, medyan fon net %37,0 (≈70 bin TL/yıl/1M TL fark)","Nakit stopaj"),
 (74,"E","Tahvil vs mevduat vergi sonrası","test edilmedi","—","—"),
 (75,"E","Enflasyona endeksli ürünler (TÜFE'ye endeksli DİBS)","test edilmedi","EVDS","—"),
 (76,"E","Kur riskinden korunma maliyeti","test edilmedi","VİOP USD/TRY vadeli primleri","—"),
 (77,"E","Fon valör yapıları","test edilmedi","TEFAS","—"),
 (78,"E","Nakit yönetimi optimizasyonu","test edilmedi","72–77'nin birleşimi; kesin TL değer üretir","—"),
 (79,"F","Beklenen-gerçekleşen oynaklık farkı","erişim mümkün değil","TR opsiyon verisi yok; ABD için Cboe endeksleri","—"),
 (80,"F","Oynaklık risk primi","erişim mümkün değil","Aynı","—"),
 (81,"F","Opsiyon vade yapısı","erişim mümkün değil","—","—"),
 (82,"F","Opsiyon eğriliği","erişim mümkün değil","—","—"),
 (83,"F","Teminatlı opsiyon (BXM/PUT) tarihsel performansı","test edilmedi","Cboe endeks geçmişi; canlı/geriye hesap ayrı","—"),
 (84,"F","Olay öncesi/sonrası oynaklık","test edilmedi","—","—"),
 (85,"F","Krizde korelasyon artışı","test edilmedi","Risk yönetimi bulgusu","—"),
 (86,"F","Kuyruk koruma maliyeti","test edilmedi","—","—"),
 (87,"F","Oynaklık bazlı portföy düzenleme","test edildi, desteklenmedi","F1 sınırda (p 0,10); düşüşü azaltıyor (−%49 vs −%63) — risk azaltımı olarak ayrı raporlanmalı","F1"),
 (88,"F","Trend × oynaklık etkileşimi","test edildi, desteklenmedi","D1/D5 + F1","D1, D5, F1"),
 (89,"G","Kripto spot-vadeli farkı","test edilmedi","Borsa API'leri","—"),
 (90,"G","Sürekli vadeli fonlama oranı (taşıma)","test edilmedi","Bilinen getiri kaynağı; karşı taraf ve platform riski","—"),
 (91,"G","Borsalar arası fiyat farkı","maliyet nedeniyle uygulanamaz","Transfer süresi/maliyeti, TR düzenlemesi","—"),
 (92,"G","Likidite değişimleri","test edilmedi","—","—"),
 (93,"G","Açık pozisyon","test edilmedi","—","—"),
 (94,"G","Kriptolar arası göreli performans","test edilmedi","—","—"),
 (95,"G","Token kilit açılışları","test edilmedi","Önceden ilan edilen arz artışı: olay çalışması","—"),
 (96,"G","Zincir üstü hareketler","test edilmedi","—","—"),
 (97,"G","Stablecoin sapmaları","test edilmedi","—","—"),
 (98,"G","Tasfiye yoğunluğu","test edilmedi","—","—"),
 (99,"H","Büyüme rejimleri","test edildi, desteklenmedi","Makro skor (D-serisi) olumsuz; Ocak 2027 kilitli test bekliyor","Makro model"),
 (100,"H","Enflasyon rejimleri","test edildi, desteklenmedi","Aynı","Makro model"),
 (101,"H","Faiz döngüleri","test edildi, desteklenmedi","F7 (Fed öncesi) BIST'te olumsuz","F7"),
 (102,"H","Likidite döngüsü","test edildi, desteklenmedi","Makro model","Makro model"),
 (103,"H","Kredi genişlemesi","test edildi, desteklenmedi","Makro model","Makro model"),
 (104,"H","Riskten kaçış dönemleri","test edildi, desteklenmedi","F2 (VIX → USD) olumsuz","F2"),
 (105,"H","Emtia arz şokları","kısmen test edildi","A3 pompaya geçiş","A3"),
 (106,"H","Döviz krizleri","test edildi, desteklenmedi","F4 olumsuz","F4"),
 (107,"H","Yapısal kırılmalar","kısmen test edildi","E (elektrik) sinyalinin 2023 sonrası bozulması","E"),
 (108,"H","Faktörlerin rejim performansı","test edilmedi","JKP verisiyle yapılabilir","—"),
 (109,"H","Korelasyon değişimi","test edilmedi","—","—"),
 (110,"H","İşlem yapmama koşulları","test edilmedi","—","—"),
]
I_list = [(111,"Tayvan ihracat siparişleri → yarı iletken"),(112,"Tayvan aylık gelirleri → sonuçlar"),(113,"Kore ihracatı → teknoloji"),(114,"Liman trafiği → üretim/ticaret"),(115,"Konteyner maliyeti → ithalatçı marjı"),(116,"Gemi geçişleri → enerji"),(117,"Küresel stok → üretim"),(118,"Kapasite kullanımı → sanayi şirketleri"),(119,"ÜFE → TÜFE"),(120,"Enerji maliyeti → enerji yoğun sektörler"),(121,"Elektronik bileşen fiyatı → gelirler"),(122,"Hammadde → üretici göreli performans")]
J_list = [(123,"İş ilanları → sektör büyümesi"),(124,"İlan değişimi → şirket faaliyeti"),(125,"İnternet aramaları → satış"),(126,"Stok tükenmesi → talep"),(127,"Perakende fiyat → marj"),(128,"Satış süreleri → arz-talep"),(129,"Kamu alım talepleri → siparişler"),(130,"Elektrik tüketimi → sanayi"),(131,"Gece ışıkları → faaliyet"),(132,"Hava taşımacılığı → turizm"),(133,"Meteoroloji → tarım"),(134,"Kuraklık → tarım emtiası"),(135,"Baraj doluluk → enerji üretimi"),(136,"İnşaat izinleri → yapı malzemesi")]
K_list = [(137,"Beklenti-gerçekleşme farkı (veri sürprizi)"),(138,"Merkez bankası metin değişimi"),(139,"IMF/OECD revizyonları"),(140,"Şirket metin değişimi"),(141,"Haber yoğunluğu vs olay"),(142,"Haberlerin dil gecikmesi"),(143,"Ülkeler arası dikkat farkı"),(144,"Kurumsal pozisyonlar"),(145,"Açığa satış verisi"),(146,"COT pozisyonları"),(147,"Tahmin piyasaları"),(148,"Beklenti dağılımı")]
L_list = [(149,"İkinci el satış vs ilan fiyatı"),(150,"Satış hızı yüksek ürünler"),(151,"Düşük stok karşılama süresi"),(152,"Bölgesel fiyat farkı"),(153,"Müzayede vs perakende"),(154,"Tasfiye satışları"),(155,"Üretimi durdurulan ürünler"),(156,"Yedek parça kıtlığı"),(157,"Yenilenmiş ürün piyasası"),(158,"Paket vs parça değeri"),(159,"Sezon sonu"),(160,"Üretici-tüketici fiyat farkı"),(161,"Düşük yeniden satış maliyeti"),(162,"Kısa satış süreli koleksiyon")]
M_list = [(163,"İlan edilmiş gümrük vergileri"),(164,"Standart değişiklikleri"),(165,"Enerji tarifesi değişimleri"),(166,"Teşvik başlangıç/bitişi"),(167,"Piyasadan kaldırma tarihleri"),(168,"İthalat kotaları"),(169,"Mevsimsel ticaret düzenlemeleri"),(170,"Ulaşım tarifeleri"),(171,"Abonelik zamları"),(172,"Kamu ücret değişimleri")]
N_list = [(173,"Akaryakıt alım zamanlaması"),(174,"Elektronik alım zamanlaması"),(175,"Enerji tarifesi optimizasyonu"),(176,"Banka masrafları"),(177,"Döviz dönüşüm maliyeti"),(178,"Uluslararası transfer"),(179,"Abonelik toplam maliyeti"),(180,"Sigorta/finansal ürün karşılaştırma"),(181,"Taksit vs peşin gerçek maliyet"),(182,"Yasal hakların zamanında kullanımı"),(183,"Toplu vs tekil alım"),(184,"Toplam sahip olma maliyeti")]
O_list = [(185,"Alıcı-tedarikçi eşleştirme"),(186,"Karşılanmamış kurumsal ihtiyaç"),(187,"Atıl kapasite"),(188,"Bölgesel tedarikçi eksikliği"),(189,"Uzmanlık eksikliği"),(190,"Dil kaynaklı bilgi maliyeti"),(191,"Yerel düzenleme bilgisi"),(192,"Küçük sipariş toplulaştırma"),(193,"Lojistik koordinasyon"),(194,"Açık talebe göre hizmet"),(195,"Yüksek araştırma maliyetli niş"),(196,"Ticaret verisinden tedarik adayı")]
OZEL = {114: ("kısmen test edildi", "PortWatch WLD/bölge serileri toplanıyor; finansal ilişki testi yok", "kuresel.py"),
        119: ("kısmen test edildi", "A1/A2 akaryakıt geçişi (TR geçti)", "A1/A2"),
        130: ("test edildi, desteklenmedi", "E: 2023 sonrası RMSE oranı 1,4–1,5 (bozuldu)", "E"),
        123: ("test edilmedi", "Indeed endeksleri toplanıyor", "kuresel.py"),
        147: ("test edilmedi", "Polymarket verisi toplanıyor", "kuresel.py"),
        146: ("test edilmedi", "CFTC COT arşivi açık (sondada doğrulandı)", "—"),
        149: ("bağımsız doğrulama bekliyor", "Reverb kalibrasyonu ~1 Ocak 2027", "Reverb"),
        162: ("test edilmedi", "PriceCharting toplanıyor", "PriceCharting"),
        163: ("test edildi, desteklenmedi", "Türkiye Resmî Gazete taraması olumsuz (TR); küresel düzenlemeler test edilmedi", "RG"),
        173: ("bağımsız doğrulama bekliyor", "A3 3 ülkede geçti; net TL değeri: özel araç ~50 TL/yıl, filo/şantiye (2 haftada 5.000 L) ~6.000 TL/yıl; canlı pencere ileriye dönük kayıtta", "A3"),
        174: ("bağımsız doğrulama bekliyor", "D-TR ön kayıtlı, ~26 Ocak 2027", "D-TR"),
        160: ("kısmen test edildi", "İthalat fiyat karşılaştırması (ürün karışımı farkı açıkladı), modül donduruldu", "İthalat"),
        185: ("test edildi, desteklenmedi", "Gumroad/müşteri edinme deneyi olumsuz", "AI Venture"),
        194: ("test edildi, desteklenmedi", "Aynı", "AI Venture")}
for grp, liste in (("I", I_list), ("J", J_list), ("K", K_list), ("L", L_list), ("M", M_list), ("N", N_list), ("O", O_list)):
    for no, ad in liste:
        d, n, r = OZEL.get(no, ("test edilmedi", "", "—"))
        M.append((no, grp, ad, d, n, r))
YENI_VERI = {"Y1": "Hisse günlük OHLC + BIST fiyat adımı/limit kuralları", "Y2": "KAP bedelsiz duyuru zaman damgaları + hisse fiyatı",
 "Y3": "USD/TRY günlük + e-ticaret sepeti raf fiyatları", "Y4": "Banka alış/satış kotasyonları (saatlik, hafta sonu dahil)",
 "Y5": "Stopaj mevzuat tarihçesi + EVDS vadeye göre mevduat faizleri", "Y6": "Taksit koşulları + EVDS mevduat faizi",
 "Y7": "EPDK/BOTAŞ kademe tarifeleri + hane tüketim profili", "Y8": "JKP TR size teması + likidite eşiği", "Y9": "Banka gram altın kotasyonu + ons + USD/TRY",
 "Y10": "halkarz.com tahsis verisi (41 ile aynı)", "Y11": "Yurtdışı faktör ETF fiyatları + TR aracı kurum maliyetleri", "Y12": "JKP TR + kriz ayı takvimi"}
ILISKI = {"Y6": "varyasyon:181", "Y10": "varyasyon:41", "Y8": "alt_mekanizma:2", "Y11": "uygulama:17", "Y12": "alt_mekanizma:108", "Y3": "alt_mekanizma:174",
 "Y7": "alt_mekanizma:175", "Y5": "alt_mekanizma:74", "Y9": "alt_mekanizma:152", 13: "alt_mekanizma:12", 52: "alt_mekanizma:51", 38: "alt_mekanizma:37",
 80: "alt_mekanizma:79", 13: "alt_mekanizma:12", 20: "alt_mekanizma:19", 21: "alt_mekanizma:19", 22: "alt_mekanizma:19", 23: "alt_mekanizma:19",
 17: "uygulama:16", 46: "alt_mekanizma:11", 71: "alt_mekanizma:70", 63: "alt_mekanizma:62", 98: "alt_mekanizma:93", 124: "alt_mekanizma:123",
 194: "alt_mekanizma:185", 196: "alt_mekanizma:185", 173: "uygulama:64", 119: "alt_mekanizma:64", 157: "alt_mekanizma:149"}
YENI = [  # Claude'un bağımsız önerdikleri
 ("Y1","C","BIST fiyat limiti (±%10) sonrası devam/dönüş ve tavan serileri","test edilmedi","Hisse günlük veri; limit kurala bağlı mekanik etki","—"),
 ("Y2","B","Bedelsiz sermaye artırımı duyurusu → bireysel yatırımcı ilgisi (BIST'e özgü)","test edilmedi","KAP + fiyat; olay sayısı yüksek","—"),
 ("Y3","N","Elektronik/beyaz eşyada kur geçişi penceresi (A3'ün dayanıklı mala taşınması)","test edilmedi","USD/TRY ≥%5 sıçrama + raf fiyatı henüz değişmemiş → 2 hafta; e-ticaret sepeti yeterli uzunluğa gelince","A3"),
 ("Y4","N","Banka döviz/altın makasının saat ve hafta sonu farkı","test edilmedi","Hafta sonu makas genişliyor mu? Banka kotasyonu toplama gerekir; kesin tasarruf","—"),
 ("Y5","E","Mevduat stopajının vadeye göre farkı ve vade seçimi","test edilmedi","Mevzuat tablosu + EVDS faizleri; fiyat tahmini gerektirmez","—"),
 ("Y6","N","Faizsiz taksitin enflasyonda gerçek indirimi","test edilmedi","Taksit sayısı × aylık mevduat getirisi; kesin hesap","181"),
 ("Y7","N","Kademeli enerji tarifesi eşikleri (elektrik/doğalgaz kademe)","test edilmedi","EPDK tarife tabloları; hane tüketim profili","175"),
 ("Y8","A","JKP 'size' teması TR'de üç dönemde pozitif → likit küçük hisse uzun bacağı","test edilmedi","Ayrı ön kayıt; mikro hisseler hariç, maliyet ile","F10"),
 ("Y9","D","Ons altın × USD/TRY ile gram altın (banka/Kapalıçarşı) farkı","test edilmedi","Banka gram altın fiyatı geçmişi gerekir","—"),
 ("Y10","C","Halka arzda aile bireyleriyle çoklu katılım (yasal, kişi başı tahsis × kişi sayısı)","test edilmedi","41 ile aynı veri; ölçeklenme sınırı","41"),
 ("Y11","E","Gelişen piyasa faktör bileşimine TR'den erişim (yurtdışı ETF) maliyeti","test edilmedi","17'nin uygulanabilirlik testi","17"),
 ("Y12","H","Faktörlerin Türkiye kriz aylarındaki davranışı (risk azaltıcı faktör var mı)","test edilmedi","JKP TR + kriz ayları (2001, 2018, 2021)","F10"),
]
DIS = [  # dış kaynak taraması, 2 Aralık 2026 (GPT listesi) — kaynak not sütununda
 ("X1","B","Kâr açıklama dönemi primi (açıklama ayında getiri yüksek)","test edilmedi","Frazzini–Lamont; Barber vd. BIST'te açıklama pencereleri yasal; ilk_gorulme birikince firma bazında","Quantpedia","İlk görülme tarihleri + aylık fiyat"),
 ("X2","I","Sektör düzeyinde müşteri momentumu (girdi-çıktı bağları)","test edilmedi","Cohen–Frazzini (2008), Menzly–Ozbas; OECD ICIO 2025 (81 ülke × 50 sektör, ücretsiz) ile TR sektörlerinin yabancı müşteri sektörleri → BIST sektör endeksleri","AQR","ICIO 2025 + sektör ETF fiyatları + BIST sektör endeksleri"),
 ("X3","D","Petrol fiyatı → BIST gecikmesi (ithalatçı ülke)","test edildi, desteklenmedi","F21: eğim +0,053 (beklenen negatif), t 1,32; 2008–2026","Quantpedia/QuantConnect","FRED Brent + XU100 + USD/TRY"),
 ("X4","H","Ramazan etkisi (BIST 100)","test edildi, desteklenmedi","F20: fark −5,8 bp/gün, t −0,61 (2008–2026, örneklem dışı)","Quantpedia","XU100 günlük + Diyanet takvimi"),
 ("X5","B","Esas faaliyet kârı / satış / brüt kâr sürprizi vs net kâr sürprizi","test edildi, desteklenmedi (F22)","GPT VI; TRHOL örneği (faaliyet dışı kâr SUE 122). İş Yatırım MaliTablo diğer kalem kodları; F18'den ayrı ön kayıt","GPT/denetim","İş Yatırım MaliTablo (satış, brüt kâr, esas faaliyet kârı)"),
 ("X6","B","Kâr ve faaliyet nakit akışının birlikte iyileşmesi","kısmen test edildi (F22 keşif: teyit katkısı yok)","Tahakkuk + SUE etkileşimi; nakit akış kalemleri gerekli","GPT VI","İş Yatırım MaliTablo nakit akış tablosu"),
 ("X7","I","Kâr sürprizinin önceden tahmini (dış ticaret, ürün fiyatı → sektör kârı)","test edilmedi","GPT X; Kore/Tayvan ihracat, ürün fiyatları → BIST sektör SUE dağılımı","GPT X","TÜİK/Comtrade dış ticaret + F18 SUE"),
 ("X8","B","Anomali etkileşimi: SUE × küçük/az işlem gören/az takip edilen","test edilmedi","GPT VII; aynı örneklemde optimize edilmeden, ayrı ön kayıt","interactinganomalies (erişilemedi)/literatür","F18 verisi + hacim"),
]
with open("data/kazanc/mekanizma_katalogu.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["no", "grup", "mekanizma", "durum", "not_ve_en_ucuz_test", "onceki_deney", "avantaj_kaynagi", "neden_kapanmiyor", "gerekli_veri", "turkiyeden_erisim", "baslica_risk", "oneren", "iliski", "aciklama_duzeyi"])
    for no, g, ad, d, n, r in sorted(M, key=lambda x: x[0]):
        w.writerow([no, g, ad, d, n, r, *G[g], "GPT", ILISKI.get(no, "bağımsız"), "aile şablonu (avantaj/veri/erişim/risk sütunları); not sütunu kalem özel"])
    for no, g, ad, d, n, r in YENI:
        gg = list(G[g]); gg[2] = YENI_VERI[no]
        w.writerow([no, g, ad, d, n, r, *gg, "Claude", ILISKI.get(no, "bağımsız"), "veri sütunu kalem özel; diğerleri aile şablonu"])
    for no, g, ad, d, n, kaynak, veri in DIS:
        gg = list(G[g]); gg[2] = veri
        w.writerow([no, g, ad, d, n, "—", *gg, "dış kaynak: " + kaynak, {"X5": "alt_mekanizma:21", "X6": "alt_mekanizma:23", "X8": "alt_mekanizma:19", "X2": "alt_mekanizma:185"}.get(no, "bağımsız"), "veri sütunu kalem özel"])
from collections import Counter
c = Counter(x[3] for x in M) + Counter(x[3] for x in YENI) + Counter(x[3] for x in DIS)
print(len(M), len(YENI), dict(c))

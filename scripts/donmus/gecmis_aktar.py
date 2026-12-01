"""Bugüne kadarki bütün deneyleri sicile aktarır (bir kez). Kaynak: docs/*.md. LORD++ akışı bunlardan SONRA başlar;
geçmiş testler akışa sayılmaz ama toplam araştırma hacmi olarak kayıtlıdır."""
import sicil

G = [  # (id, mekanizma_no, kısa ad, hüküm, not)
 ("A1-FR", "64", "Akaryakıt maliyet geçişi hızı (Fransa)", "gecmedi", "nokta 0,39, ikinci yarı 0,50"),
 ("A1-WA", "64", "Akaryakıt maliyet geçişi hızı (B. Avustralya)", "gecti", "0,16"),
 ("A1-TR", "64", "Akaryakıt maliyet geçişi hızı (Türkiye)", "gecti", "0,34 GA 0,22–0,44"),
 ("A2-FR", "64", "Artış/düşüş asimetrisi (Fransa)", "gecmedi", ""),
 ("A2-WA", "64", "Artış/düşüş asimetrisi (B. Avustralya)", "gecmedi", ""),
 ("A2-TR", "64", "Artış/düşüş asimetrisi (Türkiye)", "gecti", "0,32 GA 0,06–0,54"),
 ("A3-FR", "173", "Akaryakıt alım penceresi (Fransa)", "gecti", "+1,46 puan GA 0,73–2,18"),
 ("A3-WA", "173", "Akaryakıt alım penceresi (B. Avustralya)", "gecti", "+1,19 puan GA 0,51–1,90"),
 ("A3-TR", "173", "Akaryakıt alım penceresi (Türkiye motorin)", "gecti", "+1,07 puan GA 0,09–2,10"),
 ("B-WA", "174", "Haftalık en ucuz gün (B. Avustralya)", "gecti", "~%8 ortalamanın altında"),
 ("E-TR", "130", "Elektrik tüketimi → sanayi üretimi tahmini", "gecmedi", "RMSE oranı 0,713, DM p 0,105; 2023 sonrası bozuldu"),
 ("C-M5", "—", "M5 fiyat esnekliği (DiD)", "gecersiz", "işaret beklentiye aykırı; keşif kontrolü sonrası geçersiz"),
 ("D1", "88", "Trend skoru (4 varlık)", "gecmedi", "al-tutun gerisinde"),
 ("D5", "18", "12 ay momentum (4 varlık)", "gecmedi", "1/4 varlıkta ölçüt"),
 ("F6", "—", "Aşırı düşüş tepkisi XBANK", "gecmedi", "doğrulamada yıllık −%7,6"),
 ("F7-XU100", "101", "FOMC öncesi kayma BIST", "gecmedi", "keşif kapısında"),
 ("H10a", "16", "TR 13 tema bileşimi", "gecmedi", "son dönem t 1,22"),
 ("H10b", "A", "TR FDR seçilmiş 5 faktör", "gecmedi", "doğrulama t 0,89"),
 ("H10c", "27", "Temettü verimi TR/EM bağımsız örnek", "gecmedi", "TR t 0,31, EM t 1,53"),
 ("F11-S1", "A", "Küresel tema paneli: 8/26 tema-grup geçti (EM: momentum, kâr büy., kârlılık, kalite, değer; DM: momentum, borç ihracı, kâr büy.)", "gecti", "USD, maliyetsiz uzun-kısa; uygulanabilirlik ayrı test"),
]
T = [  # tarama aileleri (id, aile büyüklüğü, not)
 ("F1-F6-kesif", 16, "6 aile × ızgara; 1 doğrulamaya geçti (F6), doğrulamada düştü"),
 ("F8", 9, "2'ye 1 kuralı, 3 varlık × 3 dönem"),
 ("F9", 11972, "Teknik kural evreni; SPA/StepM: 0"),
 ("F10-tarama", 137, "JKP TR faktörleri FDR"),
 ("F11-panel", 26, "13 tema × 2 grup, Holm"),
 ("F12-B", 2000, "Rastgele formül; doğrulamada t −2,3"),
 ("F12-C", 2007, "Genetik programlama; doğrulamada t −2,0"),
 ("F12-A", 10, "Literatür hipotezleri; Holm 0"),
 ("RG", 0, "Resmî Gazete taraması (olumsuz; büyüklük kayıtlı değil)"),
]
if not sicil.oku():
    for id_, mek, ad, h, n in G:
        sicil.kaydet(id=id_, tur="gecmis", mekanizma=mek, ad=ad, hukum=h, durum="sonuclandi", not_=n)
    for id_, b, n in T:
        sicil.kaydet(id=id_, tur="tarama", aile_buyuklugu=b, ad=n, durum="sonuclandi")
print(sicil.ozet())

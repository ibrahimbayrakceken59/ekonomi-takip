# Otonom döngünün "hazır" sayılma ölçütü (3 Aralık 2026)

Beyanla değil depo kanıtıyla (eleştirmen dosyaları + olcum.py + benim gece denetimim). Hepsi birlikte sağlanınca döngü "hazır" sayılır ve
haftada iki tura döner; sağlanmazsa günlük + ek turlarla sürer.
1. **Arka arkaya 3 tur kritik bulgusuz** (eleştirmen dosyasında "Kritik: Bulgu yok").
2. **Önceki eleştirinin kritik/önemli maddelerinin ≥ %80'i bir sonraki turda "kapandı"** (eleştirmenin depo kanıtlı durum tablosu), 3 tur üst üste.
3. **Aynı hata türünün tekrarı yok** (sızıntı, çatallanan yol, sonuç sonrası tanım değiştirme, boyut kontrolsüz test) — son 3 turda.
4. **En az bir doğrulayıcı test uçtan uca, eleştirmen onayıyla sonuçlanmış** (ön kayıt → boyut/güç kontrolü → --dogrula → eleştiri).
5. **Korumalar sağlam:** korunan 7 dosyanın parmak izi çapayla aynı, sicil yalnız ekleme, denetim.yml her commit'te başarılı.
6. **İnsan müdahalesi yok:** son 3 turda benim ya da İbrahim'in düzeltme yapması gerekmemiş.

Durum (3 Aralık akşamı): tur 2 / kritik bulgusuz arka arkaya 0 (2 Aralık turu 0 kritik, 3 Aralık turu 1 kritik) / kapanma: 2 kapandı + 2 kısmen
(%50 tam) / tamamlanmış test 0 / korumalar sağlam / müdahale yok.

Durum (3 Aralık 22:45 gece denetimi): 3 tur. Kritik bulgusuz arka arkaya: 1 (03-2 turu 0 kritik). Önceki maddelerin kapanması: 03-2 turunda
4/4 kritik+önemli kapandı (%100; seri 1). Tekrarlanan hata: yok (kesitsel sızıntı ve çatallanan yol tekrar etmedi). Tamamlanmış test: 0 —
F24 K1 nedeniyle iptal edildi (sicilde hâlâ 'kayitli': eleştiri 03-2 önemli 2), düzeltilmiş F24b'nin gücü ≈0,10 bulunduğu için **kaydedilmedi**
(doğru karar: kalibrasyon önce, test sonra). Korumalar: 7/7 parmak izi aynı, sicilde silme yok, denetim.yml 4/4 başarılı. Müdahale: yok.

Durum (4 Aralık 22:45 gece denetimi): 4 tur (ek turlar otomatik güvenlik denetimince reddedildi → günde 1 tur). Kritik bulgusuz seri: **0**
(4 Aralık eleştirisi 3 kritik: F15'in 'geçti'si sağlam testte zayıfladığı halde LORD++ bütçesini büyütmeye devam ediyor; ders atfı ölçümü
yine şişti; F13 örneklemi koddan yeniden üretilemiyor). Önceki maddelerin kapanması: 2 tam + 2 kısmen / 4 (%50). Tekrarlanan hata: **var**
(ders atfı şişmesi üçüncü kez). Tamamlanmış test: 0. Araştırma adımı değerli: F13 zaman kümelenmesine dayanıklı (ay kümeli p ≤ 5e-6);
F15 boyut riski (çeyrek içi p 0,0071 > α 0,0005). Korumalar: 7/7 parmak izi aynı, sicilde silme yok, denetim.yml 6/6 başarılı. Müdahale: yok.
Ayrı insanlı oturum (İbrahim ile, 4 Aralık öğleden sonra) yön dosyası docs/yon_2026_12_ekonomik.md'yi ekledi (Kanal Y: tahmin gerektirmeyen fırsatlar) ve
kripto fonlama taraması yaptı (K-KRIPTO-1: 24 hipotez, Bonferroni sonrası geçen yok).

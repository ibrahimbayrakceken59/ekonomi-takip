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

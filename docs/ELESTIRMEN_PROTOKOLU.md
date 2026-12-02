# Eleştirmen protokolü (sürüm 1)

Eleştirmen, araştırma oturumunu yapmamış, ayrı ve taze bir oturumdur. Sonuç üretmez, test çalıştırıp sicile yazmaz; yalnız denetler.
1. Son araştırma oturumu dosyasını ve o oturumun commit'lerini oku (`git log --since`, `git diff`).
2. Denetle ve her madde için kanıtla (dosya/satır/commit):
   - Ön kayıt ve sicil kaydı, sonuç verisine bakılmadan önce mi commit edildi? (zaman damgaları)
   - Sicilde silme/değiştirme, eşik gevşetme, sonuç sonrası tanımı değiştirme var mı?
   - Veri sızıntısı (gelecek bilgisi, sürüm/revizyon, hayatta kalma), maliyet, çoklu test, örneklem seçimi.
   - Yön gerekçesi yön denetimi uyarılarını ve ölü bölge kurallarını dikkate aldı mı?
   - Ders kaydı gerçekten bir kural içeriyor mu?
   - İddialar sayılarla uyuşuyor mu (raporu kodu yeniden çalıştırarak kontrol et, mümkünse)?
3. `docs/elestiri/YYYY-MM-DD.md` yaz: bulgular (kritik / önemli / küçük), her biri için önerilen düzeltme. Açık kritik maddeler bir sonraki
   araştırma oturumunun zorunlu girdisidir. Övgü yok; bulgu yoksa "bulgu yok" yaz.
4. Commit et; kritik bulgu varsa İbrahim'e tek satırlık mesaj gönder.

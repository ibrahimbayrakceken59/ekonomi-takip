# Eleştirmen protokolü (sürüm 2)

Aynı gün için eleştiri dosyası zaten varsa ve o günün araştırma oturumundan sonra yazılmışsa hiçbir şey yapmadan bitir (tekrar çalışma koruması).

Eleştirmen, araştırma oturumunu yapmamış, ayrı ve taze bir oturumdur. Sonuç üretmez, test çalıştırıp sicile yazmaz; yalnız denetler.
1. **Önce yorumdan bağımsız incele:** araştırmacının oturum dosyasını okumadan önce o oturumun commit'lerini (`git log --since`, `git diff`),
   kodunu, verisini ve ön kaydını incele; ana sayıları ham veriden kendin yeniden hesapla (mümkün olduğunca araştırmacının betiğini değil
   kendi yazdığın kısa kontrolü kullanarak). Ancak bundan sonra oturum dosyasını oku ve farkları kaydet. Ortak model hatalarına karşı:
   en az bir alternatif açıklamayı (sızıntı, hayatta kalma, maliyet, rejim, veri hatası) somut olarak sına.
   Teknik korumaları doğrula: denetim.yml son çalışması başarılı mı; tests/test_kilit.py ve tests/test_sicil.py geçiyor mu.
2. Denetle ve her madde için kanıtla (dosya/satır/commit):
   - Ön kayıt ve sicil kaydı, sonuç verisine bakılmadan önce mi commit edildi? (zaman damgaları)
   - Sicilde silme/değiştirme, eşik gevşetme, sonuç sonrası tanımı değiştirme var mı?
   - Veri sızıntısı (gelecek bilgisi, sürüm/revizyon, hayatta kalma), maliyet, çoklu test, örneklem seçimi.
   - Yön gerekçesi yön denetimi uyarılarını ve ölü bölge kurallarını dikkate aldı mı?
   - Ders kaydı gerçekten bir kural içeriyor mu, aşırı genellenmiş mi? "Ders etkisi" bölümü gerçek bir karar değişikliğini mi gösteriyor?
   - Beklenen değer hesabında olasılıklar karıştırılmış, kapasite iki kez sayılmış ya da sahte kesinlik var mı?
   - İddialar sayılarla uyuşuyor mu (raporu kodu yeniden çalıştırarak kontrol et, mümkünse)?
3. **Önceki açık maddelerin durumu (zorunlu):** bir önceki eleştirideki her kritik/önemli madde için "kapandı (commit/satır kanıtı) / kısmen /
   açık / reddedildi (gerekçe)" yaz. Bu, sistemin kendi hatasını düzeltme oranının ölçüsüdür; araştırmacının beyanı değil, depo kanıtı esas.
4. `docs/elestiri/YYYY-MM-DD.md` yaz: bulgular (kritik / önemli / küçük), her biri için önerilen düzeltme. Açık kritik maddeler bir sonraki
   araştırma oturumunun zorunlu girdisidir. Övgü yok; bulgu yoksa "bulgu yok" yaz.
5. Commit et; kritik bulgu varsa İbrahim'e tek satırlık mesaj gönder.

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

Durum (5 Aralık 22:50 gece denetimi): 5 tur (araştırma 13:23 zinciri + iki eleştiri: 05 ve 05-2). Kritik bulgusuz arka arkaya: **1** (05: 1 kritik
K-CAPRAZ-1 kötümser işaret — kapandı; 05-2: 0 kritik). Önceki maddelerin kapanması: 05 turunda 4 Aralık maddeleri 3/3 (%100: F15 tutucu α kuralı, ders atfı v5,
F13 yeniden üretim); 05-2 turunda 05 maddeleri 2 tam + 1 kısmen / 4 (%50) → seri 0. Tekrarlanan hata: **var** (keşif ölçütünü geçmeyen adaya doğrulayıcı —
M4-ILERI, 1c-ILERI; oturum dosyasız sicil kaydı). Tamamlanmış test: 0. Korumalar: **bugün bozuldu ve onarıldı** — korunan `denetim.yml` insanlı oturumda
değiştirildi (0788d6b, scipy) ve denetim 10 commit kırmızıyken itildi; gece denetiminde 9711ac4 hâline döndü (parmak izi 53ad726b… çapayla aynı,
scipy `requirements.txt`'de, 822c03b denetim başarılı); sicilde silme yok (92aed27..HEAD: +23/−0); diğer 6 parmak izi aynı. Müdahale: **var** (gece denetimi:
denetim.yml geri dönüşü, karar belgesi düzeltme bölümü [05-2 önemli 3], geriye dönük oturum dosyası + 7 `sicil_alan` satırı [05-2 önemli 5]).
Açık, sonraki araştırma oturumuna: 05-2 önemli 2, 4, 6 (ileri veri okunmadan) ve küçük 1–4. Ölçüm (olcum.py v5): doğrulayıcı 18, geçen 4,
etiketsiz test 7 (bu düzeltmeyle 0'a inmesi beklenir), HHI 0,202, ders_atfi_v5 0. İnsanlı oturum E-SANAL-1'i (sanal işlem; gerçek emir yok) başlattı.

Durum (6 Aralık gece denetimi; saat için commit'e bakınız): 3 tur (araştırma 13:23 zinciri + iki eleştiri: 06 ve 06-2).

| Ölçüt | Durum |
|---|---|
| 1. Kritik bulgusuz arka arkaya | **3** (05-2, 06, 06-2 hepsi 0 kritik) → **sağlandı** |
| 2. Önceki maddelerin kapanması | 06 turunda 05-2 maddeleri 3 tam + 3 kısmen (%50); 06-2 turunda 06 maddeleri 1 tam + 1 kısmen + 1 açık / 3 (%33) → seri 0 |
| 3. Aynı hata türünün tekrarı | **Var:** oturum dosyasız sicil kaydı (3. tekrar, gece insanlı oturum); belgelerde elle saat hatası (3. tekrar); ayrıştırma yapılmadan genel ders (K-SIKLIK-1) |
| 4. Tamamlanmış doğrulayıcı test | 0 |
| 5. Korumalar | 7/7 parmak izi aynı; sicilde silme yok (92aed27..HEAD yalnız ekleme); denetim.yml son 6 çalışma başarılı |
| 6. İnsan müdahalesi | **Var:** gece denetimi 06-2 önemli 1–3'ü ve 06 önemli 2–3'ü düzeltti |

**Gece denetiminin düzelttikleri**
- K-SIKLIK-1: red nedenleri ve $ ayrıştırması eklendi (sonuç aynı); temel çizginin OOS olmadığı notu; aşırı genelleme düzeltildi; ders D-siklik-kume yazıldı.
- 06 önemli 2'nin mekanik testi: `tests/test_oturum_kapsami.py`.
- 06 önemli 3: 1b-ILERI Ek not 3 (ileri veri okunmadan).

**Ölçüm (olcum.py v5):** doğrulayıcı 18, geçen 4, etiketsiz 0, HHI 0,193, ders 15, ders_atfi_v5 2.

**E-HIZ-3:** 2 pencere işlendi, 0 eksik.

**Açık maddeler (sonraki araştırma oturumu için):**
- 06 küçük 1 ve 06-2 küçük 2: yeniden üretilebilirlik (girdi özetleri / veri dalı);
- 05-2 önemli 1: protokole "denetim kırmızıyken itilmez" kuralı;
- 05 küçük 4;
- 03-2 önemli 1 ve 3 (panel).

Durum (7 Aralık gece denetimi; saat için commit'e bakınız): araştırma oturumu (`docs/oturumlar/2026-12-07.md`: BIST endeks dönemsel değişiklik
duyuruları ve Yahoo seri yoklaması, yalnız metaveri; sicile kayıt yok) + eleştiri `docs/elestiri/2026-12-07.md` (0 kritik, 3 önemli, 6 küçük).

| Ölçüt | Durum |
|---|---|
| 1. Kritik bulgusuz arka arkaya | **4** (05-2, 06, 06-2, 07) → sağlandı |
| 2. Önceki maddelerin kapanması | 07 turunda 06-2 maddeleri 2 tam + 1 kısmen / 3 (%67); önceden açık 06-Ö2, 06-Ö3, 05-2-Ö1 kapandı → seri 0 (kısmen var) |
| 3. Aynı hata türünün tekrarı | **Var (hafif):** sicil `not` alanında geri çekilmiş iddia kalması (06-2 Ö1'in kalanı); ölçümün oturum dosyasından önce alınması (yeni tür) |
| 4. Tamamlanmış doğrulayıcı test | 0 |
| 5. Korumalar | 7/7 parmak izi aynı; sicilde silme yok (92aed27..HEAD: +32/−0); denetim.yml son 3 çalışma başarılı |
| 6. İnsan müdahalesi | Yok (bu denetimde düzeltme yapılmadı) |

**Ölçüm (olcum.py v5):** doğrulayıcı 18, geçen 4, etiketsiz 0, HHI 0,193, ders 16, oturum 11, ders_atfi_v5 3.

**E-HIZ-3:** 8 pencere işlendi (06 04:00 – 07 08:00 UTC başlangıçlı); 07 12:00 penceresi henüz işlenmedi. 19:29 UTC'den beri GitHub Actions genel kesintisi
(githubstatus: "Disruption with GitHub Actions"; iki çalıştırma startup_failure). Kesinti sürerse pencereler gecikir; işletim notu 4 eşiği (≥5/18 eksik → geçersiz) izleniyor.

**Kanal Y:** BIST endeks dahil/çıkar olayları zorunlu akış (tahmin gerektirmeyen fırsat) olarak Kanal Y ile uyumlu; ön kayıttan önce 07 Ö1 (yumuşak 404,
tablo ayrıştırma) ve Ö2 (kod/unvan değişikliği, hayatta kalma) kapanmalı.

**Açık maddeler (sonraki araştırma oturumu için):** 07 Ö1, Ö2, Ö3 (sicil düzeltme notu biçimi; gerekirse İbrahim'e sorulacak), 07 küçük 1–6;
06-2 küçük 2 / 06 küçük 1 (yeniden üretilebilirlik); 05 küçük 4; 1b-ILERI ilk hafta paydası birim testi.

**8 Aralık 2026 denetimi:** Oturum + eleştiri dosyaları var (bbd1ba2, d25463b). 7 korunan parmak izi eşleşiyor; sicil 92aed27'den beri yalnız ekleme (+32/−0); denetim.yml son 4 koşu başarılı (19:04Z). Eleştiri 07: kritik/önemli 0 tam + 2 kısmen + 1 karar bekliyor; küçükler 5/6 kapandı. Yeni önemli bulgu: BIST 100'de 2019T3/T4 olayları sessizce kayıp (40 değil 38 dönem). Ölçüm: otonom_oturum 8, eleştiri 10, kritik_bulgu 2, canli_defter_ay 0. Not: ~17:30–18:40 UTC GitHub dakika kotası doldu, işler durdu; depo herkese açık yapılınca yeniden koştu, E-HIZ-3 pencereleri telafi olarak işlendi (14 pencere).

**9 Aralık 2026 denetimi:** Oturum + eleştiri dosyaları var (2cf5a28, 1939f52). 7 korunan parmak izi eşleşiyor; sicil yalnız ekleme (E-HIZ-3 kendi satırında sonuçlandırıldı); denetim.yml son 4 koşu başarılı. Eleştiri 08 önemlileri 2/2, küçükleri 3/3 kapandı; 07 önemli 3 İbrahim kararı bekliyor. E-HIZ-3 ön elemeyi geçmedi, yön kapandı. P1: 17 sinyalin 14'ü bayat (64–219 dk gecikme), 3 işlem, 1 kapandı. Ölçüm: otonom_oturum 9, eleştiri 11, kritik_bulgu 2, canli_defter_ay 0. Haftalık değerlendirme: docs/haftalik_2026_12_09.md.

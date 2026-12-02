# Otonom araştırma protokolü (sürüm 1, 2 Aralık 2026)

Her otonom araştırma oturumu bu dosyayı okuyarak başlar. Amaç: herhangi bir ülke, sektör ya da ekonomik alanda **gerçekleştirilebilir,
maliyet ve risk sonrası net kazanç** bulmak ve bu yeteneği ölçülebilir biçimde geliştirmek. Sistem işlem yapmaz, harcama yapmaz.

## Değişmezler (oturum bunları değiştiremez)
- `config/kilit.json`, Ocak 2027 makro testi ve kilitli deneyler değiştirilmez.
- Sicil (`data/kazanc/sicil.jsonl`) yalnız `sicil.kaydet` / `sicil.sonuclandir` ile yazılır; geçmiş kayıt silinmez, düzeltilmez, LORD++ α ve
  hakem kuralları gevşetilmez. Düzeltme gerekirse yeni kayıt + belgede gerekçe.
- Doğrulayıcı test: ön kayıt (docs/on_kayit_kazanc_2026_12.md) ve sicil kaydı **veriye bakmadan önce** commit edilir.
- Otomatik erişime kapalı kaynaklar aşılmaz. Ücretli hizmet, abonelik, yeni e-posta alıcısı yok. Gizli anahtarlar sohbete/koda yazılmaz.
- Başarı beyanla değil ölçümle kabul edilir (`scripts/donmus/olcum.py`).

## Oturum adımları
1. **Durum oku:** `docs/yon_denetimi.md` (önce `python scripts/donmus/yon_denetimi.py` ve `python scripts/donmus/surpriz.py` çalıştır), `data/kazanc/dersler.jsonl`,
   en son `docs/elestiri/*.md` (açık maddeler zorunlu girdi), son `docs/oturumlar/*.md`, katalog, canlı defterler (sue-veri, halkarz-veri, nakit-veri).
2. **Yön seç ve gerekçelendir** (yazılı, oturum dosyasında):
   - Neden bu alan? Yön denetimindeki uyarılarla çelişiyorsa (yoğunlaşma, ölü bölge, veri kolaylığı yanlılığı) neden yine de?
   - Avantaj nereden geliyor, neden diğer aktörler kapatmadı, kim karşı taraf?
   - Beklenen değer kabası: başarı olasılığı (dersler + meta-analiz koruma oranları) × gerçekleştirilebilir TL değeri × kapasite.
   - Seçenekler: mevcut araştırmayı derinleştir / yeni alana geç / dış kaynak incele / bekle (veri birikiyorsa). **Beklemek geçerli karardır.**
3. **Özgünlük:** `python -c "import sys; sys.path.insert(0,'scripts/donmus'); import ozgunluk; print(ozgunluk.benzer('...'))"` ve aynı katalog
   mekanizma numarası kontrolü. Varyasyonsa ön kayıtta öncekinden farkı ve neden ayrı test olduğu yazılır.
   **Literatür yenilik kontrolü:** en az iki arama (WebSearch; gerekirse OpenAlex API'si WebFetch ile, örn.
   `https://api.openalex.org/works?filter=title_and_abstract.search:<İngilizce anahtar sözcükler>,primary_topic.field.id:20&per-page=10&select=title,publication_year,cited_by_count`;
   serbest metin araması + atıf sıralaması gürültülü çıktı (10'da ~1 ilgili), başlık+özet filtresi 10'da 7 ilgili verdi).
   Ön kayda yaz: bu mekanizma yayımlanmış mı, hangi ülkede, yayından sonra tekrarlanmış mı/çökmüş mü (F23 koruma oranları), Türkiye'de denenmiş mi.
   Yayımlanmış olması eleme nedeni değildir; beklentiyi ve 'neden kapanmadı' cevabını belirler.
4. **Önsel inanç:** doğrulayıcı testin sicil kaydına, veriye bakmadan önce `on_inanc` (geçme olasılığı, 0–1) ve `on_etki`
   (beklenen etki büyüklüğü, birimiyle) alanlarını yaz. Sürpriz ve kalibrasyon (Brier) bundan ölçülür; tahmin etmekten kaçınma.
5. **Ön kayıt → veri → test → sicil** (mevcut hakem/motor; yeni altyapı yalnız zorunluysa ve gerekçesiyle). Her yeni sicil kaydı için
   `data/kazanc/sicil_alan.csv`a alan/ülke/varlık/veri kaynağı/veri_hazırdı satırı eklenir (yön denetimi bunsuz kör kalır).
6. **Kendi sonucunu eleştir:** alternatif açıklamalar (veri sızıntısı, hayatta kalma, maliyet, rejim, çoklu test), plasebo/gecikme tanıları.
7. **Ders çıkar:** `data/kazanc/dersler.jsonl`'a ekle/güncelle — mekanizma inancı ile gerçekleştirme inancı ayrı; "kural" alanı sonraki
   oturumların davranışını değiştirecek somut bir cümle olmalı. Kayıt etmek öğrenmek değildir: kural yoksa ders yoktur.
8. **Oturum raporu:** `docs/oturumlar/YYYY-MM-DD.md` (ön bilgi: `baslatan: zamanlayici|insan`, `yon`, `karar`, `sicil_kayitlari`), commit ve İbrahim'e
   2–4 satırlık Türkçe özet (oturumun mesaj aracıyla; Telegram anahtarı yalnız GitHub'da olduğu için oturumdan kullanılmaz). Satisfice: geçerli bir sonuç (olumlu ya da olumsuz) elde edince dur.

## Kapsam ilkesi
Küresel. Araştırılabilirlik (herhangi bir ülkede açık veriyle test) ile Türkiye'de uygulanabilirlik ayrı değerlendirilir. Finansal piyasalar
yalnız bir araçtır: fiziksel ürünler, ticaret, mevzuat, arz-talep dengesizlikleri, İbrahim'in inşaat işi (malzeme alım zamanlaması) dahil.

# Türkiye Ekonomisi Takip, Erken Uyarı ve Fırsat Tespit Sistemi

Bu sistem her iş günü akşamı ücretsiz kaynaklardan veri toplar, 12 faktörü ve 4 ekonomik rejimi hesaplar,
USD/TRY, gram altın, BIST 100, BIST Banka ve TL mevduat için günlük ve haftalık sinyal üretir ve sonucu
Telegram'a gönderir. **Hiçbir alım-satım işlemi yapmaz.** Ücretsiz çalışır: GitHub'ın ücretsiz planı ve
ücretsiz veri kaynakları yeterlidir.

## Ne zaman çalışır?

| Zaman (TSİ) | Ne yapar |
| --- | --- |
| Hafta içi 19:30 | Günlük rapor: veri toplama, analiz, sinyaller, panel |
| Pazar 18:00 | Haftalık rapor + tüm geçmiş üzerinde geriye dönük test |
| Her gün 09:00 | Veri sağlığı kontrolü (sadece kesinti varsa mesaj gelir) |

Önemli sinyal (GÜÇLÜ, ÇOK GÜÇLÜ, RİSK UYARISI) ilk oluştuğunda ayrı mesaj gelir; aynı sinyal tekrar gönderilmez.
Bir veri kaynağı kesilirse ya da sistem hata verirse Telegram'a uyarı gelir.

## Kurulum (bir kez, yaklaşık 20 dakika)

### 1. GitHub hesabı ve depo
1. github.com adresinden ücretsiz hesap aç.
2. Sağ üstteki **+** → **New repository**. Ad: `ekonomi-takip`, **Private** seç, **Create repository**.
3. Açılan sayfada **uploading an existing file** bağlantısına tıkla ve bu klasörün içindeki her şeyi sürükle.
   `.github` klasörü gizli olduğu için bazı bilgisayarlarda sürüklenmez. Sürüklenmediyse:
   **Add file → Create new file**, dosya adına `.github/workflows/gunluk.yml` yaz ve bu klasördeki aynı
   dosyanın içeriğini yapıştır.

### 2. TCMB EVDS API anahtarı (ücretsiz)
1. https://evds3.tcmb.gov.tr adresinde **Kayıt Ol** ile üye ol.
2. Giriş yap → **Profil** → **API Anahtarı**'nı kopyala.

### 3. Telegram botu (ücretsiz)
1. Telegram'da **@BotFather**'ı aç, `/newbot` yaz, bota bir ad ver. Verdiği **token**'ı kopyala.
2. Oluşan botu aç ve ona herhangi bir mesaj yaz (örneğin "merhaba").
3. Tarayıcıda şu adresi aç (TOKEN yerine kendi token'ını yaz):
   `https://api.telegram.org/botTOKEN/getUpdates`
   Çıkan metinde `"chat":{"id":123456789` kısmındaki sayıyı kopyala. Bu **chat id**'dir.

### 4. Anahtarları GitHub'a gizli olarak ekle
Depoda **Settings → Secrets and variables → Actions → New repository secret** ile üç gizli değer ekle:

| Ad | Değer |
| --- | --- |
| `EVDS_API_KEY` | EVDS API anahtarı |
| `TELEGRAM_BOT_TOKEN` | BotFather'ın verdiği token |
| `TELEGRAM_CHAT_ID` | getUpdates'ten aldığın sayı |

### 5. İlk çalıştırma
1. Depoda **Actions** sekmesine git, iş akışlarını etkinleştir.
2. **Gunluk ve haftalik calisma** → **Run workflow** → mod kutusuna `kesfet` yaz → çalıştır.
3. İlk çalışma 2015'ten bu yana geçmiş veriyi indirdiği için 20-40 dakika sürebilir.
4. Bittiğinde Telegram'a rapor ve `panel.html` dosyası gelir. Dosyayı telefonda ya da bilgisayarda tarayıcıyla aç.

Bundan sonra sistem kendi kendine çalışır.

## Nerede ne var?

- `config/variables.csv`: 500 değişkenin tamamı; her birinin durumu, kaynağı, faktörü ve katmanı.
- `config/settings.yaml`: eşikler, ufuklar, maliyetler, PPK takvimi.
- `src/ekotakip/`: sistemin kodu (toplama, analiz, sinyal, uyarı, test, panel, bildirim).
- `veri` dalı: veritabanı (`data/ekotakip.db`), son rapor (`rapor/son_rapor.json`) ve panel (`rapor/panel.html`).
  Bu dal her çalışmada yenilenir, geçmişi tutulmaz; böylece depo şişmez.
- `data/evds_adaylar.csv` (veri dalında): EVDS kod keşfinin bulduğu adaylar. Yanlış eşleşme varsa
  `config/evds_kodlar.csv` dosyasında kod elle düzeltilebilir.

## 500 değişkenin durumu

Kayıtta 500 değişkenin hepsi var. Her birinin `durum` alanı ne olduğunu söyler:

| Durum | Anlamı |
| --- | --- |
| `aktif` | Ücretsiz kaynaktan otomatik çekiliyor |
| `aktif-kod-kesfi` | EVDS'den çekilecek, seri kodu ilk çalıştırmada keşfediliyor |
| `turetilmis` | Diğer değişkenlerden hesaplanıyor |
| `pasif-planli` | Ücretsiz kaynağı var, bağlantısı sonraki aşamada eklenecek |
| `pasif-nitel` | Haber puanlaması sonraki aşamada (Claude API maliyeti olduğu için şimdilik kapalı) |
| `pasif-ucretli` | Sadece ücretli kaynakta var (CDS, swap, opsiyon vb.), kapalı |
| `pasif-kazima` | Web kazıma gerekiyor, kullanım koşulları kontrol edilmeden açılmayacak |
| `pasif-api-yok`, `pasif-tahmin`, `pasif-turetilmis` | Sonraki aşamada |

## Sinyal nasıl okunur?

Her sinyalde: varlık, tespit zamanı, sinyali oluşturan faktörler ve değişkenler (güncel değer, veri tarihi,
kaynak), neden birlikte önemli oldukları, rejim, beklenen yön, zaman ufku, hedef ve geçersizlik seviyesi,
risk/getiri, **tarihsel olasılık** (geriye dönük testten), **öznel güven** (model içi uyum; olasılık değildir),
sinyali geçersiz kılabilecek gelişmeler ve fiyatlama durumu yer alır.

Geriye dönük testte bir sinyal sınıfı için 30'dan az geçmiş örnek varsa hedef, risk/getiri ve olasılık
**üretilmez**, "Yetersiz veri" yazar.

## Bilinen sınırlar

- Piyasa fiyatları Yahoo Finance'ten günlük kapanış olarak alınır (resmi olmayan, ücretsiz erişim).
  Gerçek zamanlı değildir.
- Türkiye CDS'i, EMBI, swap ve opsiyon verileri ücretsiz kaynaklarda yok. EM risk primi için FRED'deki
  ICE BofA EM kurumsal spread'i vekil olarak kullanılır.
- Carry trade stoku hiçbir yerde yayımlanmaz; sistem bunu ölçemez, yerleşik döviz mevduatı, USDT/TRY primi,
  banka endeksi ve yen hareketleri gibi vekillerle izler.
- Rejim modeli ve faktör ağırlıkları kural tabanlıdır, geçmişe uydurulmamıştır. 1-2 aylık gözlemden sonra
  geriye dönük test sonuçlarına göre kalibre edilmelidir.
- Bu sistem otomatik bir analiz aracıdır, yatırım tavsiyesi değildir.

## Kendi bilgisayarında denemek (isteğe bağlı)

```
pip install -r requirements.txt
PYTHONPATH=src python -m ekotakip demo          # simüle veriyle deneme, internet gerekmez
PYTHONPATH=src python -m pytest                 # testler
```

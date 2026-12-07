# ATLAS — Küresel Ekonomik İstihbarat ve Operasyon Merkezi

ATLAS, ekonomi-takip deposunun kayıtlarını **salt okunur** gösteren kişisel bir komuta merkezidir. Araştırma motorları, P1/P2 ve ileri deneyler değiştirilmez. ATLAS yalnız okur; yönetim eylemleri sabit bir izin listesiyle sınırlıdır.

## Mimari

```
ekonomi-takip (main + veri dalları)
   │  atlas/veri/atlas_veri.py  (salt okunur dışa aktarım, GitHub Actions "ATLAS veri")
   ▼
atlas-veri dalı  ── veri/*.json (kaynak + zaman damgalı)  ── sim/ (simülasyon girdileri)
   │  sunucu tarafında GitHub API ile okunur (jeton tarayıcıya gitmez)
   ▼
Cloudflare Worker "atlas"  (atlas/worker)  ← Cloudflare Access (kimlik)  ← tarayıcı / telefon
   ├─ statik uygulama: atlas/web (React + TypeScript + MapLibre GL JS)
   ├─ /veri/*, /sim/*  : atlas-veri dalından, 5 dk önbellek
   ├─ /api/saglik      : GitHub Actions çalışma geçmişi (canlı)
   ├─ /api/oturum      : kimlik + CSRF belirteci + izinli eylemler
   ├─ /api/eylem       : izinli iş akışı tetikleme (POST, köken + CSRF + tek kullanımlık anahtar + 10 dk bekleme)
   └─ /api/denetim     : D1 denetim izi
```

### Bileşenler

| Bileşen | Kod | Kaynak |
|---|---|---|
| Harita | MapLibre GL JS (BSD-3) | Natural Earth (kamu malı) sınırları, il/eyalet, şehir ve liman verisi |
| Yazı tipi glifleri | — | Noto Sans (SIL OFL), protomaps/basemaps-assets |

Harici harita karosu kullanılmaz, bu yüzden kota ya da ücret yoktur.

### Simülasyon

`web/src/sim/motor.ts`, K-REJİM-1b `portfoy()` motorunun TypeScript eşleniğidir. Doğrulaması iki adımda yapılır:

1. `atlas/sim/motor_referans.py` (Python) 1b raporunun dört sayısını birebir üretir: 1.754 $, 623 $, 1.143 $ ve 714 $.
2. TypeScript motoru 9 senaryoda Python ile 10⁻⁹ toleransla aynı sonucu verir (`motor.test.ts`).

## Yerel çalıştırma

```bash
python atlas/veri/atlas_veri.py --github          # GH_TOKEN ortam değişkeni ile; veri dallarının fetch edilmiş olması gerekir
python atlas/sim/sim_veri_hazirla.py              # K-REJİM-1b girdileri gerekiyor (/tmp/rejim1b ...)
cd atlas/web && npm ci && npx vite build && npx vite preview   # http://localhost:4173
cd atlas/worker && npm ci --legacy-peer-deps && npx vitest run # sunucu güvenlik testleri
```

Yerel önizlemede sunucu katmanı yoktur. Kimlik ve yönetim eylemleri bu yüzden devre dışıdır ve arayüzde öyle görünür.

## Yayına alma (kullanıcının yapacakları)

Bu adımları yalnız hesap sahibi yapabilir. Anahtarları kimseyle (yapay zekâ dahil) paylaşmayın; yalnız GitHub'daki gizli değerler bölümüne ekleyin.

1. **Cloudflare hesabı** (ücretsiz): dash.cloudflare.com.
   - My Profile → API Tokens → "Edit Cloudflare Workers" şablonuyla jeton oluşturun ve izinlere *Account → D1 → Edit* ekleyin.
   - GitHub → depo → Settings → Secrets and variables → Actions bölümüne ekleyin:
     - `CLOUDFLARE_API_TOKEN`
     - `CLOUDFLARE_ACCOUNT_ID` (Cloudflare ana sayfasının sağ altında görünür)
2. **GitHub ince taneli jeton** (github.com/settings/personal-access-tokens):
   - Yalnız `ekonomi-takip` deposu.
   - İzinler: *Contents: Read*, *Actions: Read and write*.
   - GitHub gizli değeri olarak `ATLAS_GH_TOKEN` adıyla ekleyin.
3. GitHub gizli değeri `ATLAS_IZINLI_EPOSTA` olarak yönetim yetkisi verilecek e-posta adresinizi ekleyin.
4. Actions → **ATLAS yayin** → Run workflow.
   - Uygulama `https://atlas.<alt-alan-adınız>.workers.dev` adresine dağıtılır.
   - Kimlik henüz yapılandırılmadığı için bu adımda **her isteğe 503 döner** (kapalı).
5. **Cloudflare Access**: Workers & Pages → atlas → Settings → Domains & Routes → workers.dev satırında *Cloudflare Access*'i etkinleştirin. Kuralı yalnız kendi e-postanıza izin verecek biçimde yapın.
   - Zero Trust → Settings'ten *Team domain* değerini alın (ör. `ad.cloudflareaccess.com`).
   - Access uygulamasının *Application Audience (AUD) Tag* değerini alın.
   - İkisini `ATLAS_ACCESS_TEAM_DOMAIN` ve `ATLAS_ACCESS_AUD` gizli değerleri olarak ekleyin, ardından **ATLAS yayin**'ı yeniden çalıştırın.

**Maliyet:** Workers ücretsiz katmanı (günde 100.000 istek), D1 ücretsiz katmanı ve Access (50 kullanıcıya kadar) ile beklenen aylık maliyet 0 $'dır. Cloudflare, Zero Trust kaydında ödeme yöntemi isteyebilir; ücretsiz planda ücret alınmaz.

## Veri türleri

| Rozet | Anlamı |
|---|---|
| Gerçek gözlem | Dış dünyada ölçülmüş veri |
| Sanal | Kâğıt işlem |
| Tarihsel test | Geriye dönük simülasyon |
| Deneysel | Sicil ve deney kayıtları |
| Tahmin | IMF projeksiyonu, model çıktısı |
| Coğrafi referans | Natural Earth |

- Eksik veri boş ya da çizgili kutu olarak gösterilir, sıfır olarak gösterilmez.
- Bağlı olmayan katmanlar "bağlı değil" diye işaretlenir.
- E-HIZ-3 sonucu, ön kayıt gereği 72 saat dolmadan gösterilmez.

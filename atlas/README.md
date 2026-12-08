# ATLAS bekçisi

9 Aralık 2026'dan beri ATLAS yalnız **bağımsız kesinti bekçisidir**. Harita/küre arayüzü, Cloudflare Access girişi, veri dışa aktarımı ve
ticaret ağı kaldırıldı (kazanç üretmiyor, kazanç kararını değiştirmiyordu). Kod git geçmişinde ve `atlas-2`, `atlas-doku`, `atlas-veri` arşiv dallarında durur (artık güncellenmez).

- `worker/` — Cloudflare Worker, 30 dk'da bir (GitHub zamanlayıcısından bağımsız) otomasyonların son başarılı çalışmasını denetler;
  kesintide ikinci Telegram kanalına (YEDEK_TG_TOKEN / YEDEK_TG_CHAT, Cloudflare gizli değeri) ya da `atlas_bildir.yml` ile uyarır,
  güvenli olanları (v3, E-HIZ-3) bir kez yeniden tetikler. HTTP adresi yoktur.
- `.github/workflows/atlas_nabiz.yml` — bekçinin kendisini GitHub tarafından izler (D1 `_nabiz` satırı).
- `.github/workflows/atlas_yayin.yml` — test + dağıtım. Gerekli GitHub gizli değerleri: CLOUDFLARE_API_TOKEN, CLOUDFLARE_ACCOUNT_ID, ATLAS_GH_TOKEN.

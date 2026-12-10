// ATLAS bekçisi — Cloudflare Worker (yalnız zamanlayıcı; web arayüzü, Access ve veri uçları 9 Ara 2026'da kaldırıldı: kazanca katkısı yoktu).
// Görev: GitHub Actions'tan BAĞIMSIZ olarak 30 dk'da bir otomasyonların son başarılı çalışmasını denetler; kesintide Telegram (ikinci kanal)
// ya da GitHub bildirim iş akışıyla uyarır. GitHub jetonu yalnız sunucuda gizli değişkendir. HTTP isteklerine yanıt vermez (workers_dev kapalı).

export interface Env {
  DB: D1Database;
  GH_TOKEN?: string;              // gizli: ince taneli PAT (yalnız bu depo: contents:read, actions:read+write)
  GH_REPO?: string;               // ibrahimbayrakceken59/ekonomi-takip
  YEDEK_TG_TOKEN?: string;        // gizli (kullanıcı Cloudflare panelinde girer): yalnız bekçi için ayrı Telegram botu — ikinci kanal
  YEDEK_TG_CHAT?: string;         // o botun mesaj göndereceği sohbet kimliği
}

async function gh(env: Env, yol: string, init: RequestInit = {}, fetchFn: typeof fetch = fetch) {
  return fetchFn(`https://api.github.com/repos/${env.GH_REPO}${yol}`, { ...init, headers: { authorization: `Bearer ${env.GH_TOKEN}`, accept: "application/vnd.github+json", "user-agent": "atlas-worker", "x-github-api-version": "2022-11-28", ...(init.headers || {}) } });
}

// ------------------------------------------------------------------ BAĞIMSIZ KESİNTİ BEKÇİSİ
// Cloudflare Cron Triggers ile 30 dk'da bir çalışır; GitHub zamanlayıcısına bağlı DEĞİLDİR (7 Ara: GitHub cron'u ~11 saat hiç tetiklemedi,
// v3 ~20 saat durdu ve GitHub üzerinde çalışan bekçi de aynı zamanlayıcıya bağlı olduğu için bunu yakalayamazdı).
// Ölçütler: son başarılı çalışma > eşik VEYA veri dalının son yazılışı > eşik+1 saat → kesinti (ikisi bağımsız kaynaktır). Kesinti başına bir uyarı + bir otomatik
// yeniden tetikleme; 6 saatte bir hatırlatma; düzelince "düzeldi" mesajı. Durum D1'de (bekci tablosu) tutulur.
export const BEKCI_ESIK_SAAT = 5.5;          // v3 4 saatte bir (+yedek) çalışır; 5,5 saat başarısızlık = en az bir tam döngü kaçtı
const HATIRLAT_SAAT = 6;
// İzlenen otomasyonlar: eşik = çalışma aralığı + en az bir kaçırılmış döngü payı (saat). veriDali: iş akışının yazdığı veri dalı
// (başarılı görünüp veri yazmayan çalışmayı yakalar; eşik + 1 sa). tetikle: kesinti başına bir kez yeniden başlatılabilir mi
// (yalnız tekrar çalıştırılması güvenli olanlar: v3 aynı sinyali iki kez yazmaz; E-HIZ-3 aynı pencereyi iki kez işlemez).
// bitis: deneyin sona erdiği an; sonrasında izlenmez (E-HIZ-3 72 saatlik ön kayıtlı deney).
export interface Izlenen { dosya: string; ad: string; esik: number; tetikle: boolean; veriDali?: string; bitis?: string }
export const IZLENEN: Izlenen[] = [
  { dosya: "kripto_uyari.yml", ad: "v3 kripto sinyal motoru", esik: BEKCI_ESIK_SAAT, tetikle: true, veriDali: "kripto-uyari-veri" },     // 4 sa + yedek
  { dosya: "sanal_islem.yml", ad: "P1/P2 sanal motor", esik: BEKCI_ESIK_SAAT + 0.5, tetikle: false, veriDali: "sanal-islem-veri" },    // v3'ten sonra
  { dosya: "hiz3.yml", ad: "E-HIZ-3 sanal deney", esik: 6, tetikle: true, veriDali: "hiz3-veri", bitis: "2026-12-09T14:00:00Z" },     // 4 sa + v3 zinciri
  { dosya: "kuresel.yml", ad: "Küresel gözlem", esik: 28, tetikle: false, veriDali: "kuresel-veri" },                                     // günlük
  { dosya: "gunluk.yml", ad: "Günlük rapor ve veri sağlığı", esik: 28, tetikle: false },                                                 // günlük 09:00 + hafta içi
  { dosya: "firsat.yml", ad: "Fırsat radarı", esik: 30, tetikle: false },
  { dosya: "golge.yml", ad: "Gölge defter", esik: 30, tetikle: false },
  { dosya: "halkarz_golge.yml", ad: "Halka arz gölge kaydı", esik: 30, tetikle: false },
  { dosya: "reverb.yml", ad: "Reverb kalibrasyon", esik: 30, tetikle: false },
];

// Bildirim iki yoldan: (1) İKİNCİ KANAL — GitHub'dan bağımsız, doğrudan Telegram. Ayrı bir ATLAS botu; anahtarını kullanıcı
// Cloudflare panelinde Worker gizli değeri olarak kendisi girer (YEDEK_TG_TOKEN, YEDEK_TG_CHAT); ana sistemin bot anahtarı Cloudflare'e
// verilmez. (2) GitHub "ATLAS bekci bildirimi" iş akışı (workflow_dispatch). İkinci kanal kuruluysa önce o denenir: GitHub'ın 204 dönmesi
// mesajın gideceğini garanti etmez (7 Ara'da Actions kuyrukta bekledi). Biri başarısızsa diğeri denenir.
async function telegramYedek(env: Env, metin: string, fetchFn: typeof fetch) {
  if (!env.YEDEK_TG_TOKEN || !env.YEDEK_TG_CHAT) return false;
  try {
    const r = await fetchFn(`https://api.telegram.org/bot${env.YEDEK_TG_TOKEN}/sendMessage`, { method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ chat_id: env.YEDEK_TG_CHAT, text: "🛰 ATLAS bekçi (ikinci kanal)\n" + metin.slice(0, 3500), disable_web_page_preview: true }) });
    return r.ok;
  } catch { return false; }
}
async function githubBildir(env: Env, metin: string, fetchFn: typeof fetch) {
  try {
    const r = await gh(env, `/actions/workflows/atlas_bildir.yml/dispatches`, { method: "POST", headers: { "content-type": "application/json" },
      body: JSON.stringify({ ref: "main", inputs: { mesaj: metin.slice(0, 900) } }) }, fetchFn);
    return r.status === 204;
  } catch { return false; }
}
async function bildir(env: Env, metin: string, fetchFn: typeof fetch) {
  if (await telegramYedek(env, metin, fetchFn)) return true;
  return githubBildir(env, metin, fetchFn);
}

export async function bekci(env: Env, fetchFn: typeof fetch = fetch, simdi = new Date(), izlenen: Izlenen[] = IZLENEN): Promise<{ durum: Record<string, any>; mesajlar: string[]; gonderildi: boolean[] }> {
  await env.DB.prepare("CREATE TABLE IF NOT EXISTS bekci (anahtar TEXT PRIMARY KEY, kesinti_bas TEXT, son_uyari TEXT, tetiklendi INTEGER)").run();
  // nabız: bekçinin kendisinin çalıştığının kanıtı (GitHub'daki "ATLAS bekci nabzi" iş akışı bunu dışarıdan denetler)
  await env.DB.prepare("INSERT OR REPLACE INTO bekci (anahtar, kesinti_bas, son_uyari, tetiklendi) VALUES (?1, ?2, ?3, ?4)").bind("_nabiz", null, simdi.toISOString(), 0).run();
  const mesajlar: string[] = []; const durum: Record<string, any> = {}; const apiYok: string[] = [];
  for (const w of izlenen) {
    if (w.bitis && simdi.getTime() > Date.parse(w.bitis)) { durum[w.dosya] = { izlenmiyor: "deney bitti" }; continue; }
    let r: Response; try { r = await gh(env, `/actions/workflows/${w.dosya}/runs?per_page=20`, {}, fetchFn); } catch { r = new Response("", { status: 599 }); }
    let yas = Infinity, son = "yok", api = r.ok;
    if (r.ok) {
      const j: any = await r.json(); const b = (j.workflow_runs || []).find((x: any) => x.conclusion === "success");
      if (b) { yas = (simdi.getTime() - Date.parse(b.updated_at)) / 3.6e6; son = b.updated_at; }
    }
    let sinyalYas: number | null = null;   // (ad korunur) veri dalının son yazılış yaşı
    if (w.veriDali && api) {
      try { const v = await gh(env, `/branches/${w.veriDali}`, {}, fetchFn);
        if (v.ok) { const j: any = await v.json(); const t = Date.parse(j?.commit?.commit?.committer?.date || ""); if (Number.isFinite(t)) sinyalYas = (simdi.getTime() - t) / 3.6e6; } } catch { /* */ }
    }
    const kesinti = !api ? null : (yas > w.esik || (sinyalYas !== null && sinyalYas > w.esik + 1));
    const kayit: any = await env.DB.prepare("SELECT * FROM bekci WHERE anahtar = ?1").bind(w.dosya).first();
    durum[w.dosya] = { yas_saat: Number.isFinite(yas) ? +yas.toFixed(2) : null, son_basari: son, sinyal_yas_saat: sinyalYas === null ? null : +sinyalYas.toFixed(2), kesinti, api, esik: w.esik };
    if (kesinti === null) {   // GitHub API'ye ulaşılamıyor: tek mesajda toplanır, kesinti başına bir kez
      if (!kayit || kayit.kesinti_bas !== "api") { apiYok.push(w.ad);
        await env.DB.prepare("INSERT OR REPLACE INTO bekci (anahtar, kesinti_bas, son_uyari, tetiklendi) VALUES (?1, 'api', ?2, 0)").bind(w.dosya, simdi.toISOString()).run(); }
      continue;
    }
    if (kesinti) {
      const ilk = !kayit || !kayit.kesinti_bas || kayit.kesinti_bas === "api";
      const hatirlat = kayit?.son_uyari && (simdi.getTime() - Date.parse(kayit.son_uyari)) / 3.6e6 >= HATIRLAT_SAAT;
      let tetik = kayit?.tetiklendi ? 1 : 0;
      if (ilk && w.tetikle) {
        const d = await gh(env, `/actions/workflows/${w.dosya}/dispatches`, { method: "POST", body: JSON.stringify({ ref: "main" }), headers: { "content-type": "application/json" } }, fetchFn);
        tetik = d.status === 204 ? 1 : 0;
      }
      if (ilk || hatirlat) {
        mesajlar.push(`🚨 KESİNTİ: ${w.ad} — son başarılı çalışma ${Number.isFinite(yas) ? yas.toFixed(1) + " saat önce" : "yok"}`
          + (sinyalYas !== null ? `, veri dalı ${sinyalYas.toFixed(1)} saat önce yazıldı` : "") + `. Eşik ${w.esik} saat.`
          + (w.tetikle ? (ilk ? (tetik ? " Otomatik olarak bir kez yeniden tetiklendi." : " Otomatik yeniden tetikleme BAŞARISIZ.") : " Hâlâ düzelmedi.") : "")
          + " (Bağımsız bekçi: Cloudflare, GitHub zamanlayıcısından bağımsız.)");
        await env.DB.prepare("INSERT OR REPLACE INTO bekci (anahtar, kesinti_bas, son_uyari, tetiklendi) VALUES (?1, ?2, ?3, ?4)")
          .bind(w.dosya, ilk ? simdi.toISOString() : kayit.kesinti_bas, simdi.toISOString(), tetik).run();
      }
    } else if (kayit?.kesinti_bas && kayit.kesinti_bas !== "api") {
      const sure = (simdi.getTime() - Date.parse(kayit.kesinti_bas)) / 3.6e6;
      mesajlar.push(`✅ DÜZELDİ: ${w.ad} yeniden çalışıyor (son başarı ${yas.toFixed(1)} saat önce; uyarı ${sure.toFixed(1)} saat sürdü).`);
      await env.DB.prepare("DELETE FROM bekci WHERE anahtar = ?1").bind(w.dosya).run();
    } else if (kayit?.kesinti_bas === "api") await env.DB.prepare("DELETE FROM bekci WHERE anahtar = ?1").bind(w.dosya).run();
  }
  if (apiYok.length) mesajlar.unshift(`⚠️ ATLAS bekçisi: GitHub API'ye ulaşılamadı; ${apiYok.length} otomasyonun durumu bilinmiyor (${apiYok.join(", ")}). GitHub geri gelince kontrol sürer.`);
  // ikinci kanal ilk kez kurulduğunda tek seferlik doğrulama mesajı
  if (env.YEDEK_TG_TOKEN && env.YEDEK_TG_CHAT) {
    const y: any = await env.DB.prepare("SELECT * FROM bekci WHERE anahtar = ?1").bind("_yedek").first();
    if (!y && await telegramYedek(env, "✅ İkinci bildirim kanalı çalışıyor. Bu kanal GitHub'dan bağımsızdır; GitHub API ya da Actions çökerse uyarılar buradan gelir.", fetchFn))
      await env.DB.prepare("INSERT OR REPLACE INTO bekci (anahtar, kesinti_bas, son_uyari, tetiklendi) VALUES (?1, ?2, ?3, ?4)").bind("_yedek", null, simdi.toISOString(), 0).run();
  }
  const gonderildi: boolean[] = [];
  for (const m of mesajlar) gonderildi.push(await bildir(env, m, fetchFn));
  return { durum, mesajlar, gonderildi };
}


// ZAMANINDA v3 (10 Ara 2026, İbrahim onayı): GitHub zamanlayıcısı v3'ü saatlerce geç başlatıyordu; P1'de 17 sinyalin 14'ü "bayat" (>1 sa) diye
// reddedildi. 4 s mum kapanışından 7 dk sonra v3 buradan başlatılır. Kural, eşik, bayatlık sınırı ve sıklık değişmez; GitHub cron'u yedek kalır.
// v3 aynı sinyali iki kez yazmaz, bu yüzden çift başlatma zararsızdır.
export const V3_CRON = "7 */4 * * *";
export async function v3Baslat(env: Env, fetchFn: typeof fetch = fetch): Promise<number> {
  try {
    const d = await gh(env, "/actions/workflows/kripto_uyari.yml/dispatches", { method: "POST", body: JSON.stringify({ ref: "main" }), headers: { "content-type": "application/json" } }, fetchFn);
    return d.status;
  } catch { return 599; }
}

export default {
  fetch: async () => new Response("", { status: 404 }),
  scheduled: async (e: ScheduledEvent, env: Env, ctx: ExecutionContext) => {
    if (e.cron === V3_CRON) { ctx.waitUntil(v3Baslat(env).then(async (k) => { if (k !== 204) await bildir(env, `⚠️ Zamanında v3 başlatılamadı (HTTP ${k}). GitHub cron'u ve bekçi yedek olarak devrede.`, fetch); })); return; }
    ctx.waitUntil(bekci(env).then(() => undefined));
  },
};

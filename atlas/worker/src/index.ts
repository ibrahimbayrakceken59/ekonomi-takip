// ATLAS sunucu katmanı — Cloudflare Worker.
// Güvenlik ilkeleri: (1) Varsayılan kapalı: Access yapılandırılmamışsa her istek 503. (2) Her istekte Cloudflare Access JWT'si
// imza, aud, iss ve süre açısından doğrulanır (Access'in kenar korumasına ek savunma). (3) GitHub jetonu yalnız sunucuda gizli değişkendir;
// tarayıcıya, URL'ye ya da loga yazılmaz. (4) Yönetim eylemleri sabit izin listesindeki iş akışlarıyla sınırlı; serbest komut yok.
// (5) POST: köken denetimi + CSRF başlığı (kimliğe bağlı HMAC) + tek kullanımlık anahtar (D1 UNIQUE) + 10 dk bekleme; her deneme denetim izine yazılır.

export interface Env {
  ASSETS: { fetch: (r: Request) => Promise<Response> };
  DB: D1Database;
  GH_TOKEN?: string;              // gizli: ince taneli PAT (yalnız bu depo: contents:read, actions:read+write)
  CSRF_ANAHTAR?: string;          // gizli: rastgele uzun dize
  ACCESS_TEAM_DOMAIN?: string;    // ör. ibrahim.cloudflareaccess.com
  ACCESS_AUD?: string;            // Access uygulamasının AUD etiketi
  IZINLI_EPOSTA?: string;         // yönetim yetkisi olan e-postalar (virgülle)
  GH_REPO?: string;               // ibrahimbayrakceken59/ekonomi-takip
  VERI_DALI?: string;             // atlas-veri
  YEDEK_TG_TOKEN?: string;        // gizli (kullanıcı Cloudflare panelinde girer): yalnız ATLAS bekçisi için ayrı Telegram botu — ikinci kanal
  YEDEK_TG_CHAT?: string;         // o botun mesaj göndereceği sohbet kimliği
}

export const EYLEMLER: Record<string, { ad: string; is_akisi: string; aciklama: string }> = {
  v3_tetikle: { ad: "Kripto sinyal motoru (v3) — şimdi çalıştır", is_akisi: "kripto_uyari.yml", aciklama: "4 s mum sinyalleri; ardından P1/P2 sanal motoru tetiklenir" },
  hiz3_tetikle: { ad: "E-HIZ-3 pencere işleme", is_akisi: "hiz3.yml", aciklama: "bekleyen pencereleri işler; kural değişmez" },
  atlas_veri: { ad: "ATLAS verisini tazele", is_akisi: "atlas_veri.yml", aciklama: "salt okunur dışa aktarım" },
  kuresel: { ad: "Küresel veri toplama", is_akisi: "kuresel.yml", aciklama: "IMF/PortWatch/Indeed vb." },
  gunluk: { ad: "Türkiye günlük rapor", is_akisi: "gunluk.yml", aciklama: "erken uyarı sistemi (Telegram'a rapor gider)" },
  bekci: { ad: "Sistem bekçisi", is_akisi: "bekci.yml", aciklama: "günlük sağlık kontrolü" },
  firsat: { ad: "Fırsat radarı", is_akisi: "firsat.yml", aciklama: "günlük kontrol" },
};
const BEKLEME_SN = 600;

// ------------------------------------------------------------------ yardımcılar
const b64url = (s: string) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/").padEnd(Math.ceil(s.length / 4) * 4, "=")), (c) => c.charCodeAt(0));
const metin = (u: Uint8Array) => new TextDecoder().decode(u);
export const json = (v: unknown, durum = 200, ek: Record<string, string> = {}) =>
  new Response(JSON.stringify(v), { status: durum, headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...ek } });

let anahtarOnbellek: { zaman: number; anahtarlar: Record<string, CryptoKey> } | null = null;
export function _anahtarSifirla() { anahtarOnbellek = null; }

async function erisimAnahtarlari(team: string, fetchFn: typeof fetch): Promise<Record<string, CryptoKey>> {
  if (anahtarOnbellek && Date.now() - anahtarOnbellek.zaman < 3600_000) return anahtarOnbellek.anahtarlar;
  const r = await fetchFn(`https://${team}/cdn-cgi/access/certs`);
  if (!r.ok) throw new Error("Access sertifikaları alınamadı");
  const j: any = await r.json(); const out: Record<string, CryptoKey> = {};
  for (const k of j.keys || []) out[k.kid] = await crypto.subtle.importKey("jwk", k, { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" }, false, ["verify"]);
  anahtarOnbellek = { zaman: Date.now(), anahtarlar: out };
  return out;
}

export async function jwtDogrula(token: string, env: Env, fetchFn: typeof fetch = fetch, simdi = Date.now() / 1000): Promise<{ email: string } | null> {
  const p = token.split("."); if (p.length !== 3) return null;
  let bas: any, yuk: any;
  try { bas = JSON.parse(metin(b64url(p[0]))); yuk = JSON.parse(metin(b64url(p[1]))); } catch { return null; }
  if (bas.alg !== "RS256" || !bas.kid) return null;
  const anahtarlar = await erisimAnahtarlari(env.ACCESS_TEAM_DOMAIN!, fetchFn);
  const k = anahtarlar[bas.kid]; if (!k) return null;
  const ok = await crypto.subtle.verify("RSASSA-PKCS1-v1_5", k, b64url(p[2]), new TextEncoder().encode(p[0] + "." + p[1]));
  if (!ok) return null;
  const aud = Array.isArray(yuk.aud) ? yuk.aud : [yuk.aud];
  if (!aud.includes(env.ACCESS_AUD)) return null;
  if (yuk.iss !== `https://${env.ACCESS_TEAM_DOMAIN}`) return null;
  if (typeof yuk.exp !== "number" || yuk.exp < simdi) return null;
  if (typeof yuk.nbf === "number" && yuk.nbf > simdi + 60) return null;
  if (!yuk.email) return null;
  return { email: String(yuk.email).toLowerCase() };
}

async function hmac(anahtar: string, veri: string): Promise<string> {
  const k = await crypto.subtle.importKey("raw", new TextEncoder().encode(anahtar), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const s = new Uint8Array(await crypto.subtle.sign("HMAC", k, new TextEncoder().encode(veri)));
  return Array.from(s).map((b) => b.toString(16).padStart(2, "0")).join("");
}
export const csrfUret = (env: Env, email: string) => hmac(env.CSRF_ANAHTAR!, `csrf|${email}`);

function cerez(req: Request, ad: string): string | null {
  const c = req.headers.get("cookie") || ""; const m = c.match(new RegExp(`(?:^|;\\s*)${ad}=([^;]+)`)); return m ? m[1] : null;
}

const GUVENLIK = {
  "content-security-policy": "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; script-src 'self'; worker-src 'self' blob:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
  "x-frame-options": "DENY", "x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "strict-transport-security": "max-age=31536000",
  "permissions-policy": "geolocation=(), camera=(), microphone=()",
};
function sertlestir(r: Response): Response {
  const y = new Response(r.body, r); for (const [k, v] of Object.entries(GUVENLIK)) y.headers.set(k, v); return y;
}

async function gh(env: Env, yol: string, init: RequestInit = {}, fetchFn: typeof fetch = fetch) {
  return fetchFn(`https://api.github.com/repos/${env.GH_REPO}${yol}`, { ...init, headers: { authorization: `Bearer ${env.GH_TOKEN}`, accept: "application/vnd.github+json", "user-agent": "atlas-worker", "x-github-api-version": "2022-11-28", ...(init.headers || {}) } });
}

async function denetimYaz(env: Env, email: string, eylem: string, anahtar: string, sonuc: string, ayrinti = "") {
  await env.DB.prepare("INSERT INTO denetim (zaman, email, eylem, anahtar, sonuc, ayrinti) VALUES (?1, ?2, ?3, ?4, ?5, ?6)")
    .bind(new Date().toISOString(), email, eylem, anahtar, sonuc, ayrinti.slice(0, 500)).run();
}

// ------------------------------------------------------------------ sağlık (dışa aktarıcıdaki kuralın TS eşi)
function alan(x: string, lo: number, hi: number): Set<number> {
  const out = new Set<number>();
  for (let parca of x.split(",")) {
    let adim = 1; if (parca.includes("/")) { const [a, b] = parca.split("/"); parca = a; adim = Number(b); }
    let a: number, b: number;
    if (parca === "*") { a = lo; b = hi; } else if (parca.includes("-")) { [a, b] = parca.split("-").map(Number); } else { a = b = Number(parca); }
    for (let i = a; i <= b; i += adim) out.add(i);
  }
  return out;
}
export function cronSon(c: string, simdi: Date): Date | null {
  const [dk, sa, gun, ay, hg] = c.split(/\s+/);
  const D = alan(dk, 0, 59), S = alan(sa, 0, 23), G = alan(gun, 1, 31), A = alan(ay, 1, 12), H = new Set([...alan(hg, 0, 7)].map((x) => x % 7));
  const t = new Date(simdi); t.setUTCSeconds(0, 0);
  for (let i = 0; i < 60 * 24 * 9; i++) {
    const hgun = t.getUTCDay();
    const gunOk = gun === "*" || hg === "*" ? G.has(t.getUTCDate()) && H.has(hgun) : G.has(t.getUTCDate()) || H.has(hgun);
    if (D.has(t.getUTCMinutes()) && S.has(t.getUTCHours()) && A.has(t.getUTCMonth() + 1) && gunOk) return t;
    t.setTime(t.getTime() - 60_000);
  }
  return null;
}
export function saglikHesapla(w: any, simdi = new Date()) {
  const cal = w.calismalar; if (!cal) { w.saglik = "bilinmiyor"; w.saglik_neden = "çalışma geçmişi alınamadı"; return w; }
  const basarili = cal.filter((c: any) => c.sonuc === "success"); w.son_calisma = cal[0] || null; w.son_basarili = basarili[0] || null;
  if (w.son_basarili) w.son_basari_yas_saat = +((simdi.getTime() - Date.parse(w.son_basarili.guncelleme)) / 3.6e6).toFixed(2);
  w.calisiyor = !!(cal[0] && (cal[0].durum === "in_progress" || cal[0].durum === "queued"));
  if (!w.cron?.length) {
    w.saglik = "olay_tetikli"; w.saglik_neden = (w.tetik || []).includes("workflow_run") ? "başka iş akışından sonra tetiklenir" : "zamanlayıcı yok (elle/olay tetikli)";
    if (cal[0] && cal[0].sonuc && cal[0].sonuc !== "success") { w.saglik = "hata"; w.saglik_neden = `son çalışma: ${cal[0].sonuc}`; }
    return w;
  }
  const pay = new Date(simdi.getTime() - 75 * 60_000);
  const bek = w.cron.map((c: string) => cronSon(c, pay)).filter(Boolean).sort((a: Date, b: Date) => b.getTime() - a.getTime())[0] as Date | undefined;
  w.son_beklenen = bek ? bek.toISOString() : null;
  const sonra = bek ? cal.filter((c: any) => Date.parse(c.baslangic) >= bek.getTime() - 5 * 60_000) : [];
  if (!w.son_basarili) { w.saglik = "hata"; w.saglik_neden = "son 15 çalışmada başarı yok"; }
  else if (bek && !sonra.length) { w.saglik = "gecikmis"; w.saglik_neden = `${bek.toISOString().slice(5, 16).replace("T", " ")} UTC'de beklenen çalışma başlamadı; son başarı ${w.son_basari_yas_saat.toFixed(1)} saat önce`; }
  else if (sonra.length && sonra.every((c: any) => ["failure", "cancelled", "timed_out"].includes(c.sonuc))) { w.saglik = "hata"; w.saglik_neden = `beklenen çalışmadan sonraki çalışmalar başarısız (${sonra.map((c: any) => c.sonuc).join(", ")})`; }
  else if (sonra.length && !sonra.some((c: any) => c.sonuc === "success")) { w.saglik = "calisiyor"; w.saglik_neden = "beklenen çalışma sürüyor"; }
  else { w.saglik = "saglikli"; w.saglik_neden = "son beklenen çalışma başarılı"; }
  return w;
}

async function veriDalindan(env: Env, yol: string, ctx: ExecutionContext | undefined, fetchFn: typeof fetch, ttl = 300): Promise<Response> {
  const cache = (globalThis as any).caches?.default as Cache | undefined;
  const anahtar = new Request(`https://atlas-onbellek.invalid/${env.VERI_DALI}/${yol}`);
  if (cache) { const c = await cache.match(anahtar); if (c) return c; }
  const r = await gh(env, `/contents/${yol}?ref=${encodeURIComponent(env.VERI_DALI || "atlas-veri")}`, { headers: { accept: "application/vnd.github.raw" } }, fetchFn);
  if (!r.ok) return json({ hata: `veri dalından okunamadı (${r.status})` }, 502);
  const tur = yol.endsWith(".json") ? "application/json; charset=utf-8" : "application/octet-stream";
  const y = new Response(r.body, { headers: { "content-type": tur, "cache-control": `private, max-age=${ttl}` } });
  if (cache) { const kopya = y.clone(); const p = cache.put(anahtar, kopya); ctx ? ctx.waitUntil(p) : await p; }
  return y;
}

// ------------------------------------------------------------------ ana işleyici
export async function isle(req: Request, env: Env, ctx?: ExecutionContext, fetchFn: typeof fetch = fetch): Promise<Response> {
  if (!env.ACCESS_TEAM_DOMAIN || !env.ACCESS_AUD || !env.CSRF_ANAHTAR) return json({ hata: "Kimlik doğrulama yapılandırılmadı; erişim kapalı." }, 503);
  const token = req.headers.get("cf-access-jwt-assertion") || cerez(req, "CF_Authorization");
  const kim = token ? await jwtDogrula(token, env, fetchFn).catch(() => null) : null;
  if (!kim) return json({ hata: "Yetkisiz" }, 403);
  const izinli = (env.IZINLI_EPOSTA || "").toLowerCase().split(",").map((x) => x.trim()).filter(Boolean);
  const yetkili = izinli.includes(kim.email);
  const url = new URL(req.url);

  if (url.pathname === "/api/oturum" && req.method === "GET")
    return json({ email: kim.email, yetkili, csrf: await csrfUret(env, kim.email), eylemler: Object.entries(EYLEMLER).map(([id, e]) => ({ id, ...e })) });

  if (url.pathname === "/api/saglik" && req.method === "GET") {
    const temel = await veriDalindan(env, "veri/saglik.json", ctx, fetchFn, 120);
    if (!temel.ok) return temel;
    const S: any = await temel.json(); const simdi = new Date();
    await Promise.all(S.is_akislari.map(async (w: any) => {
      const r = await gh(env, `/actions/workflows/${w.dosya}/runs?per_page=15`, {}, fetchFn);
      if (!r.ok) { w.calismalar = null; w.hata = `GitHub API ${r.status}`; return; }
      const j: any = await r.json();
      w.calismalar = (j.workflow_runs || []).map((x: any) => ({ olay: x.event, durum: x.status, sonuc: x.conclusion, baslangic: x.created_at, guncelleme: x.updated_at, id: x.id }));
      saglikHesapla(w, simdi);
    }));
    S.gecmis_kaynak = { tur: "gercek", aciklama: "GitHub Actions API (canlı, sunucu)", zaman: simdi.toISOString() };
    return json(S);
  }

  if (url.pathname === "/api/denetim" && req.method === "GET") {
    if (!yetkili) return json({ hata: "Yetkisiz" }, 403);
    const r = await env.DB.prepare("SELECT id, zaman, email, eylem, sonuc, ayrinti FROM denetim ORDER BY id DESC LIMIT 50").all();
    return json({ kayitlar: r.results });
  }

  if (url.pathname === "/api/eylem") {
    if (req.method !== "POST") return json({ hata: "Yalnız POST" }, 405);
    const anahtar = req.headers.get("idempotency-key") || "";
    const kayit = (sonuc: string, eylem = "?", ayr = "") => denetimYaz(env, kim.email, eylem, anahtar || `yok-${crypto.randomUUID()}`, sonuc, ayr).catch(() => null);
    if (req.headers.get("origin") !== url.origin) { await kayit("ret: köken"); return json({ hata: "Köken uyuşmuyor" }, 403); }
    if (!yetkili) { await kayit("ret: yetkisiz"); return json({ hata: "Yönetim yetkiniz yok" }, 403); }
    if (req.headers.get("x-atlas-csrf") !== await csrfUret(env, kim.email)) { await kayit("ret: csrf"); return json({ hata: "CSRF belirteci geçersiz" }, 403); }
    if (!/^[0-9a-f-]{36}$/i.test(anahtar)) { await kayit("ret: anahtar biçimi"); return json({ hata: "Geçersiz tek kullanımlık anahtar" }, 400); }
    let govde: any; try { govde = await req.json(); } catch { return json({ hata: "Geçersiz gövde" }, 400); }
    const id = String(govde?.eylem || ""); const e = EYLEMLER[id];
    if (!e) { await kayit("ret: bilinmeyen eylem", id.slice(0, 40)); return json({ hata: "İzin listesinde olmayan eylem" }, 400); }
    // tek kullanımlık anahtar: UNIQUE kısıtı tekrarı reddeder
    try { await env.DB.prepare("INSERT INTO denetim (zaman, email, eylem, anahtar, sonuc, ayrinti) VALUES (?1, ?2, ?3, ?4, 'beklemede', '')").bind(new Date().toISOString(), kim.email, id, anahtar).run(); }
    catch { return json({ hata: "Bu istek zaten işlendi (tekrar gönderim)" }, 409); }
    const guncelle = (sonuc: string, ayr = "") => env.DB.prepare("UPDATE denetim SET sonuc = ?1, ayrinti = ?2 WHERE anahtar = ?3").bind(sonuc, ayr.slice(0, 500), anahtar).run();
    const son: any = await env.DB.prepare("SELECT zaman FROM denetim WHERE eylem = ?1 AND sonuc = 'tetiklendi' ORDER BY id DESC LIMIT 1").bind(id).first();
    if (son && Date.now() - Date.parse(son.zaman) < BEKLEME_SN * 1000) { await guncelle("ret: bekleme süresi"); return json({ hata: `Bu eylem ${Math.ceil((BEKLEME_SN * 1000 - (Date.now() - Date.parse(son.zaman))) / 60000)} dk içinde tekrar edilemez` }, 429); }
    const r = await gh(env, `/actions/workflows/${e.is_akisi}/dispatches`, { method: "POST", body: JSON.stringify({ ref: "main" }), headers: { "content-type": "application/json" } }, fetchFn);
    if (r.status === 204) { await guncelle("tetiklendi", e.is_akisi); return json({ tamam: true, eylem: id }); }
    await guncelle("hata: GitHub " + r.status); return json({ hata: `GitHub ${r.status}` }, 502);
  }

  if (url.pathname.startsWith("/api/")) return json({ hata: "Bulunamadı" }, 404);
  if (url.pathname.startsWith("/veri/") && /^\/veri\/[a-z_]+\.json$/.test(url.pathname)) return sertlestir(await veriDalindan(env, url.pathname.slice(1), ctx, fetchFn));
  if (url.pathname.startsWith("/sim/") && /^\/sim\/(meta\.json|sinyal\.bin|kapanis\.bin)$/.test(url.pathname)) return sertlestir(await veriDalindan(env, url.pathname.slice(1), ctx, fetchFn, 3600));
  return sertlestir(await env.ASSETS.fetch(req));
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
  { dosya: "atlas_veri.yml", ad: "ATLAS veri dışa aktarımı", esik: 8, tetikle: false, veriDali: "atlas-veri" },                          // 6 sa + zincir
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

export default {
  fetch: async (req: Request, env: Env, ctx: ExecutionContext) => sertlestir(await isle(req, env, ctx)),
  scheduled: async (_e: ScheduledEvent, env: Env, ctx: ExecutionContext) => { ctx.waitUntil(bekci(env).then(() => undefined)); },
};

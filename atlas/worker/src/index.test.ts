// Sunucu katmanı güvenlik testleri: gerçek RSA anahtarıyla imzalanmış Access belirteçleri, bellek içi D1 eşleniği, sahte GitHub.
import { describe, it, expect, beforeAll, beforeEach } from "vitest";
import { isle, jwtDogrula, csrfUret, cronSon, saglikHesapla, _anahtarSifirla, Env } from "./index";

const TEAM = "test.cloudflareaccess.com", AUD = "aud-123", EPOSTA = "ibrahim@ornek.com";
let ozel: CryptoKey, yabanciOzel: CryptoKey, jwk: any;
const b64 = (b: Uint8Array | string) => Buffer.from(typeof b === "string" ? b : b).toString("base64url");
async function imzala(yuk: any, anahtar = ozel, kid = "k1") {
  const bas = b64(JSON.stringify({ alg: "RS256", kid })), y = b64(JSON.stringify(yuk));
  const s = new Uint8Array(await crypto.subtle.sign("RSASSA-PKCS1-v1_5", anahtar, new TextEncoder().encode(bas + "." + y)));
  return `${bas}.${y}.${b64(s)}`;
}
const gecerli = (ek: any = {}) => ({ aud: [AUD], iss: `https://${TEAM}`, email: EPOSTA, exp: Math.floor(Date.now() / 1000) + 600, ...ek });

// bellek içi D1 (yalnız kullanılan sorgular)
function d1() {
  const satir: any[] = []; let id = 0;
  return {
    satir,
    prepare(sql: string) {
      let args: any[] = [];
      const st = {
        bind(...a: any[]) { args = a; return st; },
        async run() {
          if (sql.startsWith("INSERT")) {
            const [zaman, email, eylem, anahtar, s5, s6] = args;
            const sonuc = sql.includes("'beklemede'") ? "beklemede" : s5; const ayrinti = sql.includes("'beklemede'") ? "" : s6;
            if (satir.some((r) => r.anahtar === anahtar)) throw new Error("UNIQUE constraint failed");
            satir.push({ id: ++id, zaman, email, eylem, anahtar, sonuc, ayrinti });
          } else if (sql.startsWith("UPDATE")) { const r = satir.find((x) => x.anahtar === args[2]); if (r) { r.sonuc = args[0]; r.ayrinti = args[1]; } }
          return { success: true };
        },
        async first() { const r = satir.filter((x) => x.eylem === args[0] && x.sonuc === "tetiklendi").sort((a, b) => b.id - a.id)[0]; return r || null; },
        async all() { return { results: [...satir].reverse().slice(0, 50) }; },
      };
      return st;
    },
  };
}

let gh: { cagri: { url: string; init: any }[] } = { cagri: [] };
const sahteFetch: typeof fetch = (async (u: any, init?: any) => {
  const url = String(u);
  if (url === `https://${TEAM}/cdn-cgi/access/certs`) return new Response(JSON.stringify({ keys: [{ ...jwk, kid: "k1", alg: "RS256", use: "sig" }] }));
  gh.cagri.push({ url, init });
  if (url.includes("/dispatches")) return new Response(null, { status: 204 });
  if (url.includes("/contents/veri/")) return new Response('{"ornek":1}', { status: 200 });
  return new Response("{}", { status: 404 });
}) as any;

let env: Env & { DB: any };
const ORIGIN = "https://atlas.ornek.workers.dev";
const istek = (yol: string, init: RequestInit = {}) => new Request(ORIGIN + yol, init);

beforeAll(async () => {
  const k = await crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"]);
  ozel = k.privateKey; jwk = await crypto.subtle.exportKey("jwk", k.publicKey);
  yabanciOzel = (await crypto.subtle.generateKey({ name: "RSASSA-PKCS1-v1_5", modulusLength: 2048, publicExponent: new Uint8Array([1, 0, 1]), hash: "SHA-256" }, true, ["sign", "verify"])).privateKey;
});
beforeEach(() => {
  _anahtarSifirla(); gh = { cagri: [] };
  env = { ASSETS: { fetch: async () => new Response("<html>ATLAS</html>", { headers: { "content-type": "text/html" } }) }, DB: d1() as any, GH_TOKEN: "gizli-jeton-XYZ",
    CSRF_ANAHTAR: "csrf-gizli", ACCESS_TEAM_DOMAIN: TEAM, ACCESS_AUD: AUD, IZINLI_EPOSTA: EPOSTA, GH_REPO: "o/r", VERI_DALI: "atlas-veri" };
});

describe("kimlik doğrulama (varsayılan kapalı)", () => {
  it("yapılandırma yoksa her şey 503", async () => {
    const r = await isle(istek("/"), { ...env, ACCESS_AUD: undefined }, undefined, sahteFetch); expect(r.status).toBe(503);
  });
  it("belirteçsiz istek 403 (statik sayfa dahil)", async () => {
    expect((await isle(istek("/"), env, undefined, sahteFetch)).status).toBe(403);
    expect((await isle(istek("/veri/portfoy.json"), env, undefined, sahteFetch)).status).toBe(403);
    expect((await isle(istek("/api/oturum"), env, undefined, sahteFetch)).status).toBe(403);
  });
  it("geçerli belirteç kabul; başlık ya da çerez", async () => {
    const t = await imzala(gecerli());
    expect((await isle(istek("/", { headers: { "cf-access-jwt-assertion": t } }), env, undefined, sahteFetch)).status).toBe(200);
    expect((await isle(istek("/", { headers: { cookie: `CF_Authorization=${t}` } }), env, undefined, sahteFetch)).status).toBe(200);
  });
  it("yanlış anahtar, yanlış aud, yanlış iss, süresi dolmuş, bozuk imza → ret", async () => {
    expect(await jwtDogrula(await imzala(gecerli(), yabanciOzel), env, sahteFetch)).toBeNull();
    expect(await jwtDogrula(await imzala(gecerli({ aud: ["baska"] })), env, sahteFetch)).toBeNull();
    expect(await jwtDogrula(await imzala(gecerli({ iss: "https://kotu.example" })), env, sahteFetch)).toBeNull();
    expect(await jwtDogrula(await imzala(gecerli({ exp: 1000 })), env, sahteFetch)).toBeNull();
    const t = await imzala(gecerli()); expect(await jwtDogrula(t.slice(0, -4) + "AAAA", env, sahteFetch)).toBeNull();
    expect(await jwtDogrula("a.b.c", env, sahteFetch)).toBeNull();
  });
  it("güvenlik başlıkları ve jeton sızmaması", async () => {
    const r = await isle(istek("/", { headers: { "cf-access-jwt-assertion": await imzala(gecerli()) } }), env, undefined, sahteFetch);
    expect(r.headers.get("content-security-policy")).toContain("frame-ancestors 'none'"); expect(r.headers.get("x-frame-options")).toBe("DENY");
    const o = await isle(istek("/api/oturum", { headers: { "cf-access-jwt-assertion": await imzala(gecerli()) } }), env, undefined, sahteFetch);
    const metin = await o.text(); expect(metin).not.toContain("gizli-jeton-XYZ"); expect(metin).not.toContain("csrf-gizli");
  });
});

describe("yönetim eylemleri", () => {
  const post = async (govde: any, ek: Record<string, string> = {}, email = EPOSTA) => {
    const t = await imzala(gecerli({ email }));
    return isle(istek("/api/eylem", { method: "POST", body: JSON.stringify(govde), headers: { "cf-access-jwt-assertion": t, origin: ORIGIN, "x-atlas-csrf": await csrfUret(env, email), "idempotency-key": crypto.randomUUID(), "content-type": "application/json", ...ek } }), env, undefined, sahteFetch);
  };
  it("izinli eylem tetiklenir ve denetim izine yazılır", async () => {
    const r = await post({ eylem: "v3_tetikle" }); expect(r.status).toBe(200);
    expect(gh.cagri.some((c) => c.url.endsWith("/actions/workflows/kripto_uyari.yml/dispatches") && c.init.method === "POST")).toBe(true);
    expect(env.DB.satir.at(-1).sonuc).toBe("tetiklendi"); expect(env.DB.satir.at(-1).email).toBe(EPOSTA);
  });
  it("izin listesi dışı eylem / serbest komut reddedilir", async () => {
    expect((await post({ eylem: "rm -rf" })).status).toBe(400);
    expect((await post({ eylem: "tarihsel" })).status).toBe(400);
    expect(gh.cagri.length).toBe(0);
  });
  it("yetkisiz kullanıcı (geçerli kimlik, izin listesinde yok) reddedilir", async () => {
    const r = await post({ eylem: "v3_tetikle" }, {}, "baskasi@ornek.com"); expect(r.status).toBe(403); expect(gh.cagri.length).toBe(0);
  });
  it("köken farklıysa (CSRF) reddedilir", async () => { expect((await post({ eylem: "v3_tetikle" }, { origin: "https://kotu.example" })).status).toBe(403); });
  it("CSRF başlığı yanlışsa reddedilir", async () => { expect((await post({ eylem: "v3_tetikle" }, { "x-atlas-csrf": "yanlis" })).status).toBe(403); });
  it("aynı tek kullanımlık anahtarla tekrar gönderim reddedilir", async () => {
    const t = await imzala(gecerli()); const anahtar = crypto.randomUUID();
    const mk = async () => isle(istek("/api/eylem", { method: "POST", body: JSON.stringify({ eylem: "kuresel" }), headers: { "cf-access-jwt-assertion": t, origin: ORIGIN, "x-atlas-csrf": await csrfUret(env, EPOSTA), "idempotency-key": anahtar } }), env, undefined, sahteFetch);
    expect((await mk()).status).toBe(200); expect((await mk()).status).toBe(409);
    expect(gh.cagri.filter((c) => c.url.includes("dispatches")).length).toBe(1);
  });
  it("aynı eylem 10 dk içinde ikinci kez tetiklenmez (çift tetik önlemi)", async () => {
    expect((await post({ eylem: "hiz3_tetikle" })).status).toBe(200);
    expect((await post({ eylem: "hiz3_tetikle" })).status).toBe(429);
    expect(gh.cagri.filter((c) => c.url.includes("dispatches")).length).toBe(1);
  });
  it("GET ile eylem yok", async () => {
    const r = await isle(istek("/api/eylem?eylem=v3_tetikle", { headers: { "cf-access-jwt-assertion": await imzala(gecerli()) } }), env, undefined, sahteFetch); expect(r.status).toBe(405);
  });
  it("veri yolu yalnız izinli dosya adları (yol geçişi yok)", async () => {
    const t = await imzala(gecerli());
    const r = await isle(istek("/veri/../../.github/workflows/x.json", { headers: { "cf-access-jwt-assertion": t } }), env, undefined, sahteFetch);
    expect(gh.cagri.some((c) => c.url.includes(".github"))).toBe(false); expect(r.status).toBe(200); // ASSETS'e düşer; GitHub'a gitmez
  });
});

describe("sağlık kuralı (dışa aktarıcıyla aynı)", () => {
  it("cron son tetik", () => {
    expect(cronSon("7 */4 * * *", new Date("2026-12-07T13:20:00Z"))!.toISOString()).toBe("2026-12-07T12:07:00.000Z");
    expect(cronSon("10 4 * * 1,4", new Date("2026-12-07T13:20:00Z"))!.toISOString()).toBe("2026-12-07T04:10:00.000Z");
    expect(cronSon("0 9 3 * *", new Date("2026-12-07T13:20:00Z"))!.toISOString()).toBe("2026-12-03T09:00:00.000Z");
  });
  it("beklenen çalışma başlamadıysa gecikmiş", () => {
    const w = saglikHesapla({ cron: ["40 4 * * *"], tetik: ["schedule"], calismalar: [{ olay: "schedule", durum: "completed", sonuc: "success", baslangic: "2026-12-06T13:54:00Z", guncelleme: "2026-12-06T13:56:00Z" }] }, new Date("2026-12-07T13:20:00Z"));
    expect(w.saglik).toBe("gecikmis");
  });
});

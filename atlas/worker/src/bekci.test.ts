// Bağımsız bekçi: 7 Aralık 2026 v3 kesintisinin yeniden oynatılması (GitHub API yanıtları o günün gerçek çalışma zamanlarından kurulur).
import { describe, it, expect } from "vitest";
import { bekci, BEKCI_ESIK_SAAT, Env, IZLENEN } from "./index";
const IKI = IZLENEN.filter((w) => w.dosya === "kripto_uyari.yml" || w.dosya === "sanal_islem.yml");   // 7 Ara yeniden oynatması: o gün izlenen iki iş akışı

function d1() {
  const tablo = new Map<string, any>();
  return {
    tablo,
    prepare(sql: string) {
      let a: any[] = [];
      const st = {
        bind(...x: any[]) { a = x; return st; },
        async run() {
          if (sql.startsWith("INSERT OR REPLACE")) tablo.set(a[0], { anahtar: a[0], kesinti_bas: sql.includes("'api'") ? "api" : a[1], son_uyari: sql.includes("'api'") ? a[1] : a[2], tetiklendi: sql.includes("'api'") ? 0 : a[3] });
          else if (sql.startsWith("DELETE")) tablo.delete(a[0]);
          return { success: true };
        },
        async first() { return tablo.get(a[0]) || null; },
        async all() { return { results: [...tablo.values()] }; },
      };
      return st;
    },
  };
}

// 7 Ara gerçek zaman çizelgesi (UTC): v3 son başarı 6 Ara 17:34; 7 Ara 01:48 ve 02:04 iptal; 13:19 ve 13:33 iptal; 14:02 başarılı.
const V3_CALISMALAR = [
  { conclusion: "success", updated_at: "2026-12-07T14:02:02Z", t: "2026-12-07T13:46:50Z" },
  { conclusion: "cancelled", updated_at: "2026-12-07T13:43:28Z", t: "2026-12-07T13:33:08Z" },
  { conclusion: "cancelled", updated_at: "2026-12-07T13:29:25Z", t: "2026-12-07T13:19:04Z" },
  { conclusion: "cancelled", updated_at: "2026-12-07T02:14:00Z", t: "2026-12-07T02:04:00Z" },
  { conclusion: "cancelled", updated_at: "2026-12-07T01:58:00Z", t: "2026-12-07T01:48:00Z" },
  { conclusion: "success", updated_at: "2026-12-06T17:34:00Z", t: "2026-12-06T17:28:00Z" },
];
const SANAL = [{ conclusion: "success", updated_at: "2026-12-07T14:02:55Z", t: "2026-12-07T14:02:06Z" }, { conclusion: "success", updated_at: "2026-12-07T02:15:00Z", t: "2026-12-07T02:14:00Z" },
  { conclusion: "success", updated_at: "2026-12-06T17:35:00Z", t: "2026-12-06T17:34:30Z" }];

function dunya(simdi: Date, apiCalisiyor = true) {
  const tg: string[] = []; const tetik: string[] = [];
  const once = (l: any[]) => l.filter((x) => Date.parse(x.t) <= simdi.getTime() && Date.parse(x.updated_at) <= simdi.getTime());
  const f = (async (u: any, init?: any) => {
    const url = String(u);
    if (url.includes("atlas_bildir.yml/dispatches")) { tg.push(JSON.parse(init.body).inputs.mesaj); return new Response(null, { status: apiCalisiyor ? 204 : 503 }); }
    if (!apiCalisiyor) return new Response("", { status: 503 });
    if (url.includes("/dispatches")) { tetik.push(url); return new Response(null, { status: 204 }); }
    if (url.includes("kripto_uyari.yml/runs")) return new Response(JSON.stringify({ workflow_runs: once(V3_CALISMALAR) }));
    if (url.includes("sanal_islem.yml/runs")) return new Response(JSON.stringify({ workflow_runs: once(SANAL) }));
    if (url.includes("/branches/")) {   // veri dalı yalnız başarılı çalışmalarda yazılır
      const l = url.includes("kripto-uyari-veri") ? V3_CALISMALAR : SANAL; const b = once(l).find((x) => x.conclusion === "success");
      return new Response(JSON.stringify({ commit: { commit: { committer: { date: b ? b.updated_at : "2026-12-01T00:00:00Z" } } } }));
    }
    return new Response("{}", { status: 404 });
  }) as any;
  return { f, tg, tetik };
}

describe("bağımsız kesinti bekçisi — 7 Aralık yeniden oynatma", () => {
  it(`eşik ${BEKCI_ESIK_SAAT} saat; 30 dk aralıklı kontroller: kesintiyi ~23:30 UTC'de yakalar, tekrar etmez, düzelmeyi bildirir`, async () => {
    const env: Env & any = { DB: d1(), GH_TOKEN: "x", GH_REPO: "o/r" };
    const tum: { zaman: string; mesaj: string }[] = []; let tetikSay = 0;
    for (let t = Date.parse("2026-12-06T18:00:00Z"); t <= Date.parse("2026-12-07T15:00:00Z"); t += 30 * 60_000) {
      const simdi = new Date(t); const w = dunya(simdi);
      await bekci(env, w.f, simdi, IKI);
      for (const m of w.tg) tum.push({ zaman: simdi.toISOString().slice(5, 16), mesaj: m });
      tetikSay += w.tetik.length;
    }
    const kesinti = tum.filter((x) => x.mesaj.startsWith("🚨") && x.mesaj.includes("v3"));
    const duzeldi = tum.filter((x) => x.mesaj.startsWith("✅") && x.mesaj.includes("v3"));
    // ilk uyarı: son başarı 17:34 + 5,5 s = 23:04 → ilk 30 dk kontrolü 23:30
    expect(kesinti[0].zaman).toBe("12-06T23:30");
    // 6 saatte bir hatırlatma (05:30, 11:30), kesinti boyunca spam yok
    expect(kesinti.map((x) => x.zaman)).toEqual(["12-06T23:30", "12-07T05:30", "12-07T11:30"]);
    // kesinti başına tek otomatik yeniden tetikleme
    expect(tetikSay).toBe(1);
    expect(kesinti[0].mesaj).toContain("Otomatik olarak bir kez yeniden tetiklendi");
    // toparlanma: 14:02 başarısından sonraki ilk kontrol
    expect(duzeldi.length).toBe(1); expect(duzeldi[0].zaman).toBe("12-07T14:30");
    // P1/P2 motoru da (v3'e bağlı) kesinti olarak bildirildi
    expect(tum.some((x) => x.mesaj.startsWith("🚨") && x.mesaj.includes("P1/P2"))).toBe(true);
  });
  it("GitHub API'ye ulaşılamazsa bu da bir kez bildirilir (sessiz kalmaz)", async () => {
    const env: Env & any = { DB: d1(), GH_TOKEN: "x", GH_REPO: "o/r" };
    const a = dunya(new Date("2026-12-07T03:00:00Z"), false); await bekci(env, a.f, new Date("2026-12-07T03:00:00Z"), IKI);
    const b = dunya(new Date("2026-12-07T03:30:00Z"), false); await bekci(env, b.f, new Date("2026-12-07T03:30:00Z"), IKI);
    // tek mesajda toplanır (iş akışı sayısı kadar değil); tekrar denemede spam yok
    expect(a.tg.length).toBe(1); expect(a.tg[0]).toContain("GitHub API'ye ulaşılamadı; 2 otomasyonun"); expect(b.tg.length).toBe(0);
  });
  it("sağlıklı durumda mesaj ve tetik yok", async () => {
    const env: Env & any = { DB: d1(), GH_TOKEN: "x", GH_REPO: "o/r" };
    const w = dunya(new Date("2026-12-06T20:00:00Z")); const r = await bekci(env, w.f, new Date("2026-12-06T20:00:00Z"), IKI);
    expect(w.tg.length).toBe(0); expect(w.tetik.length).toBe(0); expect(r.durum["kripto_uyari.yml"].kesinti).toBe(false);
  });

  it("nabız her turda yazılır (bekçinin kendisi dışarıdan denetlenebilir)", async () => {
    const db = d1(); const env: Env & any = { DB: db, GH_TOKEN: "x", GH_REPO: "o/r" };
    const w = dunya(new Date("2026-12-06T20:00:00Z")); await bekci(env, w.f, new Date("2026-12-06T20:00:00Z"), IKI);
    expect(db.tablo.get("_nabiz").son_uyari).toBe("2026-12-06T20:00:00.000Z");
  });
  it("E-HIZ-3 deney bitince izlenmez", async () => {
    const env: Env & any = { DB: d1(), GH_TOKEN: "x", GH_REPO: "o/r" };
    const hiz3 = [{ dosya: "hiz3.yml", ad: "E-HIZ-3 sanal deney", esik: 6, tetikle: true, bitis: "2026-12-09T14:00:00Z" }];
    const w = dunya(new Date("2026-12-10T00:00:00Z")); const r = await bekci(env, w.f, new Date("2026-12-10T00:00:00Z"), hiz3);
    expect(r.durum["hiz3.yml"].izlenmiyor).toBe("deney bitti"); expect(w.tg.length).toBe(0);
  });
  it("ikinci kanal: GitHub'dan bağımsız doğrudan Telegram önce denenir; kurulumda bir kez doğrulama mesajı; GitHub kapalıyken de uyarı gider", async () => {
    const env: Env & any = { DB: d1(), GH_TOKEN: "x", GH_REPO: "o/r", YEDEK_TG_TOKEN: "t", YEDEK_TG_CHAT: "1" };
    const gonder = (simdi: Date, tgCalisiyor = true) => { const w = dunya(simdi, false); const tel: string[] = [];
      const f = (async (u: any, init?: any) => { if (String(u).startsWith("https://api.telegram.org/")) { tel.push(JSON.parse(init.body).text); return new Response("{}", { status: tgCalisiyor ? 200 : 502 }); } return w.f(u, init); }) as any;
      return { f, tel, w }; };
    const a = gonder(new Date("2026-12-07T03:00:00Z")); await bekci(env, a.f, new Date("2026-12-07T03:00:00Z"), IKI);
    expect(a.tel.some((m) => m.includes("İkinci bildirim kanalı çalışıyor"))).toBe(true);
    expect(a.tel.some((m) => m.includes("GitHub API'ye ulaşılamadı"))).toBe(true);   // GitHub çökükken uyarı ikinci kanaldan
    expect(a.w.tg.length).toBe(0);                                                    // GitHub yolu gereksiz yere denenmedi
    const b = gonder(new Date("2026-12-07T03:30:00Z")); await bekci(env, b.f, new Date("2026-12-07T03:30:00Z"), IKI);
    expect(b.tel.some((m) => m.includes("İkinci bildirim kanalı"))).toBe(false);       // doğrulama yalnız bir kez
  });
  it("ikinci kanal başarısızsa GitHub yoluna düşer", async () => {
    const env: Env & any = { DB: d1(), GH_TOKEN: "x", GH_REPO: "o/r", YEDEK_TG_TOKEN: "t", YEDEK_TG_CHAT: "1" };
    const simdi = new Date("2026-12-06T23:30:00Z"); const w = dunya(simdi);
    const f = (async (u: any, init?: any) => String(u).startsWith("https://api.telegram.org/") ? new Response("", { status: 502 }) : w.f(u, init)) as any;
    const r = await bekci(env, f, simdi, IKI);
    expect(r.mesajlar.some((m) => m.startsWith("🚨"))).toBe(true); expect(w.tg.length).toBeGreaterThan(0); expect(r.gonderildi.every(Boolean)).toBe(true);
  });
});

import { v3Baslat, V3_CRON } from "./index";
describe("zamanında v3", () => {
  it("kripto_uyari.yml'yi main'de başlatır, yalnız o iş akışını", async () => {
    const cagri: { url: string; body: string }[] = [];
    const f = (async (url: string, init: any) => { cagri.push({ url, body: init.body }); return new Response(null, { status: 204 }); }) as any;
    const k = await v3Baslat({ GH_REPO: "a/b", GH_TOKEN: "x" } as any, f);
    expect(k).toBe(204); expect(cagri).toHaveLength(1);
    expect(cagri[0].url).toBe("https://api.github.com/repos/a/b/actions/workflows/kripto_uyari.yml/dispatches");
    expect(JSON.parse(cagri[0].body)).toEqual({ ref: "main" });
    expect(V3_CRON).toBe("7 */4 * * *");
  });
  it("ağ hatasında 599 döner, fırlatmaz", async () => {
    const f = (async () => { throw new Error("yok"); }) as any;
    expect(await v3Baslat({ GH_REPO: "a/b" } as any, f)).toBe(599);
  });
});

import { describe, it, expect } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cozumle, simule, senaryoKimligi } from "./motor";
import referans from "./referans_sonuclar.json";

const kok = resolve(__dirname, "../../public/sim");
const meta = JSON.parse(readFileSync(resolve(kok, "meta.json"), "utf8"));
const buf = (f: string) => { const b = readFileSync(resolve(kok, f)); return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength); };
const V = cozumle(meta, buf("sinyal.bin"), buf("kapanis.bin"));

describe("TS motoru = Python referans motoru (= K-REJİM-1b portfoy)", () => {
  it("aynı veri sürümü", () => expect(referans.veri_surum).toBe(meta.veri_surum));
  for (const [ad, r] of Object.entries(referans.senaryolar) as [string, any][]) {
    it(ad, () => {
      const s = simule(V, r.parametre);
      expect(s.n).toBe(r.n);
      expect(s.neden).toEqual(r.neden);
      expect(Math.abs(s.son / r.son - 1)).toBeLessThan(1e-9);
      expect(Math.abs(s.dd - r.dd)).toBeLessThan(1e-9);
      expect(Math.abs(s.maliyet / r.maliyet - 1)).toBeLessThan(1e-9);
      expect(Math.abs(s.mtm_aralik_sonu / r.mtm_aralik_sonu - 1)).toBeLessThan(1e-9);
    });
  }
  it("1b raporundaki sayılar (1.000 $ → 1.754 $; filtresiz 623 $; ×1,5 1.143 $; ×2 714 $)", () => {
    expect(Math.round(simule(V, {}).mtm_aralik_sonu)).toBe(1754);
    expect(Math.round(simule(V, { secim: false }).mtm_aralik_sonu)).toBe(623);
    expect(Math.round(simule(V, { mal_kat: 1.5 }).mtm_aralik_sonu)).toBe(1143);
    expect(Math.round(simule(V, { mal_kat: 2 }).mtm_aralik_sonu)).toBe(714);
  });
  it("tekrar çalıştırma aynı sonucu verir; senaryo kimliği deterministik", async () => {
    const a = simule(V, { tau: 0.05 }), b = simule(V, { tau: 0.05 });
    expect(a.son).toBe(b.son); expect(a.dd).toBe(b.dd);
    expect(await senaryoKimligi(meta, { tau: 0.05 })).toBe(await senaryoKimligi(meta, { tau: 0.05 }));
    expect(await senaryoKimligi(meta, { tau: 0.05 })).not.toBe(await senaryoKimligi(meta, { tau: 0.06 }));
  });
});

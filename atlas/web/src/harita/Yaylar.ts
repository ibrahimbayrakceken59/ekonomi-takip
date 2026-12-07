// ATLAS 3B ekonomik bağlantılar — deck.gl (MIT), MapLibre küresiyle iç içe (interleaved) çizilir.
// YALNIZ gerçek veriden gelen bağlantılar çizilir (şu an: UN Comtrade Türkiye ↔ ortak ithalat örneklemi).
// Yay yüksekliği mesafeyle orantılıdır (okunabilirlik için; veri değildir). Kalınlık = ticaret değeri (karekök ölçek).
// Hareketli noktalar yalnız akış YÖNÜNÜ gösterir; hızları ve sayıları veri değildir (lejantta yazılı).
import { MapboxOverlay } from "@deck.gl/mapbox";
import { PathLayer, ScatterplotLayer } from "@deck.gl/layers";
import type { Map as MLMap } from "maplibre-gl";

export interface Yay { ad: string; a3: string; akis: "ithalat" | "ihracat" | "ag"; deger: number; yil: string | number; yol: [number, number, number][]; baslik?: string; kaynak?: string; r?: string }
type RGB = [number, number, number];
const RENK: Record<string, RGB> = { ithalat: [57, 167, 255], ihracat: [61, 220, 132], ag: [45, 226, 197] };
const R = 6371008.8;

/** Büyük daire yayı + yükseklik (metre). Yükseklik = mesafe × 0.16, en çok 1.800 km. */
export function yayYolu(a: [number, number], b: [number, number], n = 72, oran = 0.16, tavan = 1.8e6): [number, number, number][] {
  const r = Math.PI / 180, [l1, f1] = [a[0] * r, a[1] * r], [l2, f2] = [b[0] * r, b[1] * r];
  const d = 2 * Math.asin(Math.sqrt(Math.sin((f2 - f1) / 2) ** 2 + Math.cos(f1) * Math.cos(f2) * Math.sin((l2 - l1) / 2) ** 2));
  if (d === 0) return [[a[0], a[1], 0], [b[0], b[1], 0]];
  const H = Math.min(d * R * oran, tavan);
  const out: [number, number, number][] = [];
  for (let i = 0; i <= n; i++) {
    const f = i / n, A = Math.sin((1 - f) * d) / Math.sin(d), B = Math.sin(f * d) / Math.sin(d);
    const x = A * Math.cos(f1) * Math.cos(l1) + B * Math.cos(f2) * Math.cos(l2), y = A * Math.cos(f1) * Math.sin(l1) + B * Math.cos(f2) * Math.sin(l2), z = A * Math.sin(f1) + B * Math.sin(f2);
    out.push([Math.atan2(y, x) / r, Math.atan2(z, Math.sqrt(x * x + y * y)) / r, H * Math.sin(Math.PI * f)]);
  }
  for (let i = 1; i < out.length; i++) { const dl = out[i][0] - out[i - 1][0]; if (dl > 180) out[i][0] -= 360; else if (dl < -180) out[i][0] += 360; }
  return out;
}

const tl = (v: number) => v >= 1e9 ? (v / 1e9).toLocaleString("tr-TR", { maximumFractionDigits: 1 }) + " milyar $" : (v / 1e6).toLocaleString("tr-TR", { maximumFractionDigits: 0 }) + " milyon $";

export class YayKatmani {
  private overlay: MapboxOverlay | null = null;
  private yaylar: Yay[] = [];
  private maks = 1;
  private nokta = 0;          // yay başına hareketli nokta (0 = kapalı)
  private raf = 0; private sonCiz = 0;
  private secili: string | null = null;
  constructor(private m: MLMap, private onTik: (y: Yay) => void) { this.kur(); }

  private kur() {
    this.overlay = new MapboxOverlay({ interleaved: true, layers: [], pickingRadius: 6,
      getTooltip: ({ object }: any) => object && object.yol ? { html: `<b>${object.baslik || (object.akis === "ithalat" ? object.ad + " → Türkiye" : "Türkiye → " + object.ad)}</b><br>${object.akis === "ithalat" ? "İthalat" : "İhracat"} ${object.yil}: ${tl(object.deger)}<br><span style="opacity:.7">${object.kaynak || "UN Comtrade · ithalat taraması örneklemi"}</span>`, className: "deck-ipucu" } : null } as any);
    this.m.addControl(this.overlay as any);
  }
  /** Küre ↔ düz geçişte deck görünümü yeniden kurulmalı. */
  yenile() { if (this.overlay) { try { this.m.removeControl(this.overlay as any); } catch { /* */ } } this.kur(); this.ciz(performance.now()); }
  ayarla(yaylar: Yay[], nokta: number, secili: string | null) {
    (window as any).__atlasYay = yaylar.length;   // uçtan uca testler için (gizli bilgi içermez)
    this.yaylar = yaylar; this.maks = Math.max(1, ...yaylar.filter((y) => y.akis !== "ag").map((y) => y.deger)); this.maksAg = Math.max(1, ...yaylar.filter((y) => y.akis === "ag").map((y) => y.deger)); this.nokta = nokta; this.secili = secili;
    cancelAnimationFrame(this.raf); this.raf = 0;
    const azalt = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    if (this.nokta > 0 && yaylar.length && !azalt) { const dongu = (t: number) => { this.raf = requestAnimationFrame(dongu); if (document.hidden || t - this.sonCiz < 33) return; this.sonCiz = t; this.ciz(t); }; this.raf = requestAnimationFrame(dongu); }
    this.ciz(performance.now());
  }
  private maksAg = 1;
  private genislik(y: Yay) { return y.akis === "ag" ? 0.6 + 3.4 * Math.sqrt(y.deger / this.maksAg) : 1.2 + 4.5 * Math.sqrt(y.deger / this.maks); }
  private ciz(t: number) {
    if (!this.overlay) return;
    const soluk = (y: Yay) => !this.secili ? 1 : y.akis === "ag" ? (y.r === this.secili || y.a3 === this.secili ? 1 : 0.15) : (this.secili !== y.a3 && this.secili !== "TUR" ? 0.35 : 1);
    const katmanlar: any[] = [
      new PathLayer<Yay>({ id: "yay-isilti", data: this.yaylar, getPath: (d: Yay) => d.yol as any, getWidth: (d: Yay) => this.genislik(d) * 4, widthUnits: "pixels",
        getColor: (d: Yay) => [...RENK[d.akis], Math.round(40 * soluk(d))] as any, capRounded: true, jointRounded: true, parameters: { depthWriteEnabled: false } as any,
        updateTriggers: { getColor: [this.secili], getWidth: [this.maks] }, beforeId: "ulke-etiket" } as any),
      new PathLayer<Yay>({ id: "yay", data: this.yaylar, getPath: (d: Yay) => d.yol as any, getWidth: (d: Yay) => this.genislik(d), widthUnits: "pixels", pickable: true, autoHighlight: true,
        highlightColor: [255, 255, 255, 90], getColor: (d: Yay) => [...RENK[d.akis], Math.round((d.akis === "ag" ? 70 + 150 * Math.sqrt(d.deger / this.maksAg) : 230) * soluk(d))] as any, capRounded: true, jointRounded: true,
        onClick: ({ object }: any) => object && this.onTik(object), updateTriggers: { getColor: [this.secili], getWidth: [this.maks] }, beforeId: "ulke-etiket" } as any),
    ];
    if (this.nokta > 0) {
      const pts: { p: [number, number, number]; r: RGB; w: number }[] = [];
      for (const y of this.yaylar) {
        const n = y.yol.length - 1;
        for (let k = 0; k < this.nokta; k++) {
          const f = ((t / 5200) + k / this.nokta) % 1, i = f * n, i0 = Math.floor(i), u = i - i0, a = y.yol[i0], b = y.yol[Math.min(i0 + 1, n)];
          pts.push({ p: [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u], r: RENK[y.akis], w: this.genislik(y) });
        }
      }
      katmanlar.push(new ScatterplotLayer<any>({ id: "yay-akis", data: pts, getPosition: (d: any) => d.p, getRadius: (d: any) => 1.2 + d.w * 0.55, radiusUnits: "pixels",
        getFillColor: (d: any) => [Math.min(255, d.r[0] + 120), Math.min(255, d.r[1] + 60), Math.min(255, d.r[2] + 40), 235], parameters: { depthWriteEnabled: false } as any, beforeId: "ulke-etiket" } as any));
    }
    this.overlay.setProps({ layers: katmanlar });
  }
  kaldir() { cancelAnimationFrame(this.raf); if (this.overlay) { try { this.m.removeControl(this.overlay as any); } catch { /* */ } } this.overlay = null; }
}

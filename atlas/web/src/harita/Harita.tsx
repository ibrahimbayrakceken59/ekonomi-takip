// ATLAS harita bileşeni — MapLibre GL JS (BSD-3), Natural Earth (kamu malı) sınırları; dış harita karosu YOK (kota/maliyet yok).
import React, { useEffect, useImperativeHandle, useRef, useState, forwardRef } from "react";
import maplibregl, { Map as MLMap, GeoJSONSource } from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { getir } from "../veri";
import { BOGAZ_KOORD, LIMAN_KOORD, ULKE_ADI_EN_A3 } from "./koordinat";

export type Secim =
  | { tur: "dunya" }
  | { tur: "kita"; ad: string; en: string; kutu: number[] }
  | { tur: "ulke"; a3: string; ad: string; kita: string }
  | { tur: "bolge"; a3: string; kod: string; ad: string; ulkeAd: string; kita: string }
  | { tur: "sehir"; a3: string; ad: string; il: string; lon: number; lat: number; ulkeAd: string; kita: string; nufus: number; wikidata: string; baskent: number }
  | { tur: "nokta"; alt: "liman" | "bogaz"; ad: string; lon: number; lat: number; a3?: string };

export interface KatmanDurum { makro: boolean; makroGosterge: "NGDP_RPCH" | "PCPIPCH"; makroYil: string; finans: boolean; ticaret: boolean; ticaretAg?: boolean; lojistik: boolean;
  enerji: boolean; mevzuat: boolean; jeopolitik: boolean; risk: boolean; arastirma: boolean; sehirler: boolean; bolgeler: boolean;
  kalite?: KaliteSecim; ayrinti?: "otomatik" | "yuksek" | "hafif" /* eski kayıtlar için */ }
export type Kalite = "dusuk" | "orta" | "yuksek" | "ultra";
export type KaliteSecim = "otomatik" | Kalite;
export const KALITE_SIRA: Kalite[] = ["dusuk", "orta", "yuksek", "ultra"];
export const KALITE_AD: Record<KaliteSecim, string> = { otomatik: "Otomatik", dusuk: "Düşük", orta: "Orta", yuksek: "Yüksek", ultra: "Ultra" };
export const KALITE_ACIKLAMA: Record<Kalite, string> = {
  dusuk: "Düz vektör harita; doku, gece ışıkları, nehir/göl, ağ, 3B yay ve otomatik dönüş kapalı; piksel oranı 1.",
  orta: "Gündüz uydu dokusu (z4'e kadar), fiziksel katmanlar; yaylar düz çizgi; gece ışıkları kapalı.",
  yuksek: "+ gece ışıkları, şehir ışıması, 3B ticaret yayları ve akış yönü noktaları; piksel oranı ≤ 2.",
  ultra: "+ en yüksek doku çözünürlüğü (z5), yay başına daha çok akış noktası, cihazın tam piksel oranı.",
};
const SUS_KATMANLARI = ["agi", "gol", "nehir", "fiz-kara", "fiz-zirve", "fiz-deniz", "ulke-parilti", "kent"];   // düşük kalitede kapanır (≈ ilk sürüm görünümü)
export function kaliteSecimi(k: KatmanDurum): KaliteSecim { return k.kalite || (k.ayrinti === "hafif" ? "dusuk" : k.ayrinti === "yuksek" ? "yuksek" : "otomatik"); }
/** Otomatik başlangıç: dokunmatik/küçük ekran ya da ≤4 çekirdek → orta; aksi halde yüksek. */
export function otomatikBaslangic(): Kalite {
  try { const kaba = window.matchMedia?.("(pointer: coarse)").matches, kucuk = window.innerWidth <= 820, cekirdek = navigator.hardwareConcurrency || 8;
    return kaba || kucuk || cekirdek <= 4 ? "orta" : "yuksek"; } catch { return "orta"; }
}

interface Yay3 { ad: string; a3: string; akis: "ithalat" | "ihracat" | "ag"; deger: number; yil: string | number; a: [number, number]; b: [number, number]; baslik?: string; kaynak?: string; r?: string }
export interface Kamera { merkez: [number, number]; zoom: number; yon: number; egim: number; kure: boolean }
export interface HaritaApi { odakla: (s: Secim, anim?: boolean) => void; kure: (acik: boolean) => void; kamera: () => Kamera | null; kameraUygula: (k: Kamera) => void }

// Harita tasarım belirteçleri (atlas/web/src/tasarim.css ile aynı palet)
const T = { deniz: ["#0c2f3f", "#0a2736", "#08202e", "#061925", "#04121c"], kara: ["#12242f", "#172d39"], vurgu: "#2de2c5" };
function aglar() {   // 15° enlem/boylam ağı; ekvator ve başmeridyen vurgulu
  const f: any[] = [];
  for (let lon = -180; lon <= 180; lon += 15) f.push({ type: "Feature", properties: { ana: lon === 0 }, geometry: { type: "LineString", coordinates: Array.from({ length: 33 }, (_, i) => [lon, -80 + i * 5]) } });
  for (let lat = -75; lat <= 75; lat += 15) f.push({ type: "Feature", properties: { ana: lat === 0 }, geometry: { type: "LineString", coordinates: Array.from({ length: 73 }, (_, i) => [-180 + i * 5, lat]) } });
  return { type: "FeatureCollection", features: f };
}
const KUTU_DUZELT: Record<string, number[]> = { RUS: [27, 41, 180, 78], USA: [-125, 24, -66, 50], FJI: [176.8, -19.3, 180, -16], KIR: [-175, -12, -150, 5], NZL: [166, -47.5, 179, -34] };
const RENK_ULKE = "#0f2230", RENK_SINIR = "#2b5468", RENK_SECIM = "#2de2c5";
// ülke dolgusu saydamlığı: dokusuz (düz vektör) ve dokulu (uydu dokusu altta görünür; doku z≥6'da söndükçe vektör dolgu belirginleşir)
const HOVER = ["boolean", ["feature-state", "hover"], false], SECILI = ["boolean", ["feature-state", "secili"], false], MAKRO_YOK = ["==", ["feature-state", "makro"], null];
// 50m (kaba) dolgu z5.5–6.5 arasında söner, 10m (ince) dolgu aynı aralıkta belirir: yakın ölçekte kıyı/sınır kabalaşmaz
const _A = ["case", HOVER, 1, MAKRO_YOK, 1, 0.9], _B = ["case", SECILI, 0.12, HOVER, 0.35, MAKRO_YOK, 0, 0.2];
const _C = ["case", SECILI, 0.5, HOVER, 0.55, MAKRO_YOK, 0.02, 0.42], _D = ["case", SECILI, 0.5, HOVER, 0.55, MAKRO_YOK, 0.08, 0.5];
const Z = (...d: any[]): any => ["interpolate", ["linear"], ["zoom"], ...d];
const DOLGU = { duz: { kaba: Z(2, _A, 5.5, _A, 6.5, 0), ince: Z(5.5, 0, 6.5, _A, 7.5, _B) }, dokulu: { kaba: Z(2, _C, 5.5, _D, 6.5, 0), ince: Z(5.5, 0, 6.5, _D, 7.5, _B) } };
const DOLGU_RENK: any = ["case", SECILI, "#16444d", MAKRO_YOK, T.kara[1],
  ["interpolate", ["linear"], ["to-number", ["feature-state", "makro"]], -5, "#7a2531", 0, "#3a3f4a", 2, "#1d5a6b", 5, "#1f8f86", 8, "#2de2c5"]];
const CIZGI_RENK: any = ["case", SECILI, RENK_SECIM, RENK_SINIR];
const CIZGI_EN: any = Z(1, ["case", SECILI, 1.8, 0.4], 5, ["case", SECILI, 2.2, 1], 9, ["case", SECILI, 2.6, 1.4]);
const GOK: any = { "sky-color": "#01060a", "horizon-color": "#1aa3b8", "fog-color": "#04121b", "sky-horizon-blend": 0.5, "horizon-fog-blend": 0.6, "fog-ground-blend": 0.85,
  "atmosphere-blend": ["interpolate", ["linear"], ["zoom"], 0, 1, 3, 0.9, 6, 0.4, 8, 0] };

function egri(a: [number, number], b: [number, number], n = 48): [number, number][] {
  // büyük daire yayı (küresel ara değer)
  const r = Math.PI / 180, [l1, f1] = [a[0] * r, a[1] * r], [l2, f2] = [b[0] * r, b[1] * r];
  const d = 2 * Math.asin(Math.sqrt(Math.sin((f2 - f1) / 2) ** 2 + Math.cos(f1) * Math.cos(f2) * Math.sin((l2 - l1) / 2) ** 2));
  if (d === 0) return [a, b];
  const out: [number, number][] = [];
  for (let i = 0; i <= n; i++) {
    const f = i / n, A = Math.sin((1 - f) * d) / Math.sin(d), B = Math.sin(f * d) / Math.sin(d);
    const x = A * Math.cos(f1) * Math.cos(l1) + B * Math.cos(f2) * Math.cos(l2), y = A * Math.cos(f1) * Math.sin(l1) + B * Math.cos(f2) * Math.sin(l2), z = A * Math.sin(f1) + B * Math.sin(f2);
    out.push([Math.atan2(y, x) / r, Math.atan2(z, Math.sqrt(x * x + y * y)) / r]);
  }
  for (let i = 1; i < out.length; i++) { const dl = out[i][0] - out[i - 1][0]; if (dl > 180) out[i][0] -= 360; else if (dl < -180) out[i][0] += 360; }
  return out;
}

export interface KaliteBilgi { efektif: Kalite; fps: number | null; neden: string; doku: boolean }
export interface HaritaProps {
  onKalite?: (b: KaliteBilgi) => void; kureBaslangic?: boolean; sagPanel?: boolean;
  katman: KatmanDurum; secim: Secim; onSecim: (s: Secim) => void; onOlcek: (z: number) => void; cekmeceAcik: boolean;
  kuresel: any; ticaret: any; deneyler: any; turkiye: any; ticaretAg?: any;
}

/** Ülke durumu (seçili/hover/makro) hem 50m hem 10m kaynağında aynı tutulur. */
function durum(m: MLMap, a3: string, st: Record<string, any>) { m.setFeatureState({ source: "ulkeler", id: a3 }, st); m.setFeatureState({ source: "ulke10", id: a3 }, st); }
export const Harita = forwardRef<HaritaApi, HaritaProps>(function Harita(p, ref) {
  const kap = useRef<HTMLDivElement>(null);
  const mRef = useRef<MLMap | null>(null);
  const [hazir, setHazir] = useState(false);
  const geo = useRef<{ ulkeler?: any; kutu?: Record<string, number[]>; sehir?: any; ulkeOz?: Record<string, any>; n3?: Record<string, string>; a2?: Record<string, string> }>({});
  const pRef = useRef(p); pRef.current = p;
  const bolgeA3 = useRef<string | null>(null);
  const fpsSon = useRef<number | null>(null);
  // otomatik kalite: başlangıç cihazdan; iki yavaş hareketten (<28 kare/sn) sonra bir kademe düşer (oturum boyunca hatırlanır)
  const otoKalite = useRef<Kalite>((() => { try { const k = sessionStorage.getItem("atlas.otoKalite"); if (k && (KALITE_SIRA as string[]).includes(k)) return k as Kalite; } catch { /* */ } return otomatikBaslangic(); })());
  const otoDustu = useRef(false);
  const dokuVar = useRef(false);
  const yay = useRef<any>(null);
  const efektifKalite = (): Kalite => { const s = kaliteSecimi(pRef.current.katman); return s === "otomatik" ? otoKalite.current : s; };
  const nedenMetni = () => { const s = kaliteSecimi(pRef.current.katman); return s !== "otomatik" ? "elle seçildi" : otoDustu.current ? "otomatik: düşük kare hızı ölçüldü, bir kademe düşürüldü" : "otomatik: cihaza göre seçildi"; };
  const sonKalite = useRef<Kalite | null>(null);
  // 10m ülke geometrisi: görünen ülkeler (z ≥ 4.8) + seçili ülke; ihtiyaç anında yüklenir, en çok 40 ülke tutulur
  const ince = useRef<{ yuklu: Map<string, any>; sira: number }>({ yuklu: new Map(), sira: 0 });
  const inceYukle = () => {
    const m = mRef.current, G = geo.current; if (!m || !G.kutu) return;
    const s = pRef.current.secim; const secA3 = "a3" in s && s.a3 ? s.a3 : null;
    const istenen = new Set<string>(); if (secA3) istenen.add(secA3);
    if (m.getZoom() >= 4.8) { const b = m.getBounds(); const [w, so, e, n] = [b.getWest(), b.getSouth(), b.getEast(), b.getNorth()];
      for (const [a3, k] of Object.entries(G.kutu)) { const kk = KUTU_DUZELT[a3] || k; if (kk[0] <= e && kk[2] >= w && kk[1] <= n && kk[3] >= so) istenen.add(a3); if (istenen.size >= 40) break; } }
    const no = ++ince.current.sira;
    Promise.all([...istenen].map((a3) => ince.current.yuklu.has(a3) ? null : getir(`geo/ulke10/${a3}.json`).then((d: any) => ince.current.yuklu.set(a3, d.features[0])).catch(() => undefined))).then(() => {
      if (no !== ince.current.sira) return;
      const fs = [...istenen].map((a3) => ince.current.yuklu.get(a3)).filter(Boolean);
      (m.getSource("ulke10") as GeoJSONSource)?.setData({ type: "FeatureCollection", features: fs } as any);
    });
  };
  const ayrintiUygula = () => { const m = mRef.current; if (!m) return; const e = efektifKalite(), i = KALITE_SIRA.indexOf(e);
    for (const l of SUS_KATMANLARI) if (m.getLayer(l)) m.setLayoutProperty(l, "visibility", i === 0 ? "none" : "visible");
    const dokulu = dokuVar.current && i >= 1;
    if (m.getLayer("gunduz")) { m.setLayoutProperty("gunduz", "visibility", dokulu ? "visible" : "none"); m.setLayoutProperty("gece", "visibility", dokulu && i >= 2 ? "visible" : "none"); }
    if (m.getLayer("sehir-isik")) m.setLayoutProperty("sehir-isik", "visibility", i >= 2 && pRef.current.katman.sehirler ? "visible" : "none");
    const D = dokulu ? DOLGU.dokulu : DOLGU.duz; m.setPaintProperty("ulke-dolgu", "fill-opacity", D.kaba); if (m.getLayer("ulke10-dolgu")) m.setPaintProperty("ulke10-dolgu", "fill-opacity", D.ince);
    if (sonKalite.current !== e) { sonKalite.current = e; try { (m as any).setPixelRatio?.(Math.min(window.devicePixelRatio || 1, [1, 1.5, 2, 4][i])); } catch { /* */ } }
    pRef.current.onKalite?.({ efektif: e, fps: fpsSon.current, neden: nedenMetni(), doku: dokuVar.current }); };
  // küre: kullanıcı 6 sn dokunmazsa yavaşça döner (hareket azaltma tercihine uyar; uzak ölçekte)
  const donus = useRef({ acik: false, son: Date.now() });
  const donusBaslat = (m: MLMap) => {
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
    donus.current.acik = true;
    const dongu = () => {
      if (!donus.current.acik || m.getProjection()?.type !== "globe") return;
      if (Date.now() - donus.current.son > 6000 && !m.isMoving() && m.getZoom() < 3.2 && efektifKalite() !== "dusuk" && pRef.current.secim.tur === "dunya") { const c = m.getCenter(); m.jumpTo({ center: [c.lng + 0.03, c.lat] }, { donus: true }); }
      requestAnimationFrame(dongu);
    };
    requestAnimationFrame(dongu);
  };

  // ---------- kurulum ----------
  useEffect(() => {
    const m = new maplibregl.Map({
      container: kap.current!, attributionControl: false, minZoom: 0.6, maxZoom: 13, center: [25, 30], zoom: 1.6, renderWorldCopies: false,
      style: { version: 8, glyphs: "glyphs/{fontstack}/{range}.pbf", sources: {}, layers: [{ id: "deniz", type: "background", paint: { "background-color": ["interpolate", ["linear"], ["zoom"], 5, T.deniz[0], 7.5, "#06161f"] } }],
        projection: { type: p.kureBaslangic ? "globe" : "mercator" }, ...(p.kureBaslangic ? { sky: GOK } : {}) } as any,
      pixelRatio: Math.min(window.devicePixelRatio || 1, [1, 1.5, 2, 4][KALITE_SIRA.indexOf(efektifKalite())]),
      dragRotate: true, touchPitch: false,
    });
    m.addControl(new maplibregl.AttributionControl({ compact: true, customAttribution: "Sınırlar: Natural Earth (kamu malı) · Yüzey: NASA Blue Marble 2004, gece ışıkları: NASA Black Marble 2016 (kamu malı) · MapLibre · deck.gl" }), "bottom-right");
    m.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-right");
    mRef.current = m; (window as any).__atlasHarita = m;   // uçtan uca testler için (gizli bilgi içermez)
    m.on("load", async () => {
      const [ulkeler, kutu, sehir] = await Promise.all([getir("geo/ulkeler.json"), getir("geo/ulke_kutu.json"), getir("geo/sehirler.json")]);
      const ulkeOz: Record<string, any> = {}, n3: Record<string, string> = {}, a2: Record<string, string> = {};
      for (const f of ulkeler.features) { ulkeOz[f.properties.a3] = f.properties; if (f.properties.n3 && f.properties.n3 !== "-99") n3[String(Number(f.properties.n3))] = f.properties.a3; if (f.properties.a2) a2[f.properties.a2] = f.properties.a3; }
      geo.current = { ulkeler, kutu, sehir, ulkeOz, n3, a2 };
      m.addSource("ulkeler", { type: "geojson", data: ulkeler, promoteId: "a3" });
      m.addSource("ulke-etiket", { type: "geojson", data: { type: "FeatureCollection", features: ulkeler.features.map((f: any) => ({ type: "Feature", properties: { ad: f.properties.ad, rank: f.properties.rank, a3: f.properties.a3 }, geometry: { type: "Point", coordinates: [f.properties.lx, f.properties.ly] } })) } });
      m.addSource("bolge", { type: "geojson", data: { type: "FeatureCollection", features: [] }, promoteId: "kod" });
      const S = sehir.veri as any[];
      m.addSource("sehirler", { type: "geojson", data: { type: "FeatureCollection", features: S.map((s, i) => ({ type: "Feature", id: i, properties: { i, ad: s[0], a3: s[2], mz: s[9], bk: s[8], n: s[6] }, geometry: { type: "Point", coordinates: [s[4], s[5]] } })) } });
      m.addSource("bolge-nokta", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      for (const id of ["rota", "lojistik-liman", "lojistik-bogaz", "arastirma", "finans", "secim-nokta"]) m.addSource(id, { type: "geojson", data: { type: "FeatureCollection", features: [] } });

      // ---- fiziksel zemin (Natural Earth): batimetri, ağ, göl, nehir, kent — ölçeğe göre belirir ----
      const bos = { type: "FeatureCollection", features: [] } as any;
      for (const [id, tol] of [["batimetri", 1.2], ["gol", 0.6], ["nehir", 0.6], ["fiz-etiket", 0.375]] as const) {
        m.addSource(id, { type: "geojson", data: bos, tolerance: tol, buffer: 32 } as any);
        getir(`geo/fiz/${id === "fiz-etiket" ? "etiket_fiz" : id}.json`).then((d) => (m.getSource(id) as GeoJSONSource)?.setData(d)).catch(() => undefined);
      }
      m.addSource("agi", { type: "geojson", data: aglar() as any });
      m.addSource("kent", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
      m.addLayer({ id: "batimetri", type: "fill", source: "batimetri", paint: { "fill-antialias": false,
        "fill-color": ["match", ["get", "d"], 200, T.deniz[1], 1000, T.deniz[2], 5000, T.deniz[4], T.deniz[0]], "fill-opacity": Z(5.5, 1, 7, 0) } });   // kaba batimetri yakın ölçekte söner
      m.addLayer({ id: "agi", type: "line", source: "agi", paint: { "line-color": ["case", ["get", "ana"], "#1f5568", "#123447"], "line-width": ["case", ["get", "ana"], 0.9, 0.5],
        "line-opacity": ["interpolate", ["linear"], ["zoom"], 0, 0.9, 5, 0.35, 7, 0] } });
      m.addSource("ulke10", { type: "geojson", data: { type: "FeatureCollection", features: [] }, promoteId: "a3", tolerance: 0.2 } as any);
      m.addLayer({ id: "ulke-dolgu", type: "fill", source: "ulkeler", paint: { "fill-color": DOLGU_RENK, "fill-opacity": DOLGU.duz.kaba } });
      // yakın ölçek kara zemini: denizden ayrışan opak ton; makro rengi üstüne yarı saydam biner
      m.addLayer({ id: "ulke10-zemin", type: "fill", source: "ulke10", minzoom: 5, paint: { "fill-color": Z(6, "#1e343b", 9, "#22383c"), "fill-opacity": Z(5.5, 0, 6.5, 1) } });
      m.addLayer({ id: "ulke10-dolgu", type: "fill", source: "ulke10", minzoom: 5, paint: { "fill-color": DOLGU_RENK, "fill-opacity": DOLGU.duz.ince } });
      // göl, kent ışıması, nehir: ülke dolgusunun üstünde, sınırların altında
      m.addLayer({ id: "kent", type: "fill", source: "kent", minzoom: 6, paint: { "fill-color": "#f2b25c", "fill-opacity": ["interpolate", ["linear"], ["zoom"], 5, 0.12, 9, 0.28] } });
      m.addLayer({ id: "gol", type: "fill", source: "gol", minzoom: 2.5, filter: ["<=", ["get", "mz"], ["+", ["zoom"], 1.5]], paint: { "fill-color": T.deniz[1], "fill-outline-color": "#1d5a6e" } });
      m.addLayer({ id: "nehir", type: "line", source: "nehir", minzoom: 2.8, filter: ["<=", ["get", "mz"], ["+", ["zoom"], 0.5]], layout: { "line-cap": "round", "line-join": "round" },
        paint: { "line-color": "#1f6a84", "line-width": ["interpolate", ["exponential", 1.5], ["zoom"], 2, 0.4, 6, 1.2, 10, 2.6], "line-opacity": 0.85 } });
      m.addLayer({ id: "ulke-veriyok", type: "fill", source: "ulkeler", filter: ["==", ["get", "a3"], "__yok__"], paint: { "fill-color": "#1a2430", "fill-opacity": 0.9 } });
      m.addLayer({ id: "ulke-cizgi", type: "line", source: "ulkeler", paint: { "line-color": CIZGI_RENK, "line-width": CIZGI_EN, "line-opacity": Z(5.5, 1, 6.5, 0) } });
      m.addLayer({ id: "ulke10-cizgi", type: "line", source: "ulke10", minzoom: 5, layout: { "line-join": "round" }, paint: { "line-color": CIZGI_RENK, "line-width": CIZGI_EN, "line-opacity": Z(5.5, 0, 6.5, 1) } });
      m.addLayer({ id: "ulke-parilti", type: "line", source: "ulke10", filter: ["==", ["get", "a3"], "__yok__"], paint: { "line-color": T.vurgu, "line-width": 8, "line-blur": 6, "line-opacity": 0.45 } });
      m.addLayer({ id: "bolge-dolgu", type: "fill", source: "bolge", paint: { "fill-color": ["case", ["boolean", ["feature-state", "secili"], false], "#1a5560", ["boolean", ["feature-state", "hover"], false], "#14394a", "#0f2b38"], "fill-opacity": 0.55 } });
      m.addLayer({ id: "bolge-cizgi", type: "line", source: "bolge", paint: { "line-color": "#3f7a8f", "line-width": 0.7, "line-dasharray": [2, 1] } });
      m.addLayer({ id: "rota", type: "line", source: "rota", layout: { "line-cap": "round" }, paint: { "line-color": ["match", ["get", "akis"], "ithalat", "#39a7ff", "ag", "#2de2c5", "#3ddc84"], "line-width": ["get", "w"], "line-opacity": ["match", ["get", "akis"], "ag", 0.45, 0.75] } });
      m.addLayer({ id: "fiz-deniz", type: "symbol", source: "fiz-etiket", filter: ["all", ["match", ["get", "tur"], ["ocean", "sea", "gulf", "bay", "strait", "channel", "sound", "lagoon", "fjord", "inlet", "reef"], true, false], ["<=", ["get", "ml"], ["+", ["zoom"], 1.2]]],
        layout: { "text-field": ["get", "ad"], "text-font": ["Noto Sans Regular"], "text-size": ["match", ["get", "tur"], "ocean", 14, 11], "text-letter-spacing": ["match", ["get", "tur"], "ocean", 0.4, 0.15], "text-max-width": 8, "text-transform": ["match", ["get", "tur"], "ocean", "uppercase", "none"] },
        paint: { "text-color": "#3f86a3", "text-halo-color": T.deniz[3], "text-halo-width": 1 } });
      m.addLayer({ id: "fiz-kara", type: "symbol", source: "fiz-etiket", filter: ["all", ["match", ["get", "tur"], ["range/mtn", "desert", "plateau", "plain", "basin", "valley", "peninsula", "tundra", "wetlands", "foothills", "delta", "isthmus", "pen/cape", "coast", "geoarea", "lowland", "gorge"], true, false], ["<=", ["get", "ml"], ["+", ["zoom"], 0.8]]],
        layout: { "text-field": ["get", "ad"], "text-font": ["Noto Sans Regular"], "text-size": ["interpolate", ["linear"], ["zoom"], 2, 10, 6, 12.5], "text-letter-spacing": 0.25, "text-transform": "uppercase", "text-max-width": 9 },
        paint: { "text-color": ["match", ["get", "tur"], "range/mtn", "#a08566", "desert", "#b8a06a", "#7d9488"], "text-halo-color": "#081820", "text-halo-width": 1, "text-opacity": 0.85 } });
      m.addLayer({ id: "fiz-zirve", type: "symbol", source: "fiz-etiket", minzoom: 4, filter: ["all", ["==", ["get", "tur"], "zirve"], ["<=", ["get", "ml"], ["+", ["zoom"], 1]]],
        layout: { "text-field": ["concat", "▲ ", ["get", "ad"], "\n", ["to-string", ["get", "yuk"]], " m"], "text-font": ["Noto Sans Regular"], "text-size": 10.5, "text-optional": true, "text-max-width": 10 },
        paint: { "text-color": "#c9a77a", "text-halo-color": "#081820", "text-halo-width": 1.2 } });
      m.addLayer({ id: "ulke-etiket", type: "symbol", source: "ulke-etiket", filter: ["<=", ["get", "rank"], ["+", ["zoom"], 1.6]],
        layout: { "text-field": ["get", "ad"], "text-font": ["Noto Sans Medium"], "text-size": ["interpolate", ["linear"], ["zoom"], 1, ["case", ["<=", ["get", "rank"], 2], 12, 9.5], 5, ["case", ["<=", ["get", "rank"], 3], 17, 13]],
          "text-transform": "uppercase", "text-letter-spacing": 0.12, "text-max-width": 7 },
        paint: { "text-color": "#9cc0d2", "text-halo-color": "#04121b", "text-halo-width": 1.6, "text-opacity": ["interpolate", ["linear"], ["zoom"], 6, 1, 8, 0.35] } });
      m.addLayer({ id: "bolge-etiket", type: "symbol", source: "bolge-nokta", minzoom: 4.5, layout: { "text-field": ["get", "ad"], "text-font": ["Noto Sans Regular"], "text-size": 11, "text-max-width": 8 },
        paint: { "text-color": "#6f98aa", "text-halo-color": "#04121b", "text-halo-width": 1.2 } });
      m.addLayer({ id: "sehir-isik", type: "circle", source: "sehirler", maxzoom: 6.5, filter: ["all", ["<=", ["get", "mz"], ["+", ["zoom"], 0.5]], [">=", ["get", "n"], 1500000]],
        paint: { "circle-radius": ["interpolate", ["linear"], ["zoom"], 1, ["interpolate", ["linear"], ["sqrt", ["get", "n"]], 1200, 4, 6000, 13], 5, ["interpolate", ["linear"], ["sqrt", ["get", "n"]], 1200, 8, 6000, 25]], "circle-color": "#ffc46b", "circle-blur": 1,
          "circle-opacity": ["interpolate", ["linear"], ["zoom"], 1, 0.38, 5.5, 0.2, 6.5, 0], "circle-pitch-alignment": "map" } });
      m.addLayer({ id: "sehir-nokta", type: "circle", source: "sehirler", filter: ["<=", ["get", "mz"], ["+", ["zoom"], 0.5]],
        paint: { "circle-radius": ["case", [">=", ["get", "bk"], 2], 4.5, 2.8], "circle-color": ["case", [">=", ["get", "bk"], 2], "#f5d06b", "#c6d8e2"], "circle-stroke-color": "#04121b", "circle-stroke-width": 1 } });
      m.addLayer({ id: "sehir-etiket", type: "symbol", source: "sehirler", filter: ["<=", ["get", "mz"], ["+", ["zoom"], 0.2]],
        layout: { "text-field": ["get", "ad"], "text-font": ["Noto Sans Regular"], "text-size": ["case", [">=", ["get", "bk"], 2], 13, 11.5], "text-offset": [0, 0.9], "text-anchor": "top", "text-optional": true },
        paint: { "text-color": "#d7e6ee", "text-halo-color": "#04121b", "text-halo-width": 1.3 } });
      m.addLayer({ id: "lojistik-bogaz", type: "circle", source: "lojistik-bogaz", paint: { "circle-radius": ["interpolate", ["linear"], ["get", "gemi"], 0, 4, 100, 9, 400, 14], "circle-color": "#f5b14a", "circle-opacity": 0.75, "circle-stroke-color": "#ffe1a8", "circle-stroke-width": 1 } });
      m.addLayer({ id: "lojistik-liman", type: "circle", source: "lojistik-liman", paint: { "circle-radius": 6, "circle-color": "#39a7ff", "circle-stroke-color": "#cfe8ff", "circle-stroke-width": 1.2 } });
      m.addLayer({ id: "lojistik-etiket", type: "symbol", source: "lojistik-bogaz", minzoom: 2.2, layout: { "text-field": ["get", "ad"], "text-font": ["Noto Sans Regular"], "text-size": 10.5, "text-offset": [0, 1.2], "text-anchor": "top", "text-optional": true }, paint: { "text-color": "#f5d08a", "text-halo-color": "#04121b", "text-halo-width": 1.2 } });
      m.addLayer({ id: "arastirma", type: "circle", source: "arastirma", paint: { "circle-radius": ["interpolate", ["linear"], ["get", "n"], 1, 7, 30, 18], "circle-color": "#2de2c5", "circle-opacity": 0.25, "circle-stroke-color": "#2de2c5", "circle-stroke-width": 1.5 } });
      m.addLayer({ id: "arastirma-etiket", type: "symbol", source: "arastirma", layout: { "text-field": ["to-string", ["get", "n"]], "text-font": ["Noto Sans Medium"], "text-size": 11, "text-allow-overlap": true }, paint: { "text-color": "#bff7ee" } });
      m.addLayer({ id: "finans", type: "circle", source: "finans", paint: { "circle-radius": 8, "circle-color": "#b48cff", "circle-opacity": 0.35, "circle-stroke-color": "#d8c4ff", "circle-stroke-width": 1.5 } });
      m.addLayer({ id: "secim-nokta", type: "circle", source: "secim-nokta", paint: { "circle-radius": 9, "circle-color": "rgba(0,0,0,0)", "circle-stroke-color": RENK_SECIM, "circle-stroke-width": 2.5 } });

      // ---------- etkileşim ----------
      let hoverU: string | null = null, hoverB: string | number | null = null;
      const pop = new maplibregl.Popup({ closeButton: false, closeOnClick: false, offset: 10 });
      for (const katman of ["ulke-dolgu", "ulke10-dolgu"]) {
      m.on("mousemove", katman, (e) => {
        const f = e.features?.[0]; if (!f) return;
        const a3 = f.properties!.a3 as string;
        if (hoverU !== a3) { if (hoverU) durum(m, hoverU, { hover: false }); hoverU = a3; durum(m, a3, { hover: true }); }
        m.getCanvas().style.cursor = "pointer";
        const mk = m.getFeatureState({ source: "ulkeler", id: a3 }).ham;
        const kt = pRef.current.katman;
        const tahmin = Number(kt.makroYil) >= (pRef.current.kuresel?.weo?.bu_yil || new Date().getFullYear());
        pop.setLngLat(e.lngLat).setHTML(`<b>${geo.current.ulkeOz?.[a3]?.ad || a3}</b>${kt.makro ? `<br>${kt.makroGosterge === "NGDP_RPCH" ? "Reel büyüme" : "Enflasyon"} ${kt.makroYil}: ${mk === undefined || mk === null ? "veri yok" : "%" + Number(mk).toLocaleString("tr-TR")}<br><span style="opacity:.65">IMF WEO · ${tahmin ? "tahmin" : "IMF derlemesi"}</span>` : ""}`).addTo(m);
      });
      m.on("mouseleave", katman, () => { if (hoverU) durum(m, hoverU, { hover: false }); hoverU = null; m.getCanvas().style.cursor = ""; pop.remove(); });
      }
      m.on("mousemove", "bolge-dolgu", (e) => {
        const f = e.features?.[0]; if (!f) return;
        if (hoverB !== f.id) { if (hoverB !== null) m.setFeatureState({ source: "bolge", id: hoverB }, { hover: false }); hoverB = f.id as any; m.setFeatureState({ source: "bolge", id: hoverB! }, { hover: true }); }
      });
      m.on("mouseleave", "bolge-dolgu", () => { if (hoverB !== null) m.setFeatureState({ source: "bolge", id: hoverB }, { hover: false }); hoverB = null; });
      for (const id of ["sehir-nokta", "lojistik-liman", "lojistik-bogaz", "arastirma", "finans"]) {
        m.on("mouseenter", id, () => (m.getCanvas().style.cursor = "pointer"));
        m.on("mouseleave", id, () => (m.getCanvas().style.cursor = ""));
      }
      m.on("click", (e) => {
        const katmanlar = ["lojistik-bogaz", "lojistik-liman", "finans", "arastirma", "sehir-nokta", "bolge-dolgu", "ulke10-dolgu", "ulke-dolgu"].filter((l) => m.getLayer(l));
        const fs = m.queryRenderedFeatures(e.point, { layers: katmanlar });
        if (!fs.length) return;
        const f = fs[0]; const G = geo.current;
        const ulkeBilgi = (a3: string) => G.ulkeOz![a3] || { ad: a3, kita: "" };
        if (f.layer.id === "lojistik-bogaz" || f.layer.id === "lojistik-liman") {
          const c = (f.geometry as any).coordinates;
          pRef.current.onSecim({ tur: "nokta", alt: f.layer.id === "lojistik-bogaz" ? "bogaz" : "liman", ad: f.properties!.ad, lon: c[0], lat: c[1], a3: f.properties!.a3 });
        } else if (f.layer.id === "sehir-nokta") {
          const s = G.sehir.veri[f.properties!.i]; const u = ulkeBilgi(s[2]);
          pRef.current.onSecim({ tur: "sehir", a3: s[2], ad: s[0], il: s[3], lon: s[4], lat: s[5], ulkeAd: u.ad, kita: u.kita, nufus: s[6], wikidata: s[10], baskent: s[8] });
        } else if (f.layer.id === "bolge-dolgu") {
          const u = ulkeBilgi(bolgeA3.current!);
          pRef.current.onSecim({ tur: "bolge", a3: bolgeA3.current!, kod: f.properties!.kod, ad: f.properties!.ad, ulkeAd: u.ad, kita: u.kita });
        } else {
          const a3 = f.properties!.a3; const u = ulkeBilgi(a3);
          pRef.current.onSecim({ tur: "ulke", a3, ad: u.ad, kita: u.kita });
        }
      });
      let kentYuklendi = false;
      for (const ev of ["mousedown", "touchstart", "wheel", "dragstart"]) m.on(ev as any, () => (donus.current.son = Date.now()));
      m.on("movestart", (e: any) => { if (!e.donus) donus.current.son = Date.now(); });   // programlı uçuşlar da dönüşü erteler
      // kare hızı ölçümü: her kullanıcı hareketinde (otomatik dönüş hariç) ortalama kare/sn
      let olcum: { t: number; n: number } | null = null, dusuk = 0;
      m.on("movestart", (e: any) => { if (e.donus) return; olcum = { t: performance.now(), n: 0 }; const say = () => { if (!olcum) return; olcum.n++; requestAnimationFrame(say); }; requestAnimationFrame(say); });
      m.on("moveend", () => {
        if (!olcum) return; const sure = (performance.now() - olcum.t) / 1000; const fps = sure > 0.4 ? olcum.n / sure : null; olcum = null;
        if (fps === null) return; fpsSon.current = Math.round(fps);
        dusuk = fps < 28 ? dusuk + 1 : 0;
        const i = KALITE_SIRA.indexOf(otoKalite.current);
        if (dusuk >= 2 && i > 0 && kaliteSecimi(pRef.current.katman) === "otomatik") { dusuk = 0; otoKalite.current = KALITE_SIRA[i - 1]; otoDustu.current = true; try { sessionStorage.setItem("atlas.otoKalite", otoKalite.current); } catch { /* */ } ayrintiUygula(); setKaliteSurum((x) => x + 1); }
        else pRef.current.onKalite?.({ efektif: efektifKalite(), fps: fpsSon.current, neden: nedenMetni(), doku: dokuVar.current });
      });
      m.on("moveend", () => inceYukle());
      m.on("zoomend", () => { pRef.current.onOlcek(m.getZoom()); if (!kentYuklendi && m.getZoom() >= 6) { kentYuklendi = true; getir("geo/fiz/kent.json").then((d) => (m.getSource("kent") as GeoJSONSource).setData(d)); } });
      // uydu dokusu (NASA, kamu malı): yalnız atlas-doku dalı yayında varsa, haritayı bekletmeden arka planda eklenir; yoksa düz vektör zemin kalır
      getir("doku/KAYNAK.json").then((kd: any) => {
        const kaynakEkle = (id: string) => m.addSource(id, { type: "raster", tiles: [new URL(`doku/${id}/{z}/{x}/{y}.webp`, location.href).href.replace(/%7B/g, "{").replace(/%7D/g, "}")], tileSize: 256, maxzoom: kd.zmax ?? 5 } as any);
        kaynakEkle("gunduz"); kaynakEkle("gece");
        m.addLayer({ id: "gunduz", type: "raster", source: "gunduz", layout: { visibility: "none" }, paint: { "raster-saturation": -0.35, "raster-contrast": 0.18, "raster-brightness-max": 0.5, "raster-brightness-min": 0.015,
          "raster-hue-rotate": 8, "raster-fade-duration": 200, "raster-opacity": ["interpolate", ["linear"], ["zoom"], 5.5, 1, 7.5, 0] } } as any, "agi");
        m.addLayer({ id: "gece", type: "raster", source: "gece", layout: { visibility: "none" }, paint: { "raster-fade-duration": 200, "raster-brightness-max": 1, "raster-saturation": 0.1,
          "raster-opacity": ["interpolate", ["linear"], ["zoom"], 1, 1, 5, 0.9, 7, 0], "raster-contrast": 0.25 } } as any, "kent");
        dokuVar.current = true; ayrintiUygula();
      }).catch(() => { dokuVar.current = false; });
      if (p.kureBaslangic) donusBaslat(m);
      setHazir(true); pRef.current.onOlcek(m.getZoom()); (window as any).__atlasHazir = true;
    });
    return () => { yay.current?.kaldir(); m.remove(); };
  }, []);
  const [kaliteSurum, setKaliteSurum] = useState(0);

  // ---------- seçim ve bölge yükleme ----------
  const oncekiSecili = useRef<{ u?: string; b?: string }>({});
  useEffect(() => {
    const m = mRef.current; if (!m || !hazir) return;
    const s = p.secim;
    const a3 = s.tur === "ulke" || s.tur === "bolge" || s.tur === "sehir" ? s.a3 : s.tur === "nokta" ? s.a3 : undefined;
    if (oncekiSecili.current.u && oncekiSecili.current.u !== a3) durum(m, oncekiSecili.current.u, { secili: false });
    if (a3) durum(m, a3, { secili: true });
    m.setFilter("ulke-parilti", ["==", ["get", "a3"], a3 || "__yok__"]); inceYukle();
    oncekiSecili.current.u = a3;
    // bölgeler: seçili ülkenin il/eyaletleri (yalnız ülke ölçeğinde ve altında)
    const yuklenecek = p.katman.bolgeler && a3 ? a3 : null;
    if (yuklenecek !== bolgeA3.current) {
      bolgeA3.current = yuklenecek;
      const src = m.getSource("bolge") as GeoJSONSource;
      const nokta = m.getSource("bolge-nokta") as GeoJSONSource; const bos = { type: "FeatureCollection", features: [] } as any;
      if (!yuklenecek) { src.setData(bos); nokta.setData(bos); }
      else getir(`geo/bolge/${yuklenecek}.json`).then((d: any) => {
        if (bolgeA3.current !== yuklenecek) return; src.setData(d);
        nokta.setData({ type: "FeatureCollection", features: d.features.filter((f: any) => f.properties.lx != null).map((f: any) => ({ type: "Feature", properties: { ad: f.properties.ad }, geometry: { type: "Point", coordinates: [f.properties.lx, f.properties.ly] } })) });
      }).catch(() => { src.setData(bos); nokta.setData(bos); });
    }
    const bkod = s.tur === "bolge" ? s.kod : undefined;
    if (oncekiSecili.current.b && oncekiSecili.current.b !== bkod) try { m.setFeatureState({ source: "bolge", id: oncekiSecili.current.b }, { secili: false }); } catch { /* */ }
    if (bkod) try { m.setFeatureState({ source: "bolge", id: bkod }, { secili: true }); } catch { /* */ }
    oncekiSecili.current.b = bkod;
    (m.getSource("secim-nokta") as GeoJSONSource).setData({ type: "FeatureCollection", features: (s.tur === "sehir" || s.tur === "nokta") ? [{ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: [s.lon, s.lat] } }] : [] });
  }, [p.secim, hazir, p.katman.bolgeler]);

  // ---------- katmanlar ----------
  useEffect(() => {
    const m = mRef.current; if (!m || !hazir) return;
    const K = p.katman, G = geo.current;
    const gor = (id: string, v: boolean) => m.getLayer(id) && m.setLayoutProperty(id, "visibility", v ? "visible" : "none");
    gor("sehir-nokta", K.sehirler); gor("sehir-etiket", K.sehirler);
    gor("bolge-dolgu", K.bolgeler); gor("bolge-cizgi", K.bolgeler); gor("bolge-etiket", K.bolgeler);
    // makro: IMF WEO (gerçek tahmin verisi); verisi olmayan ülke boş (makro=null) kalır, sıfır yazılmaz
    for (const f of G.ulkeler.features) durum(m, f.properties.a3, { makro: null, ham: null });   // removeFeatureState durumsuz öğede MapLibre hatası verir
    if (K.makro && p.kuresel?.weo) {
      const W = p.kuresel.weo.ulke;
      for (const f of G.ulkeler.features) {
        const v = W[f.properties.iso]?.[K.makroGosterge]?.[K.makroYil] ?? W[f.properties.a3]?.[K.makroGosterge]?.[K.makroYil];
        // renk ölçeği tek: büyümede yüksek = turkuaz; enflasyonda düşük = turkuaz (renk değeri dönüştürülür, ham değer ayrı tutulur)
        if (v !== undefined && v !== null) durum(m, f.properties.a3, { makro: K.makroGosterge === "PCPIPCH" ? -Math.min(v, 60) / 4 + 6 : v, ham: v });
      }
    }
    // ticaret: Türkiye ↔ ortak (Comtrade örneklemi), yalnız doğrulanmış ilişki (kayıt var)
    const rota: any[] = [], yaylar: Yay3[] = [];
    if (K.ticaret && p.ticaret?.ortaklar) {
      const tr = G.ulkeOz!["TUR"]; const maks = Math.max(...p.ticaret.ortaklar.map((o: any) => o.deger_usd));
      for (const o of p.ticaret.ortaklar.slice(0, 40)) {
        const a3 = G.n3![String(o.m49)]; const u = a3 && G.ulkeOz![a3]; if (!u || a3 === "TUR") continue;
        const c = o.akis === "ithalat" ? egri([u.lx, u.ly], [tr.lx, tr.ly]) : egri([tr.lx, tr.ly], [u.lx, u.ly]);
        rota.push({ type: "Feature", properties: { akis: o.akis, w: 0.8 + 5 * Math.sqrt(o.deger_usd / maks), ad: u.ad, deger: o.deger_usd }, geometry: { type: "LineString", coordinates: c } });
        yaylar.push({ ad: u.ad, a3, akis: o.akis, deger: o.deger_usd, yil: p.ticaret.yil, a: o.akis === "ithalat" ? [u.lx, u.ly] : [tr.lx, tr.ly], b: o.akis === "ithalat" ? [tr.lx, tr.ly] : [u.lx, u.ly] });
      }
    }
    // küresel ticaret ağı: UN Comtrade, büyük ekonomilerin en büyük ihracat ortakları (değere göre ilk N; kaliteye göre)
    if (K.ticaretAg && p.ticaretAg?.akislar) {
      const n = [0, 60, 120, 270][KALITE_SIRA.indexOf(efektifKalite())];   // düşük kalitede küresel ağ çizilmez (performans)
      for (const f of [...p.ticaretAg.akislar].sort((x: any, y: any) => y.v - x.v).slice(0, n)) {
        const r = G.ulkeOz![f.r], q = G.ulkeOz![f.p]; if (!r || !q || f.r === f.p) continue;
        const ag = { ad: q.ad, a3: f.p, r: f.r, akis: "ag" as const, deger: f.v, yil: p.ticaretAg.yil, a: [r.lx, r.ly] as [number, number], b: [q.lx, q.ly] as [number, number],
          baslik: `${r.ad} → ${q.ad}`, kaynak: "UN Comtrade · bildiren ülke beyanı (FOB)" };
        yaylar.push(ag); rota.push({ type: "Feature", properties: { akis: "ag", w: 0.5 + 3 * Math.sqrt(f.v / 5.3e11), ad: q.ad, deger: f.v }, geometry: { type: "LineString", coordinates: egri(ag.a, ag.b) } });
      }
    }
    // yüksek/ultra: 3B yaylar (deck.gl, ihtiyaç anında yüklenir); düşük/orta: düz çizgi
    const ki = KALITE_SIRA.indexOf(efektifKalite()), uc = ki >= 2 && yaylar.length > 0;
    (m.getSource("rota") as GeoJSONSource).setData({ type: "FeatureCollection", features: uc ? [] : rota });
    const secA3 = p.secim.tur === "ulke" || p.secim.tur === "bolge" || p.secim.tur === "sehir" ? p.secim.a3 : null;
    if (uc) import("./Yaylar").then(({ YayKatmani, yayYolu }) => {
      if (!mRef.current) return;
      if (!yay.current) yay.current = new YayKatmani(m, (y) => { const u = geo.current.ulkeOz![y.a3]; pRef.current.onSecim({ tur: "ulke", a3: y.a3, ad: u?.ad || y.ad, kita: u?.kita || "" }); });
      yay.current.ayarla(yaylar.map((y) => ({ ...y, yol: y.akis === "ag" ? yayYolu(y.a, y.b, 64, 0.1, 1.1e6) : yayYolu(y.a, y.b) })), ki >= 3 ? 4 : 2, secA3);
    }).catch(() => (m.getSource("rota") as GeoJSONSource).setData({ type: "FeatureCollection", features: rota }));
    else if (yay.current) yay.current.ayarla([], 0, null);
    // lojistik: PortWatch limanları ve boğazları
    const lim: any[] = [], bog: any[] = [];
    if (K.lojistik && p.kuresel) {
      for (const l of p.kuresel.liman?.son || []) { const k = LIMAN_KOORD[l.ad]; if (k) lim.push({ type: "Feature", properties: { ad: l.ad, a3: l.ulke }, geometry: { type: "Point", coordinates: k } }); }
      for (const [ad, seri] of Object.entries<any>(p.kuresel.bogaz?.seri || {})) {
        const k = BOGAZ_KOORD[ad]; const son = seri[seri.length - 1];
        if (k) bog.push({ type: "Feature", properties: { ad, gemi: son?.gemi_toplam ?? 0 }, geometry: { type: "Point", coordinates: k } });
      }
    }
    (m.getSource("lojistik-liman") as GeoJSONSource).setData({ type: "FeatureCollection", features: lim });
    (m.getSource("lojistik-bogaz") as GeoJSONSource).setData({ type: "FeatureCollection", features: bog });
    // araştırmalar: sicil alan etiketindeki ülke kodu (ISO2); GLOBAL/KURESEL/EM coğrafi değil → haritada gösterilmez
    const ar: any[] = [];
    if (K.arastirma && p.deneyler?.sicil) {
      const say: Record<string, number> = {};
      for (const r of p.deneyler.sicil) { const u = r._alan?.ulke; if (!u) continue; for (const k of String(u).split("+")) { const a3 = G.a2![k.split("-")[0]]; if (a3) say[a3] = (say[a3] || 0) + 1; } }
      for (const [a3, n] of Object.entries(say)) { const u = G.ulkeOz![a3]; ar.push({ type: "Feature", properties: { a3, n, ad: u.ad }, geometry: { type: "Point", coordinates: [u.lx, u.ly] } }); }
    }
    (m.getSource("arastirma") as GeoJSONSource).setData({ type: "FeatureCollection", features: ar });
    // finans: bağlı gerçek finansal seri kaynakları olan ülkeler (Türkiye raporu; ABD FRED serileri)
    const fn: any[] = [];
    if (false && K.finans) {   // kaldırıldı (8 Ara): yalnız iki ülkede kaynak işareti; veri değil, karmaşa yaratıyordu
      if (p.turkiye) fn.push({ type: "Feature", properties: { a3: "TUR", ad: "Türkiye erken uyarı" }, geometry: { type: "Point", coordinates: [G.ulkeOz!.TUR.lx + 1.5, G.ulkeOz!.TUR.ly + 1.2] } });
      if (p.turkiye?.son_degerler) fn.push({ type: "Feature", properties: { a3: "USA", ad: "FRED serileri" }, geometry: { type: "Point", coordinates: [G.ulkeOz!.USA.lx, G.ulkeOz!.USA.ly + 3] } });
    }
    (m.getSource("finans") as GeoJSONSource).setData({ type: "FeatureCollection", features: fn });
    ayrintiUygula();
  }, [p.katman, hazir, p.kuresel, p.ticaret, p.deneyler, p.turkiye, kaliteSurum, p.secim, p.ticaretAg]);

  // ---------- dış API ----------
  useImperativeHandle(ref, () => ({
    odakla(s: Secim, anim = true) {
      const m = mRef.current; if (!m) return; const G = geo.current; donus.current.son = Date.now();
      const sagPay = p.cekmeceAcik && window.innerWidth > 820 && window.innerWidth <= 1100 ? 420 : 40,   // >1100 px: harita alanı zaten panelin solunda (CSS)
        altPay = window.innerWidth <= 820 && p.cekmeceAcik ? window.innerHeight * 0.45 : 40;
      const pad = { top: 60, left: 40, right: sagPay, bottom: altPay };
      const sure = anim ? 1100 : 0;
      if (s.tur === "dunya") m.flyTo({ center: [25, 25], zoom: window.innerWidth < 820 ? 0.9 : 1.6, duration: sure });
      else if (s.tur === "kita") m.fitBounds(s.kutu as any, { padding: pad, duration: sure });
      else if (s.tur === "ulke") { const k = KUTU_DUZELT[s.a3] || G.kutu?.[s.a3]; if (k) m.fitBounds(k as any, { padding: pad, duration: sure, maxZoom: 7 }); }
      else if (s.tur === "bolge") {
        getir(`geo/bolge/${s.a3}.json`).then((d: any) => {
          const f = d.features.find((x: any) => x.properties.kod === s.kod); if (!f) return;
          const k = [180, 90, -180, -90]; const gez = (c: any) => typeof c[0] === "number" ? (k[0] = Math.min(k[0], c[0]), k[1] = Math.min(k[1], c[1]), k[2] = Math.max(k[2], c[0]), k[3] = Math.max(k[3], c[1])) : c.forEach(gez);
          gez(f.geometry.coordinates); m.fitBounds(k as any, { padding: pad, duration: sure, maxZoom: 9 });
        });
      } else if (s.tur === "sehir" || s.tur === "nokta") m.flyTo({ center: [s.lon, s.lat], zoom: Math.max(m.getZoom(), s.tur === "sehir" ? 8.5 : 5.5), duration: sure, padding: pad, curve: 1.5 });
    },
    kamera() { const m = mRef.current; if (!m) return null; const c = m.getCenter();
      return { merkez: [+c.lng.toFixed(4), +c.lat.toFixed(4)], zoom: +m.getZoom().toFixed(2), yon: +m.getBearing().toFixed(1), egim: +m.getPitch().toFixed(1), kure: m.getProjection()?.type === "globe" }; },
    kameraUygula(k: Kamera) { const m = mRef.current; if (!m) return; m.flyTo({ center: k.merkez, zoom: k.zoom, bearing: k.yon, pitch: k.egim, duration: 1200, curve: 1.6 }); },
    kure(acik: boolean) {
      const m = mRef.current; if (!m) return;
      m.setProjection({ type: acik ? "globe" : "mercator" });
      if (acik) {
        (m as any).setSky?.(GOK);
        if (m.getZoom() < 2.2) m.easeTo({ zoom: 2.2, duration: 900 });
        donusBaslat(m);
      } else donus.current.acik = false;
      setTimeout(() => yay.current?.yenile(), 0);
    },
  }), [p.cekmeceAcik]);

  return <div ref={kap} className="harita" aria-label="Etkileşimli dünya haritası" />;
});

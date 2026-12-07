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

export interface KatmanDurum { makro: boolean; makroGosterge: "NGDP_RPCH" | "PCPIPCH"; makroYil: string; finans: boolean; ticaret: boolean; lojistik: boolean;
  enerji: boolean; mevzuat: boolean; jeopolitik: boolean; risk: boolean; arastirma: boolean; sehirler: boolean; bolgeler: boolean }

export interface HaritaApi { odakla: (s: Secim, anim?: boolean) => void; kure: (acik: boolean) => void; }

const KUTU_DUZELT: Record<string, number[]> = { RUS: [27, 41, 180, 78], USA: [-125, 24, -66, 50], FJI: [176.8, -19.3, 180, -16], KIR: [-175, -12, -150, 5], NZL: [166, -47.5, 179, -34] };
const RENK_ULKE = "#0f2230", RENK_SINIR = "#2b5468", RENK_SECIM = "#2de2c5";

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

export interface HaritaProps {
  katman: KatmanDurum; secim: Secim; onSecim: (s: Secim) => void; onOlcek: (z: number) => void; cekmeceAcik: boolean;
  kuresel: any; ticaret: any; deneyler: any; turkiye: any;
}

export const Harita = forwardRef<HaritaApi, HaritaProps>(function Harita(p, ref) {
  const kap = useRef<HTMLDivElement>(null);
  const mRef = useRef<MLMap | null>(null);
  const [hazir, setHazir] = useState(false);
  const geo = useRef<{ ulkeler?: any; kutu?: Record<string, number[]>; sehir?: any; ulkeOz?: Record<string, any>; n3?: Record<string, string>; a2?: Record<string, string> }>({});
  const pRef = useRef(p); pRef.current = p;
  const bolgeA3 = useRef<string | null>(null);

  // ---------- kurulum ----------
  useEffect(() => {
    const m = new maplibregl.Map({
      container: kap.current!, attributionControl: false, minZoom: 0.6, maxZoom: 13, center: [25, 30], zoom: 1.6, renderWorldCopies: false,
      style: { version: 8, glyphs: "glyphs/{fontstack}/{range}.pbf", sources: {}, layers: [{ id: "deniz", type: "background", paint: { "background-color": "#04121b" } }] } as any,
      dragRotate: true, touchPitch: false,
    });
    m.addControl(new maplibregl.AttributionControl({ compact: true, customAttribution: "Sınırlar: Natural Earth (kamu malı) · MapLibre" }), "bottom-right");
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

      m.addLayer({ id: "ulke-dolgu", type: "fill", source: "ulkeler", paint: {
        "fill-color": ["case", ["boolean", ["feature-state", "secili"], false], "#123b44",
          ["==", ["feature-state", "makro"], null], RENK_ULKE,
          ["interpolate", ["linear"], ["to-number", ["feature-state", "makro"]], -5, "#7a2531", 0, "#3a3f4a", 2, "#1d5a6b", 5, "#1f8f86", 8, "#2de2c5"]],
        "fill-opacity": ["case", ["boolean", ["feature-state", "hover"], false], 0.95, 0.85] } });
      m.addLayer({ id: "ulke-veriyok", type: "fill", source: "ulkeler", filter: ["==", ["get", "a3"], "__yok__"], paint: { "fill-color": "#1a2430", "fill-opacity": 0.9 } });
      m.addLayer({ id: "ulke-cizgi", type: "line", source: "ulkeler", paint: { "line-color": ["case", ["boolean", ["feature-state", "secili"], false], RENK_SECIM, RENK_SINIR],
        "line-width": ["interpolate", ["linear"], ["zoom"], 1, ["case", ["boolean", ["feature-state", "secili"], false], 1.8, 0.4], 5, ["case", ["boolean", ["feature-state", "secili"], false], 2.2, 1]] } });
      m.addLayer({ id: "bolge-dolgu", type: "fill", source: "bolge", paint: { "fill-color": ["case", ["boolean", ["feature-state", "secili"], false], "#1a5560", ["boolean", ["feature-state", "hover"], false], "#14394a", "#0f2b38"], "fill-opacity": 0.55 } });
      m.addLayer({ id: "bolge-cizgi", type: "line", source: "bolge", paint: { "line-color": "#3f7a8f", "line-width": 0.7, "line-dasharray": [2, 1] } });
      m.addLayer({ id: "rota", type: "line", source: "rota", layout: { "line-cap": "round" }, paint: { "line-color": ["case", ["==", ["get", "akis"], "ithalat"], "#39a7ff", "#3ddc84"], "line-width": ["get", "w"], "line-opacity": 0.75 } });
      m.addLayer({ id: "ulke-etiket", type: "symbol", source: "ulke-etiket", filter: ["<=", ["get", "rank"], ["+", ["zoom"], 1.6]],
        layout: { "text-field": ["get", "ad"], "text-font": ["Noto Sans Medium"], "text-size": ["interpolate", ["linear"], ["zoom"], 1, 10, 5, 14], "text-transform": "uppercase", "text-letter-spacing": 0.08, "text-max-width": 7 },
        paint: { "text-color": "#8fb2c4", "text-halo-color": "#04121b", "text-halo-width": 1.4 } });
      m.addLayer({ id: "bolge-etiket", type: "symbol", source: "bolge-nokta", minzoom: 4.5, layout: { "text-field": ["get", "ad"], "text-font": ["Noto Sans Regular"], "text-size": 11, "text-max-width": 8 },
        paint: { "text-color": "#6f98aa", "text-halo-color": "#04121b", "text-halo-width": 1.2 } });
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
      m.on("mousemove", "ulke-dolgu", (e) => {
        const f = e.features?.[0]; if (!f) return;
        const a3 = f.properties!.a3 as string;
        if (hoverU !== a3) { if (hoverU) m.setFeatureState({ source: "ulkeler", id: hoverU }, { hover: false }); hoverU = a3; m.setFeatureState({ source: "ulkeler", id: a3 }, { hover: true }); }
        m.getCanvas().style.cursor = "pointer";
        const mk = m.getFeatureState({ source: "ulkeler", id: a3 }).ham;
        const kt = pRef.current.katman;
        pop.setLngLat(e.lngLat).setHTML(`<b>${f.properties!.ad}</b>${kt.makro ? `<br>${kt.makroGosterge === "NGDP_RPCH" ? "Büyüme" : "Enflasyon"} ${kt.makroYil}: ${mk === undefined || mk === null ? "veri yok" : "%" + Number(mk).toLocaleString("tr-TR")}` : ""}`).addTo(m);
      });
      m.on("mouseleave", "ulke-dolgu", () => { if (hoverU) m.setFeatureState({ source: "ulkeler", id: hoverU }, { hover: false }); hoverU = null; m.getCanvas().style.cursor = ""; pop.remove(); });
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
        const katmanlar = ["lojistik-bogaz", "lojistik-liman", "finans", "arastirma", "sehir-nokta", "bolge-dolgu", "ulke-dolgu"].filter((l) => m.getLayer(l));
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
      m.on("zoomend", () => pRef.current.onOlcek(m.getZoom()));
      setHazir(true); pRef.current.onOlcek(m.getZoom()); (window as any).__atlasHazir = true;
    });
    return () => m.remove();
  }, []);

  // ---------- seçim ve bölge yükleme ----------
  const oncekiSecili = useRef<{ u?: string; b?: string }>({});
  useEffect(() => {
    const m = mRef.current; if (!m || !hazir) return;
    const s = p.secim;
    const a3 = s.tur === "ulke" || s.tur === "bolge" || s.tur === "sehir" ? s.a3 : s.tur === "nokta" ? s.a3 : undefined;
    if (oncekiSecili.current.u && oncekiSecili.current.u !== a3) m.setFeatureState({ source: "ulkeler", id: oncekiSecili.current.u }, { secili: false });
    if (a3) m.setFeatureState({ source: "ulkeler", id: a3 }, { secili: true });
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
    for (const f of G.ulkeler.features) m.setFeatureState({ source: "ulkeler", id: f.properties.a3 }, { makro: null, ham: null });   // removeFeatureState durumsuz öğede MapLibre hatası verir
    if (K.makro && p.kuresel?.weo) {
      const W = p.kuresel.weo.ulke;
      for (const f of G.ulkeler.features) {
        const v = W[f.properties.iso]?.[K.makroGosterge]?.[K.makroYil] ?? W[f.properties.a3]?.[K.makroGosterge]?.[K.makroYil];
        // renk ölçeği tek: büyümede yüksek = turkuaz; enflasyonda düşük = turkuaz (renk değeri dönüştürülür, ham değer ayrı tutulur)
        if (v !== undefined && v !== null) m.setFeatureState({ source: "ulkeler", id: f.properties.a3 }, { makro: K.makroGosterge === "PCPIPCH" ? -Math.min(v, 60) / 4 + 6 : v, ham: v });
      }
    }
    // ticaret: Türkiye ↔ ortak (Comtrade örneklemi), yalnız doğrulanmış ilişki (kayıt var)
    const rota: any[] = [];
    if (K.ticaret && p.ticaret?.ortaklar) {
      const tr = G.ulkeOz!["TUR"]; const maks = Math.max(...p.ticaret.ortaklar.map((o: any) => o.deger_usd));
      for (const o of p.ticaret.ortaklar.slice(0, 40)) {
        const a3 = G.n3![String(o.m49)]; const u = a3 && G.ulkeOz![a3]; if (!u || a3 === "TUR") continue;
        const c = o.akis === "ithalat" ? egri([u.lx, u.ly], [tr.lx, tr.ly]) : egri([tr.lx, tr.ly], [u.lx, u.ly]);
        rota.push({ type: "Feature", properties: { akis: o.akis, w: 0.8 + 5 * Math.sqrt(o.deger_usd / maks), ad: u.ad, deger: o.deger_usd }, geometry: { type: "LineString", coordinates: c } });
      }
    }
    (m.getSource("rota") as GeoJSONSource).setData({ type: "FeatureCollection", features: rota });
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
    if (K.finans) {
      if (p.turkiye) fn.push({ type: "Feature", properties: { a3: "TUR", ad: "Türkiye erken uyarı" }, geometry: { type: "Point", coordinates: [G.ulkeOz!.TUR.lx + 1.5, G.ulkeOz!.TUR.ly + 1.2] } });
      if (p.turkiye?.son_degerler) fn.push({ type: "Feature", properties: { a3: "USA", ad: "FRED serileri" }, geometry: { type: "Point", coordinates: [G.ulkeOz!.USA.lx, G.ulkeOz!.USA.ly + 3] } });
    }
    (m.getSource("finans") as GeoJSONSource).setData({ type: "FeatureCollection", features: fn });
  }, [p.katman, hazir, p.kuresel, p.ticaret, p.deneyler, p.turkiye]);

  // ---------- dış API ----------
  useImperativeHandle(ref, () => ({
    odakla(s: Secim, anim = true) {
      const m = mRef.current; if (!m) return; const G = geo.current;
      const sagPay = p.cekmeceAcik && window.innerWidth > 820 ? 420 : 40, altPay = window.innerWidth <= 820 && p.cekmeceAcik ? window.innerHeight * 0.45 : 40;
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
      } else if (s.tur === "sehir" || s.tur === "nokta") m.flyTo({ center: [s.lon, s.lat], zoom: Math.max(m.getZoom(), s.tur === "sehir" ? 8.5 : 5.5), duration: sure, padding: pad });
    },
    kure(acik: boolean) {
      const m = mRef.current; if (!m) return;
      m.setProjection({ type: acik ? "globe" : "mercator" });
      if (acik) { (m as any).setSky?.({ "sky-color": "#04121b", "horizon-color": "#0d3b4d", "fog-color": "#04121b", "atmosphere-blend": ["interpolate", ["linear"], ["zoom"], 0, 1, 5, 1, 7, 0] }); if (m.getZoom() < 2.2) m.easeTo({ zoom: 2.2, duration: 600 }); }
    },
  }), [p.cekmeceAcik]);

  return <div ref={kap} className="harita" aria-label="Etkileşimli dünya haritası" />;
});

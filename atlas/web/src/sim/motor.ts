// ATLAS simülasyon motoru — K-REJİM-1b portfoy() mantığının TypeScript eşleniği.
// Referans: atlas/sim/motor_referans.py (1b raporunu birebir üretir). Eşitlik testi: motor.test.ts.
// Bu motor yalnız TARİHSEL geriye dönük hesap yapar; canlı/sanal portföylere hiçbir şey yazmaz.

export const YON_MAL = 0.0008;

export interface SimMeta {
  motor_surum: string; veri_surum: string; n: number; stratlar: string[]; semboller: string[];
  kolonlar: { ad: string; tip: string; ofset: number }[]; saat0: number; saat_n: number;
  mtm_saat0: number; mtm_saat1: number; aralik_t0: number; aralik_t1: number; tur: string; uyari: string;
  desteklenmeyen: Record<string, string>;
  kaynak: Record<string, unknown>;
}

export interface SimVeri {
  meta: SimMeta;
  t_giris: Uint32Array; t_cikis: Uint32Array; strat: Uint8Array; sembol: Uint8Array; yon: Int8Array;
  stop_pct: Float64Array; E: Float64Array; brut: Float64Array; fon: Float64Array; mal: Float64Array; tahmin: Float64Array; R: Float64Array;
  kapanis: Float64Array; // [sembol][saat] satır düzeni, NaN = veri yok
}

export interface Parametre {
  bas: number; risk: number; top: number; yon: number; nom: number; mal_kat: number; fon: boolean;
  tau: number; secim: boolean; stratlar: string[] | null; semboller: string[] | null; t0: number | null; t1: number | null;
}

export const VARSAYILAN: Parametre = {
  bas: 1000, risk: 0.01, top: 0.05, yon: 0.03, nom: 3.0, mal_kat: 1.0, fon: true, tau: 0.0, secim: true,
  stratlar: null, semboller: null, t0: null, t1: null,
};

export interface Islem { j: number; tg: number; tc: number; sembol: string; strat: string; yon: number; nom: number; eq0: number; net: number; R: number; maliyet: number }
export interface Sonuc {
  son: number; n: number; neden: { alindi: number; sembol: number; toplam: number; yon: number; nominal: number };
  dd: number; maliyet: number; mtm_aralik_sonu: number; aday: number;
  islemler: Islem[]; egri: { t: number; e: number }[]; aylik: { ay: string; getiri: number }[];
}

export function cozumle(meta: SimMeta, sinyal: ArrayBuffer, kapanis: ArrayBuffer): SimVeri {
  const n = meta.n; const k: Record<string, { tip: string; ofset: number }> = {};
  for (const c of meta.kolonlar) k[c.ad] = c;
  const al = (ad: string): any => {
    const { tip, ofset } = k[ad];
    switch (tip) {
      case "u4": return new Uint32Array(sinyal, ofset, n);
      case "u1": return new Uint8Array(sinyal, ofset, n);
      case "i1": return new Int8Array(sinyal, ofset, n);
      case "f8": return new Float64Array(sinyal, ofset, n);
      default: throw new Error("bilinmeyen tip " + tip);
    }
  };
  return {
    meta, t_giris: al("t_giris"), t_cikis: al("t_cikis"), strat: al("strat"), sembol: al("sembol"), yon: al("yon"),
    stop_pct: al("stop_pct"), E: al("E"), brut: al("brut"), fon: al("fon"), mal: al("mal"), tahmin: al("tahmin"), R: al("R"),
    kapanis: new Float64Array(kapanis),
  };
}

// (tc, sıra) anahtarlı ikili yığın — Python heapq ile aynı çıkış sırası
class Yigin {
  a: [number, number, number, number, number, number, number][] = [];
  private kucuk(i: number, j: number) { const x = this.a[i], y = this.a[j]; return x[0] < y[0] || (x[0] === y[0] && x[1] < y[1]); }
  get bos() { return this.a.length === 0; }
  tepe() { return this.a[0]; }
  ekle(v: [number, number, number, number, number, number, number]) {
    const a = this.a; a.push(v); let i = a.length - 1;
    while (i > 0) { const p = (i - 1) >> 1; if (this.kucuk(i, p)) { [a[i], a[p]] = [a[p], a[i]]; i = p; } else break; }
  }
  cek() {
    const a = this.a; const t = a[0]; const s = a.pop()!;
    if (a.length) {
      a[0] = s; let i = 0;
      for (;;) {
        const l = 2 * i + 1, r = l + 1; let m = i;
        if (l < a.length && this.kucuk(l, m)) m = l;
        if (r < a.length && this.kucuk(r, m)) m = r;
        if (m === i) break; [a[i], a[m]] = [a[m], a[i]]; i = m;
      }
    }
    return t;
  }
}

export function simule(V: SimVeri, girdi: Partial<Parametre>): Sonuc {
  const p: Parametre = { ...VARSAYILAN, ...girdi };
  const M = V.meta;
  const sIzin = p.stratlar ? new Set(p.stratlar.map((s) => M.stratlar.indexOf(s))) : null;
  const yIzin = p.semboller ? new Set(p.semboller.map((s) => M.semboller.indexOf(s))) : null;
  const idx: number[] = [];
  for (let i = 0; i < M.n; i++) {
    if (p.secim && !(V.tahmin[i] > p.tau)) continue;
    if (sIzin && !sIzin.has(V.strat[i])) continue;
    if (yIzin && !yIzin.has(V.sembol[i])) continue;
    if (p.t0 !== null && V.t_giris[i] < p.t0) continue;
    if (p.t1 !== null && V.t_giris[i] >= p.t1) continue;
    idx.push(i);
  }
  // kararlı sıralama: (t_giris, strateji adı); strateji kodları ada göre sıralı
  idx.sort((a, b) => V.t_giris[a] - V.t_giris[b] || V.strat[a] - V.strat[b]);
  let eq = p.bas, an = 0, ar = 0, seq = 0;
  const yr: Record<number, number> = { 1: 0, [-1]: 0 };
  const sem = new Set<number>();
  const neden = { alindi: 0, sembol: 0, toplam: 0, yon: 0, nominal: 0 };
  const H = new Yigin();
  const al: Islem[] = [];
  for (let jj = 0; jj < idx.length; jj++) {
    const i = idx[jj];
    const tg = V.t_giris[i], tc = V.t_cikis[i], sp = V.stop_pct[i], s = V.sembol[i], d = V.yon[i];
    const net = V.brut[i] + (p.fon ? V.fon[i] : 0) - V.mal[i] * p.mal_kat;
    while (!H.bos && H.tepe()[0] <= tg) {
      const [, , nom, rk, nt, ss, dd] = H.cek(); eq += nom * nt; an -= nom; ar -= rk; yr[dd] -= rk; sem.delete(ss);
    }
    if (sem.has(s)) { neden.sembol++; continue; }
    let rk = p.risk * eq;
    if (ar + rk > p.top * eq + 1e-9) { neden.toplam++; continue; }
    if (yr[d] + rk > p.yon * eq + 1e-9) { neden.yon++; continue; }
    let nom = rk / sp;
    if (nom > p.nom * eq - an) {
      nom = p.nom * eq - an; rk = nom * sp;
      if (nom <= 0.1 * rk / sp) { neden.nominal++; continue; }
    }
    seq++;
    H.ekle([tc, seq, nom, rk, net, s, d]); an += nom; ar += rk; yr[d] += rk; sem.add(s);
    neden.alindi++;
    al.push({ j: i, tg, tc, sembol: M.semboller[s], strat: M.stratlar[V.strat[i]], yon: d, nom, eq0: eq, net, R: net / sp, maliyet: nom * V.mal[i] * p.mal_kat });
  }
  while (!H.bos) { const [, , nom, , nt] = H.cek(); eq += nom * nt; }

  // MTM: saatlik ızgara [mtm_saat0, mtm_saat1)
  const S0 = M.mtm_saat0, NS = Math.floor((M.mtm_saat1 - S0 + 3599) / 3600);
  const gercekFark = new Float64Array(NS + 1), acikd = new Float64Array(NS);
  const ss = (v: number) => Math.min(NS, Math.max(0, Math.ceil((v - S0) / 3600)));   // np.searchsorted(SAAT, v) (sol)
  const semIlk = new Int32Array(M.semboller.length).fill(-1), semSon = new Int32Array(M.semboller.length).fill(-1);
  for (let q = 0; q < M.semboller.length; q++) {
    const taban = q * M.saat_n;
    for (let h = 0; h < M.saat_n; h++) if (!Number.isNaN(V.kapanis[taban + h])) { if (semIlk[q] < 0) semIlk[q] = h; semSon[q] = h; }
  }
  let maliyet = 0;
  for (const r of al) {
    gercekFark[ss(r.tc)] += r.nom * r.net; maliyet += r.maliyet;
    const q = M.semboller.indexOf(r.sembol); const taban = q * M.saat_n;
    // sembolün kendi zaman dizisinde searchsorted
    const ilkT = M.saat0 + semIlk[q] * 3600, sonT = M.saat0 + semSon[q] * 3600;
    const konum = (v: number) => v <= ilkT ? 0 : v > sonT ? semSon[q] - semIlk[q] + 1 : Math.ceil((v - ilkT) / 3600);
    const a = konum(r.tg), b = konum(r.tc);
    const E0 = V.E[r.j];
    for (let k = a; k < b; k++) {
      const h = semIlk[q] + k; const ti = M.saat0 + h * 3600;
      const u = r.nom * (r.yon * (V.kapanis[taban + h] / E0 - 1) - YON_MAL * p.mal_kat);
      const hedef = ss(ti + 3600);
      if (hedef < NS) acikd[hedef] += u;
    }
  }
  let g = 0, tepe = -Infinity, dd = 0, mtmAralik = NaN;
  const egri: { t: number; e: number }[] = [];
  const ayBas: Record<string, number> = {}, aySon: Record<string, number> = {};
  for (let h = 0; h < NS; h++) {
    g += gercekFark[h];
    const e = p.bas + g + acikd[h];
    tepe = Math.max(tepe, e); dd = Math.min(dd, e / tepe - 1);
    const t = S0 + h * 3600;
    if (t < M.aralik_t1) mtmAralik = e;
    if (h % 24 === 0) egri.push({ t, e });
    const ay = new Date(t * 1000).toISOString().slice(0, 7);
    if (!(ay in ayBas)) ayBas[ay] = e; aySon[ay] = e;
  }
  const aylar = Object.keys(ayBas).sort();
  const aylik = aylar.map((ay, i) => ({ ay, getiri: aySon[ay] / (i ? aySon[aylar[i - 1]] : p.bas) - 1 }));
  return { son: eq, n: al.length, neden, dd, maliyet, mtm_aralik_sonu: mtmAralik, aday: idx.length, islemler: al, egri, aylik };
}

// Senaryo kimliği: parametre + veri sürümü + motor sürümü → deterministik özet (aynı girdi → aynı kimlik → aynı sonuç)
export async function senaryoKimligi(meta: SimMeta, p: Partial<Parametre>): Promise<string> {
  const tam = { ...VARSAYILAN, ...p };
  const anahtar = JSON.stringify({ motor: meta.motor_surum, veri: meta.veri_surum, p: Object.keys(tam).sort().map((k) => [k, (tam as any)[k]]) });
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(anahtar));
  return "S-" + Array.from(new Uint8Array(b)).slice(0, 6).map((x) => x.toString(16).padStart(2, "0")).join("");
}

// ATLAS veri katmanı: dışa aktarıcının ürettiği JSON'ları yükler. Üretimde /veri/* sunucu (Worker) tarafından atlas-veri dalından verilir.
import { useEffect, useState } from "react";

export type VeriTuru = "gercek" | "sanal" | "tarihsel" | "deneysel" | "referans" | "tahmini";
export interface Kaynak { dal: string; yol: string; commit: string | null; dal_zamani: string | null; dosya_zamani: string | null; tur: VeriTuru; aciklama?: string; gozlem?: string | null; gozlem_turu?: string }

export const TUR_AD: Record<string, string> = {
  gercek: "Gerçek gözlem", sanal: "Sanal (kâğıt işlem)", tarihsel: "Tarihsel test", deneysel: "Deneysel kayıt", referans: "Coğrafi referans", tahmini: "Tahmin / model",
};

const onbellek = new Map<string, Promise<any>>();
export function getir<T = any>(yol: string): Promise<T> {
  if (!onbellek.has(yol)) {
    onbellek.set(yol, fetch(yol, { credentials: "same-origin" }).then(async (r) => {
      if (!r.ok) throw new Error(`${yol}: HTTP ${r.status}`);
      return r.json();
    }).catch((e) => { onbellek.delete(yol); throw e; }));
  }
  return onbellek.get(yol)!;
}
export function getirIkili(yol: string): Promise<ArrayBuffer> {
  return fetch(yol, { credentials: "same-origin" }).then((r) => { if (!r.ok) throw new Error(`${yol}: HTTP ${r.status}`); return r.arrayBuffer(); });
}

export interface Durum<T> { veri: T | null; hata: string | null; yukleniyor: boolean }
export function useVeri<T = any>(ad: string | null): Durum<T> {
  const [d, setD] = useState<Durum<T>>({ veri: null, hata: null, yukleniyor: !!ad });
  useEffect(() => {
    if (!ad) return;
    let canli = true;
    const yol = ad.includes("/") ? ad : `veri/${ad}.json`;
    getir<T>(yol).then((v) => canli && setD({ veri: v, hata: null, yukleniyor: false }))
      .catch((e) => canli && setD({ veri: null, hata: String(e.message || e), yukleniyor: false }));
    return () => { canli = false; };
  }, [ad]);
  return d;
}

// ------- biçim yardımcıları (Türkçe) -------
const nf = (b: number) => new Intl.NumberFormat("tr-TR", { maximumFractionDigits: b, minimumFractionDigits: b });
export const sayi = (x: number | null | undefined, b = 0) => (x === null || x === undefined || Number.isNaN(x) ? "—" : nf(b).format(x));
export const yuzde = (x: number | null | undefined, b = 1, isaret = true) =>
  x === null || x === undefined || Number.isNaN(x) ? "—" : (isaret && x > 0 ? "+" : "") + "%" + nf(b).format(x * 100);
export const dolar = (x: number | null | undefined, b = 2) => (x === null || x === undefined || Number.isNaN(x) ? "—" : nf(b).format(x) + " $");
export function zaman(iso: string | number | null | undefined, kisa = false): string {
  if (iso === null || iso === undefined || iso === "") return "—";
  const d = typeof iso === "number" ? new Date(iso * 1000) : new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleString("tr-TR", { timeZone: "Europe/Istanbul", day: "2-digit", month: "2-digit", year: kisa ? undefined : "numeric", hour: "2-digit", minute: "2-digit" }) + (kisa ? "" : " TSİ");
}
export function yas(iso: string | null | undefined): { metin: string; saat: number } {
  if (!iso) return { metin: "bilinmiyor", saat: Infinity };
  const s = (Date.now() - new Date(iso).getTime()) / 3.6e6;
  if (s < 1) return { metin: `${Math.max(1, Math.round(s * 60))} dk önce`, saat: s };
  if (s < 48) return { metin: `${Math.round(s)} saat önce`, saat: s };
  return { metin: `${Math.round(s / 24)} gün önce`, saat: s };
}
export const GITHUB_DOSYA = (yol: string, dal = "main") => `https://github.com/ibrahimbayrakceken59/ekonomi-takip/blob/${dal}/${yol}`;

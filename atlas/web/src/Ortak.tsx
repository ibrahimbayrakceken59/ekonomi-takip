import React, { useEffect, useRef, useState } from "react";
import { Kaynak, TUR_AD, zaman, yas, GITHUB_DOSYA } from "./veri";

export const Ikon = ({ ad }: { ad: string }) => {
  const p: Record<string, React.ReactNode> = {
    radar: <><circle cx="12" cy="12" r="9" /><path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18" /></>,
    finans: <><path d="M4 19V9M10 19V5M16 19v-7M22 19H2" /></>,
    ticaret: <><path d="M3 7h13l-3-3M21 17H8l3 3" /></>,
    lab: <><path d="M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3" /></>,
    ai: <><rect x="5" y="7" width="14" height="11" rx="2" /><path d="M12 3v4M9 12h.01M15 12h.01M9 15h6" /></>,
    sistem: <><path d="M3 12h4l3-7 4 14 3-7h4" /></>,
    sermaye: <><circle cx="12" cy="12" r="8" /><path d="M14.5 9.5c-.5-1-1.4-1.5-2.5-1.5-1.7 0-2.5 1-2.5 2s.8 1.6 2.5 2 2.5 1 2.5 2-.8 2-2.5 2c-1.2 0-2.2-.6-2.6-1.6M12 6v2M12 16v2" /></>,
    arsiv: <><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></>,
    sim: <><path d="M4 4v16h16" /><path d="M7 15l4-5 3 3 5-7" /></>,
    kilavuz: <><path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z" /><path d="M5 17a3 3 0 0 1 3-3h11" /></>,
    katman: <><path d="M12 3l9 5-9 5-9-5z" /><path d="M3 13l9 5 9-5" /></>,
    kure: <><circle cx="12" cy="12" r="9" /><ellipse cx="12" cy="12" rx="4" ry="9" /><path d="M3 12h18" /></>,
    tam: <><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" /></>,
    geri: <><path d="M15 6l-6 6 6 6" /></>,
    ileri: <><path d="M9 6l6 6-6 6" /></>,
    kapat: <><path d="M6 6l12 12M18 6L6 18" /></>,
    yer: <><path d="M6 3h12v18l-6-4-6 4z" /></>,
    ara: <><circle cx="11" cy="11" r="7" /><path d="M20 20l-4-4" /></>,
    dunya: <><circle cx="12" cy="12" r="9" /><path d="M3 12h18" /></>,
    daha: <><circle cx="5" cy="12" r="1.5" /><circle cx="12" cy="12" r="1.5" /><circle cx="19" cy="12" r="1.5" /></>,
    kaydet: <><path d="M5 3h11l3 3v15H5z" /><path d="M8 3v6h8V3M8 21v-7h8v7" /></>,
  };
  return <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{p[ad]}</svg>;
};

export const Rozet = ({ tur, children }: { tur: string; children?: React.ReactNode }) =>
  <span className={`rozet ${tur}`}>{children ?? TUR_AD[tur] ?? tur}</span>;

export function KaynakSatiri({ k }: { k: Kaynak | Kaynak[] | null | undefined }) {
  if (!k) return <div className="kaynak-satir">Kaynak: bilinmiyor</div>;
  const l = Array.isArray(k) ? k : [k];
  return (
    <div className="kaynak-satir">
      {l.map((x, i) => (
        <div key={i}>
          <Rozet tur={x.tur} />{" "}
          {x.aciklama ? <>{x.aciklama} · </> : null}
          <a href={GITHUB_DOSYA(x.yol, x.dal)} target="_blank" rel="noreferrer"><code>{x.dal}:{x.yol}</code></a>
          <div><b>Gözlem</b> ({x.gozlem_turu || "son gözlem"}): {x.gozlem ? (String(x.gozlem).length > 10 ? zaman(x.gozlem) : x.gozlem) : "bilinmiyor"}
            {" · "}<b>Veri dalına yazılış</b>: {zaman(x.dosya_zamani)} ({yas(x.dosya_zamani).metin}){x.commit ? <> · commit <code>{x.commit}</code></> : null}</div>
        </div>
      ))}
    </div>
  );
}

export function Yukleniyor({ d, ad }: { d: { yukleniyor: boolean; hata: string | null }; ad: string }) {
  if (d.yukleniyor) return <div className="bos">{ad} yükleniyor…</div>;
  if (d.hata) return <div className="hata-kutu">{ad} alınamadı: {d.hata}. Veri gösterilmiyor (sıfır ya da varsayılan değer yerine boş bırakıldı).</div>;
  return null;
}

export function VeriYok({ children }: { children: React.ReactNode }) {
  return <div className="veri-yok">{children}</div>;
}

// Çizgi/alan grafiği (SVG). Eksik noktalar (null) çizgiyi böler; sıfırla doldurulmaz. Üzerine gelince tarih ve değerler gösterilir.
export function CizgiGrafik({ seriler, yuk = 220, bicim = (v: number) => v.toFixed(0), tarih = true, alan = true }:
  { seriler: { ad: string; renk: string; noktalar: { t: number; v: number | null }[] }[]; yuk?: number; bicim?: (v: number) => string; tarih?: boolean; alan?: boolean }) {
  const kap = useRef<HTMLDivElement>(null); const [gen, setGen] = useState(760); const [im, setIm] = useState<number | null>(null);
  const kimlik = useRef("g" + Math.random().toString(36).slice(2, 8)).current;
  useEffect(() => { const el = kap.current; if (!el) return; const ro = new ResizeObserver(() => setGen(Math.max(240, el.clientWidth))); ro.observe(el); return () => ro.disconnect(); }, []);
  const G = gen, sol = 56, alt = 22, ust = 10, sag = 12;
  const tum = seriler.flatMap((s) => s.noktalar.filter((n) => n.v !== null && Number.isFinite(n.v!)));
  if (tum.length < 2) return <div ref={kap}><VeriYok>Grafik için yeterli veri yok.</VeriYok></div>;
  const t0 = Math.min(...tum.map((n) => n.t)), t1 = Math.max(...tum.map((n) => n.t));
  let v0 = Math.min(...tum.map((n) => n.v!)), v1 = Math.max(...tum.map((n) => n.v!));
  if (v0 === v1) { v0 -= 1; v1 += 1; }
  const pay = (v1 - v0) * 0.08; v0 -= pay; v1 += pay;
  const x = (t: number) => sol + ((t - t0) / (t1 - t0 || 1)) * (G - sol - sag);
  const y = (v: number) => ust + (1 - (v - v0) / (v1 - v0)) * (yuk - ust - alt);
  const yt = [0, 0.25, 0.5, 0.75, 1].map((f) => v0 + f * (v1 - v0));
  const xt = [0, 0.25, 0.5, 0.75, 1].map((f) => t0 + f * (t1 - t0));
  const tarihF = (t: number, kisa = true) => new Date(t * 1000).toLocaleDateString("tr-TR", kisa ? { day: "2-digit", month: "2-digit", year: "2-digit" } : { day: "2-digit", month: "long", year: "numeric" });
  const enYakin = (s: typeof seriler[0], t: number) => { let b: any = null; for (const n of s.noktalar) if (n.v !== null && Number.isFinite(n.v) && (!b || Math.abs(n.t - t) < Math.abs(b.t - t))) b = n; return b; };
  const tIm = im === null ? null : t0 + ((im - sol) / (G - sol - sag)) * (t1 - t0);
  return (
    <div ref={kap} className="grafik-kap" onMouseLeave={() => setIm(null)}
      onMouseMove={(e) => { const r = (e.currentTarget as HTMLDivElement).getBoundingClientRect(); const px = e.clientX - r.left; setIm(px >= sol && px <= G - sag ? px : null); }}>
      <svg className="grafik" viewBox={`0 0 ${G} ${yuk}`} style={{ height: yuk }}>
        <defs>{seriler.map((s, i) => <linearGradient key={i} id={`${kimlik}-${i}`} x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor={s.renk} stopOpacity={0.28} /><stop offset="100%" stopColor={s.renk} stopOpacity={0} /></linearGradient>)}</defs>
        {yt.map((v, i) => <g key={i}><line x1={sol} x2={G - sag} y1={y(v)} y2={y(v)} stroke="#13293a" strokeDasharray={i === 0 ? undefined : "2 4"} /><text x={sol - 8} y={y(v) + 3} textAnchor="end">{bicim(v)}</text></g>)}
        {tarih && xt.map((t, i) => <text key={i} x={x(t)} y={yuk - 6} textAnchor={i === 0 ? "start" : i === 4 ? "end" : "middle"}>{tarihF(t)}</text>)}
        {seriler.map((s, si) => {
          const parcalar: { d: string; ilk: number; son: number }[] = []; let cur = "", ilk = 0, son = 0;
          for (const n of s.noktalar) {
            if (n.v === null || !Number.isFinite(n.v)) { if (cur) parcalar.push({ d: cur, ilk, son }); cur = ""; continue; }
            if (!cur) ilk = x(n.t); son = x(n.t);
            cur += (cur ? "L" : "M") + x(n.t).toFixed(1) + "," + y(n.v).toFixed(1);
          }
          if (cur) parcalar.push({ d: cur, ilk, son });
          return parcalar.map((p, i) => <g key={s.ad + i}>
            {alan && si === 0 && <path d={`${p.d}L${p.son.toFixed(1)},${yuk - alt}L${p.ilk.toFixed(1)},${yuk - alt}Z`} fill={`url(#${kimlik}-${si})`} />}
            <path d={p.d} fill="none" stroke={s.renk} strokeWidth={1.8} strokeLinejoin="round" vectorEffect="non-scaling-stroke" />
          </g>);
        })}
        {tIm !== null && <g><line x1={im!} x2={im!} y1={ust} y2={yuk - alt} stroke="#3a6a80" strokeDasharray="3 3" />
          {seriler.map((s, i) => { const n = enYakin(s, tIm); return n ? <circle key={i} cx={x(n.t)} cy={y(n.v)} r={3.5} fill={s.renk} stroke="#03090e" strokeWidth={1.5} /> : null; })}</g>}
      </svg>
      {tIm !== null && <div className="grafik-ipucu" style={{ left: im!, top: 24 }}>
        <div className="kucuk">{tarihF(enYakin(seriler[0], tIm)?.t ?? tIm, false)}</div>
        {seriler.map((s) => { const n = enYakin(s, tIm); return <div key={s.ad}><span style={{ color: s.renk }}>●</span> {s.ad}: <b>{n ? bicim(n.v) : "veri yok"}</b></div>; })}
      </div>}
    </div>
  );
}

export function Lejant({ seriler }: { seriler: { ad: string; renk: string }[] }) {
  return <div style={{ display: "flex", gap: 14, flexWrap: "wrap", fontSize: 12, color: "var(--soluk)" }}>
    {seriler.map((s) => <span key={s.ad}><span style={{ display: "inline-block", width: 12, height: 3, background: s.renk, verticalAlign: "middle", marginRight: 5 }} />{s.ad}</span>)}
  </div>;
}

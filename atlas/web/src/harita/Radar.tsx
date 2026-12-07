// Dünya ölçeği "Küresel ekonomik radar" paneli. Yalnız bağlı gerçek veriler; IMF tahmini ile gözlem ayrı etiketlenir.
import React, { useMemo } from "react";
import { CizgiGrafik, KaynakSatiri, Rozet, VeriYok } from "../Ortak";
import type { Secim } from "./Harita";

const sayi = (v: number, b = 1) => v.toLocaleString("tr-TR", { maximumFractionDigits: b, minimumFractionDigits: b });

export function Radar({ kuresel, ticaret, ticaretAg, onSecim, ulkeOz }: { kuresel: any; ticaret: any; ticaretAg?: any; onSecim: (s: Secim) => void; ulkeOz?: Record<string, any> }) {
  const weo = kuresel?.weo, dunya = weo?.ulke?.WEOWORLD, buYil = weo?.bu_yil || new Date().getFullYear();
  const yillar = dunya ? Object.keys(dunya.NGDP_RPCH || {}).sort() : [];
  const pw = kuresel?.pw_bolge?.seri?.["Dünya"] || kuresel?.pw_bolge?.seri?.["World"];
  // boğaz geçişleri: tüm izlenen boğazların günlük toplamı (yalnız her boğazın verisi olan günler)
  const bogaz = useMemo(() => {
    const S = kuresel?.bogaz?.seri; if (!S) return null;
    const adlar = Object.keys(S), gun: Record<string, { t: number; n: number }> = {};
    for (const a of adlar) for (const r of S[a]) { const g = (gun[r.tarih] ||= { t: 0, n: 0 }); g.t += r.gemi_toplam || 0; g.n++; }
    const tam = Object.entries(gun).filter(([, g]) => g.n === adlar.length).sort(([a], [b]) => a.localeCompare(b));
    const enCok = adlar.map((a) => ({ a, v: S[a][S[a].length - 1]?.gemi_toplam ?? 0, tarih: S[a][S[a].length - 1]?.tarih })).sort((x, y) => y.v - x.v).slice(0, 5);
    return { adet: adlar.length, seri: tam.map(([t, g]) => ({ t: Date.parse(t) / 1000, v: g.t })), enCok };
  }, [kuresel]);
  // büyüme sıralaması (içinde bulunulan yıl, IMF tahmini)
  const sira = useMemo(() => {
    if (!weo?.ulke || !ulkeOz) return null;
    const y = String(buYil), l: { a3: string; ad: string; v: number }[] = [];
    for (const u of Object.values<any>(ulkeOz)) { const w = weo.ulke[u.iso] || weo.ulke[u.a3]; const v = w?.NGDP_RPCH?.[y]; if (v !== undefined && v !== null) l.push({ a3: u.a3, ad: u.ad, v }); }
    l.sort((a, b) => b.v - a.v); return { ust: l.slice(0, 4), alt: l.slice(-3).reverse(), n: l.length, y };
  }, [weo, ulkeOz, buYil]);
  const tr = (a3: string) => { const u = ulkeOz?.[a3]; if (u) onSecim({ tur: "ulke", a3, ad: u.ad, kita: u.kita }); };

  return <>
    <div className="kart radar-kart">
      <h3>Makro · dünya (IMF WEO) <span className="sag"><Rozet tur="tahmini">IMF tahmini</Rozet></span></h3>
      {dunya ? <table className="tablo radar-tablo"><thead><tr><th>Gösterge</th>{yillar.map((y) => <th key={y} className="num">{y}<div className="kucuk">{Number(y) < buYil ? "gerç." : "tahmin"}</div></th>)}</tr></thead>
        <tbody>{(["NGDP_RPCH", "PCPIPCH"] as const).map((g) => <tr key={g}><td title={weo.gostergeler?.[g] || g}>{g === "NGDP_RPCH" ? "Reel büyüme %" : "Enflasyon (TÜFE ort.) %"}</td>
          {yillar.map((y) => <td key={y} className={`num ${Number(y) >= buYil ? "tahmin-deger" : ""}`}>{dunya[g]?.[y] ?? "—"}</td>)}</tr>)}</tbody></table>
        : <VeriYok>IMF dünya toplamı yok.</VeriYok>}
      <div className="kucuk" style={{ marginTop: 6 }}>İtalik sarı = IMF tahmini (gözlem değil). Anlık görüntü günü: {weo?.anlik || "—"}.</div>
      <KaynakSatiri k={weo?.kaynak} />
    </div>
    {sira && sira.n > 0 && <div className="kart radar-kart">
      <h3>Büyüme uçları {sira.y} <span className="sag"><Rozet tur="tahmini">IMF tahmini</Rozet></span></h3>
      <div className="uclar">{([["ust", "En yüksek", sira.ust], ["alt", "En düşük", sira.alt]] as const).map(([y, baslik, l]) => <div key={y}>
        <div className="kucuk uc-baslik">{baslik}</div>
        {l.map((x) => <button key={x.a3} className={`uc ${y}`} onClick={() => tr(x.a3)} title={x.ad}><span>{x.ad}</span><b className="mono">{x.v > 0 ? "+" : ""}{sayi(x.v)}%</b></button>)}</div>)}</div>
      <div className="kucuk">{sira.n} ülke içinde en yüksek 4 ve en düşük 3 · tıklayınca ülkeye gider.</div>
    </div>}
    <div className="kart radar-kart">
      <h3>Lojistik · dünya liman çağrıları <span className="sag"><Rozet tur="gercek" /></span></h3>
      {pw ? <CizgiGrafik yuk={130} seriler={[{ ad: "Gemi gelişi", renk: "#39a7ff", noktalar: pw.map((r: any) => ({ t: Date.parse(r.tarih) / 1000, v: r.gemi_gelis })) }]} /> : <VeriYok>PortWatch dünya serisi yok.</VeriYok>}
      <KaynakSatiri k={kuresel?.pw_bolge?.kaynak} />
    </div>
    {bogaz && <div className="kart radar-kart">
      <h3>Boğaz ve kanal geçişleri · {bogaz.adet} geçit toplamı <span className="sag"><Rozet tur="gercek" /></span></h3>
      {bogaz.seri.length > 1 ? <CizgiGrafik yuk={120} seriler={[{ ad: "Günlük gemi", renk: "#f5b14a", noktalar: bogaz.seri }]} /> : <VeriYok>Tüm geçitlerin ortak günü yok.</VeriYok>}
      <div className="liste-sik">{bogaz.enCok.map((b) => <div key={b.a}><span>{b.a}</span><b className="mono">{b.v}</b><span className="kucuk">{b.tarih}</span></div>)}</div>
      <KaynakSatiri k={kuresel?.bogaz?.kaynak} />
    </div>}
    {ticaretAg?.akislar?.length ? <div className="kart radar-kart">
      <h3>Küresel ticaret · en büyük akışlar {ticaretAg.yil} <span className="sag"><Rozet tur="gercek">UN Comtrade</Rozet></span></h3>
      <div className="liste-sik">{[...ticaretAg.akislar].sort((a: any, b: any) => b.v - a.v).slice(0, 8).map((f: any) => <div key={f.r + f.p}>
        <span className="tik-metin" onClick={() => tr(f.r)}>{ulkeOz?.[f.r]?.ad || f.r} → {ulkeOz?.[f.p]?.ad || f.p}</span><b className="mono">{sayi(f.v / 1e9, 0)} mr $</b><span /></div>)}</div>
      <div className="kucuk" style={{ marginTop: 6 }}>{ticaretAg.kapsam_notu}</div>
      <KaynakSatiri k={ticaretAg.kaynak} />
    </div> : null}
    {ticaret?.ortaklar?.length ? <div className="kart radar-kart">
      <h3>Türkiye ticaret bağlantıları {ticaret.yil} <span className="sag"><Rozet tur="gercek">UN Comtrade</Rozet></span></h3>
      <div className="kucuk" style={{ marginBottom: 6 }}>{ticaret.kapsam_notu}</div>
      <KaynakSatiri k={ticaret.kaynak} />
    </div> : null}
  </>;
}

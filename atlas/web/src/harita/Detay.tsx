// Harita seçimine bağlı sağ çekmece içeriği: ülke / bölge / şehir / liman / boğaz / kıta profili.
import React from "react";
import { Secim } from "./Harita";
import { KaynakSatiri, Rozet, VeriYok, CizgiGrafik } from "../Ortak";
import { sayi, dolar, zaman, GITHUB_DOSYA } from "../veri";
import { BOGAZ_TR, ULKE_ADI_EN_A3 } from "./koordinat";

const yil = new Date().getFullYear().toString();

export function Detay({ s, ulkeOz, kuresel, ticaret, deneyler, turkiye, onSecim, onModul }:
  { s: Secim; ulkeOz: Record<string, any>; kuresel: any; ticaret: any; deneyler: any; turkiye: any; onSecim: (s: Secim) => void; onModul: (m: string, ek?: any) => void }) {
  if (s.tur === "dunya") return <Dunya kuresel={kuresel} />;
  if (s.tur === "kita") return <Kita s={s} ulkeOz={ulkeOz} kuresel={kuresel} onSecim={onSecim} />;
  if (s.tur === "ulke") return <Ulke a3={s.a3} ulkeOz={ulkeOz} kuresel={kuresel} ticaret={ticaret} deneyler={deneyler} turkiye={turkiye} onModul={onModul} />;
  if (s.tur === "bolge") return (
    <>
      <div className="kart"><h3>Bölge</h3>
        <div className="liste-satir"><span>Ülke</span><span className="sag">{s.ulkeAd}</span></div>
        <div className="liste-satir"><span>Kod</span><span className="sag mono">{s.kod}</span></div>
        <div className="kaynak-satir"><Rozet tur="referans" /> Sınır: Natural Earth 1:10m il/eyalet (kamu malı)</div>
      </div>
      <VeriYok>Bu bölge için bağlı ekonomik veri yok. ATLAS bölge düzeyinde yalnız coğrafi sınırları gösterir; bölgesel ekonomik seri henüz bağlanmadı.</VeriYok>
    </>);
  if (s.tur === "sehir") return (
    <>
      <div className="kart"><h3>Şehir {s.baskent >= 2 ? <span className="rozet uyari">başkent</span> : null}</h3>
        <div className="liste-satir"><span>Ülke / il</span><span className="sag">{s.ulkeAd}{s.il ? " / " + s.il : ""}</span></div>
        <div className="liste-satir"><span>Nüfus (kent alanı, azami)</span><span className="sag num">{s.nufus ? sayi(s.nufus) : "—"}</span></div>
        <div className="liste-satir"><span>Koordinat</span><span className="sag mono">{s.lat.toFixed(3)}, {s.lon.toFixed(3)}</span></div>
        {s.wikidata ? <div className="liste-satir"><span>Wikidata</span><a className="sag" href={`https://www.wikidata.org/wiki/${s.wikidata}`} target="_blank" rel="noreferrer">{s.wikidata}</a></div> : null}
        <div className="kaynak-satir"><Rozet tur="referans" /> Natural Earth 1:10m yerleşimler (nüfus değerleri Natural Earth'ün derlemesi; güncel resmî nüfus değildir)</div>
      </div>
      <YakinLimanlar s={s} kuresel={kuresel} />
      <VeriYok>Bu şehir için bağlı yerel ekonomik veri (fiyat, istihdam, tesis) yok. Gösterilecek bir şey uydurulmaz.</VeriYok>
    </>);
  if (s.tur === "nokta" && s.alt === "bogaz") return <Bogaz ad={s.ad} kuresel={kuresel} />;
  if (s.tur === "nokta" && s.alt === "liman") return <Liman ad={s.ad} kuresel={kuresel} />;
  return null;
}

function Dunya({ kuresel }: { kuresel: any }) {
  const d = kuresel?.pw_bolge?.seri?.["Dünya"] || kuresel?.pw_bolge?.seri?.["World"];
  return <>
    <div className="kart"><h3>Dünya — liman çağrıları <span className="sag"><Rozet tur="gercek" /></span></h3>
      {d ? <CizgiGrafik yuk={150} seriler={[{ ad: "Gemi gelişi", renk: "#39a7ff", noktalar: d.map((r: any) => ({ t: Date.parse(r.tarih) / 1000, v: r.gemi_gelis })) }]} /> : <VeriYok>PortWatch dünya serisi yok.</VeriYok>}
      <KaynakSatiri k={kuresel?.pw_bolge?.kaynak} />
    </div>
    <div className="kart"><h3>Kripto piyasası (coğrafi konumu yok)</h3>
      <div className="kucuk">Kripto piyasaları bir ülkeye bağlanmaz; Finans modülündeki "dijital piyasalar" bölümünde gösterilir.</div>
    </div>
  </>;
}

function Kita({ s, ulkeOz, kuresel, onSecim }: { s: Extract<Secim, { tur: "kita" }>; ulkeOz: Record<string, any>; kuresel: any; onSecim: (s: Secim) => void }) {
  const ulkeler = Object.values(ulkeOz).filter((u: any) => u.kita === s.en).sort((a: any, b: any) => a.ad.localeCompare(b.ad, "tr"));
  const W = kuresel?.weo?.ulke || {};
  return <div className="kart"><h3>{s.ad} — {ulkeler.length} ülke/bölge</h3>
    <table className="tablo"><thead><tr><th>Ülke</th><th className="num">Büyüme {yil}</th><th className="num">Enflasyon {yil}</th></tr></thead><tbody>
      {ulkeler.map((u: any) => { const w = W[u.iso] || W[u.a3]; return (
        <tr key={u.a3} className="tik" onClick={() => onSecim({ tur: "ulke", a3: u.a3, ad: u.ad, kita: u.kita })}>
          <td>{u.ad}</td><td className="num">{w?.NGDP_RPCH?.[yil] ?? "—"}</td><td className="num">{w?.PCPIPCH?.[yil] ?? "—"}</td></tr>); })}
    </tbody></table>
    <KaynakSatiri k={kuresel?.weo?.kaynak} />
  </div>;
}

function Ulke({ a3, ulkeOz, kuresel, ticaret, deneyler, turkiye, onModul }: any) {
  const u = ulkeOz[a3]; if (!u) return <VeriYok>Ülke bilgisi yok.</VeriYok>;
  const w = kuresel?.weo?.ulke?.[u.iso] || kuresel?.weo?.ulke?.[a3];
  const yillar = w ? Array.from(new Set(Object.values(w).flatMap((x: any) => Object.keys(x)))).sort() : [];
  const ortak = ticaret?.ortaklar?.filter((o: any) => String(o.m49) === String(Number(u.n3)));
  const arastirma = (deneyler?.sicil || []).filter((r: any) => r._alan?.ulke && String(r._alan.ulke).split("+").some((k: string) => k.split("-")[0] === u.a2));
  const pwAd = Object.keys(kuresel?.pw_bolge?.seri || {}).find((k) => k === u.en || ULKE_ADI_EN_A3[k] === a3);
  const pw = pwAd ? kuresel.pw_bolge.seri[pwAd] : null;
  const indeed = kuresel?.indeed?.seri?.[u.a2];
  const limanlar = (kuresel?.liman?.son || []).filter((l: any) => l.ulke === a3);
  return <>
    <div className="kart"><h3>Makro (IMF WEO) <span className="sag"><Rozet tur="tahmini">IMF tahmini</Rozet></span></h3>
      {w ? <table className="tablo"><thead><tr><th>Gösterge</th>{yillar.map((y) => <th key={y} className="num">{y}<div className="kucuk" style={{ textTransform: "none", fontWeight: 400 }}>{Number(y) < (kuresel.weo.bu_yil || new Date().getFullYear()) ? "gerçekleşme" : "tahmin"}</div></th>)}</tr></thead><tbody>
        {Object.entries(w).map(([g, v]: any) => <tr key={g}><td>{kuresel.weo.gostergeler?.[g] || g}</td>{yillar.map((y) => <td key={y} className="num" style={Number(y) >= (kuresel.weo.bu_yil || new Date().getFullYear()) ? { fontStyle: "italic", color: "#ffd27a" } : {}}>{v[y] ?? "—"}</td>)}</tr>)}
      </tbody></table> : <VeriYok>IMF WEO kaydında bu ülke yok.</VeriYok>}
      {w ? <div className="kucuk" style={{ marginTop: 6 }}>İtalik sarı değerler IMF tahminidir (gözlem değil). Bu ülke için veri çekim günü: {kuresel.weo.ulke_anlik?.[u.iso] || kuresel.weo.ulke_anlik?.[a3] || "—"}.</div> : null}
      <KaynakSatiri k={kuresel?.weo?.kaynak} />
    </div>
    {a3 === "TUR" && turkiye ? <TurkiyeOzet t={turkiye} onModul={onModul} /> : null}
    <div className="kart"><h3>Lojistik (IMF PortWatch)</h3>
      {pw ? <><CizgiGrafik yuk={130} seriler={[{ ad: "Gemi gelişi", renk: "#39a7ff", noktalar: pw.map((r: any) => ({ t: Date.parse(r.tarih) / 1000, v: r.gemi_gelis })) }]} />
        <div className="kucuk">Son kayıt {pw[pw.length - 1]?.tarih}: {sayi(pw[pw.length - 1]?.gemi_gelis)} gemi gelişi</div>
        {(Date.now() - Date.parse(pw[pw.length - 1]?.tarih)) / 864e5 > 45 ? <div className="uyari-kutu" style={{ marginTop: 6 }}>Eski veri: bu ülkenin son PortWatch kaydı {Math.round((Date.now() - Date.parse(pw[pw.length - 1]?.tarih)) / 864e5)} gün önce. Güncel durumu yansıtmaz.</div> : null}</>
        : <VeriYok>Bu ülke için PortWatch serisi bağlı değil.</VeriYok>}
      {limanlar.map((l: any) => <div key={l.id} className="liste-satir"><span>{l.ad}</span><span className="sag kucuk">{l.tarih}: {l.gemi_gelis} gemi</span></div>)}
      <KaynakSatiri k={kuresel?.pw_bolge?.kaynak} />
    </div>
    {indeed ? <div className="kart"><h3>İş ilanı endeksi (Indeed)</h3>
      <CizgiGrafik yuk={120} seriler={[{ ad: "Endeks", renk: "#2de2c5", noktalar: indeed.map((r: any) => ({ t: Date.parse(r[0]) / 1000, v: r[1] })) }]} bicim={(v) => v.toFixed(0)} />
      <KaynakSatiri k={kuresel.indeed.kaynak} /></div> : null}
    <div className="kart"><h3>Türkiye ile ticaret (örneklem)</h3>
      {a3 === "TUR" ? <div className="kucuk">Türkiye seçili; ortaklar ticaret katmanında ve Ticaret modülünde.</div>
        : ortak?.length ? ortak.map((o: any) => <div className="liste-satir" key={o.akis}><span>{o.akis === "ithalat" ? "Türkiye'nin bu ülkeden ithalatı" : "Türkiye'nin bu ülkeye ihracatı"}</span><span className="sag num">{dolar(o.deger_usd, 0)}</span></div>)
          : <VeriYok>Comtrade örnekleminde bu ülkeyle kayıt yok.</VeriYok>}
      {ticaret ? <div className="kucuk" style={{ marginTop: 6 }}>{ticaret.kapsam_notu}</div> : null}
      <KaynakSatiri k={ticaret?.kaynak} />
    </div>
    <div className="kart"><h3>Araştırma kayıtları ({arastirma.length})</h3>
      {arastirma.length ? arastirma.slice(0, 12).map((r: any) => <div className="liste-satir tik" key={r.id} style={{ cursor: "pointer" }} onClick={() => onModul("lab", { id: r.id })}>
        <span className="mono">{r.id}</span><span className="kucuk">{(r.ad || "").slice(0, 60)}</span><span className="sag"><DurumRozet r={r} /></span></div>)
        : <VeriYok>Bu ülkeye etiketli araştırma kaydı yok.</VeriYok>}
    </div>
    <div className="kart"><h3>Coğrafi referans</h3>
      <div className="liste-satir"><span>Kıta / alt bölge</span><span className="sag">{u.kita} / {u.altbolge}</span></div>
      <div className="liste-satir"><span>Nüfus ({u.nufus_yil} tahmini)</span><span className="sag num">{sayi(u.nufus)}</span></div>
      <div className="liste-satir"><span>GSYH ({u.gsyh_yil}, milyon $)</span><span className="sag num">{sayi(u.gsyh_milyon_usd)}</span></div>
      <div className="kaynak-satir"><Rozet tur="referans" /> Natural Earth ülke öznitelikleri ({u.gsyh_yil}); güncel ekonomik veri değildir.</div>
    </div>
    <VeriYok>Enerji, mevzuat ve jeopolitik katmanları bu ülke için bağlı değil.</VeriYok>
  </>;
}

export function DurumRozet({ r }: { r: any }) {
  const d = r.durum, h = r.hukum;
  if (d === "kayitli") return <span className="rozet deneysel">sürüyor</span>;
  if (d === "iptal" || r.tur === "iptal") return <span className="rozet gri">iptal</span>;
  if (h === "gecti" || d === "gecti") return <span className="rozet iyi">geçti</span>;
  if (h === "gecmedi" || d === "gecmedi") return <span className="rozet hata">geçmedi</span>;
  return <span className="rozet gri">{d || "?"}</span>;
}

function TurkiyeOzet({ t, onModul }: { t: any; onModul: (m: string) => void }) {
  return <div className="kart"><h3>Türkiye erken uyarı sistemi <span className="sag"><Rozet tur="tahmini">model</Rozet></span></h3>
    <div className="liste-satir"><span>Rapor zamanı</span><span className="sag">{t.zaman} ({t.mod})</span></div>
    <div className="liste-satir"><span>Rejim</span><span className="sag">{t.rejim} (olasılık %{Math.round((t.rejim_olasilik?.[t.rejim] || 0) * 100)})</span></div>
    {(t.sinyaller || []).slice(0, 4).map((s: any, i: number) => <div className="liste-satir" key={i}><span className="rozet uyari">{s.sinif}</span><span>{s.varlik_adi}: {s.yon}</span><span className="sag kucuk">skor {s.skor}</span></div>)}
    <button className="btn" style={{ marginTop: 8 }} onClick={() => onModul("finans")}>Finans modülünde aç</button>
    <KaynakSatiri k={t.kaynak} />
  </div>;
}

function YakinLimanlar({ s, kuresel }: { s: any; kuresel: any }) {
  return null;
}

function Bogaz({ ad, kuresel }: { ad: string; kuresel: any }) {
  const seri = kuresel?.bogaz?.seri?.[ad] || [];
  const son = seri[seri.length - 1];
  return <>
    <div className="kart"><h3>{BOGAZ_TR[ad] || ad} <span className="sag"><Rozet tur="gercek" /></span></h3>
      {son ? <div className="ust-deger">
        <div className="deger"><div className="e">Gemi geçişi</div><div className="d">{sayi(son.gemi_toplam)}</div><div className="a">{son.tarih}</div></div>
        <div className="deger"><div className="e">Tanker</div><div className="d">{sayi(son.tanker)}</div></div>
        <div className="deger"><div className="e">Konteyner</div><div className="d">{sayi(son.konteyner)}</div></div>
      </div> : <VeriYok>Seri yok.</VeriYok>}
      <CizgiGrafik yuk={140} seriler={[{ ad: "Toplam", renk: "#f5b14a", noktalar: seri.map((r: any) => ({ t: Date.parse(r.tarih) / 1000, v: r.gemi_toplam })) }]} />
      <div className="kucuk">Konum: adlandırılmış geçidin yaklaşık merkezi (PortWatch kaydı koordinat içermez).</div>
      <KaynakSatiri k={kuresel?.bogaz?.kaynak} />
    </div>
  </>;
}

function Liman({ ad, kuresel }: { ad: string; kuresel: any }) {
  const l = (kuresel?.liman?.son || []).find((x: any) => x.ad === ad);
  return <div className="kart"><h3>{ad} limanı <span className="sag"><Rozet tur="gercek" /></span></h3>
    {l ? <><div className="ust-deger">
      <div className="deger"><div className="e">Gemi gelişi</div><div className="d">{l.gemi_gelis}</div><div className="a">{l.tarih}</div></div>
      <div className="deger"><div className="e">İthalat (ton)</div><div className="d">{sayi(Number(l.ithalat_ton))}</div></div>
      <div className="deger"><div className="e">İhracat (ton)</div><div className="d">{sayi(Number(l.ihracat_ton))}</div></div>
    </div><div className="kucuk" style={{ marginTop: 6 }}>Son kayıt {l.tarih}. Liman düzeyi seri IMF tarafından durduruldu (son_durum notu); güncel değildir.</div></> : <VeriYok>Kayıt yok.</VeriYok>}
    <KaynakSatiri k={kuresel?.liman?.kaynak} />
  </div>;
}

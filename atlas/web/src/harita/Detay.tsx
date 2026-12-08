// Harita seçimine bağlı sağ çekmece içeriği: ülke / bölge / şehir / liman / boğaz / kıta profili.
import React from "react";
import { Secim } from "./Harita";
import { KaynakSatiri, Rozet, VeriYok, CizgiGrafik } from "../Ortak";
import { sayi, dolar, zaman, GITHUB_DOSYA } from "../veri";
import { BOGAZ_TR, ULKE_ADI_EN_A3 } from "./koordinat";

const yil = new Date().getFullYear().toString();

export function Detay({ s, ulkeOz, kuresel, ticaret, ticaretAg, deneyler, turkiye, onSecim, onModul }:
  { s: Secim; ulkeOz: Record<string, any>; kuresel: any; ticaret: any; ticaretAg?: any; deneyler: any; turkiye: any; onSecim: (s: Secim) => void; onModul: (m: string, ek?: any) => void }) {
  if (s.tur === "dunya") return <Dunya kuresel={kuresel} />;
  if (s.tur === "kita") return <Kita s={s} ulkeOz={ulkeOz} kuresel={kuresel} onSecim={onSecim} />;
  if (s.tur === "ulke") return <Ulke a3={s.a3} ulkeOz={ulkeOz} kuresel={kuresel} ticaret={ticaret} ticaretAg={ticaretAg} deneyler={deneyler} turkiye={turkiye} onModul={onModul} onSecim={onSecim} />;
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

// Ülke paneli: önce "veri envanteri" (her kaynağın dönemi ve güncelliği tek tabloda), sonra yalnız verisi olan kartlar.
// Farklı dönemlerin yan yana durması kaçınılmaz; amaç bunu gizlemek değil, her satırda açıkça göstermek.
const gunFark = (t?: string | null) => (t ? Math.floor((Date.now() - Date.parse(t)) / 864e5) : null);
function Guncellik({ gun, esik }: { gun: number | null; esik: number }) {
  if (gun === null) return <span className="rozet gri">—</span>;
  return gun <= esik ? <span className="rozet iyi">{gun} gün</span> : <span className="rozet uyari" title="Bu kaynak için beklenen güncelleme aralığını aştı">{gun} gün · eski</span>;
}

function Ulke({ a3, ulkeOz, kuresel, ticaret, ticaretAg, deneyler, turkiye, onModul, onSecim }: any) {
  const u = ulkeOz[a3]; if (!u) return <VeriYok>Ülke bilgisi yok.</VeriYok>;
  const weo = kuresel?.weo, w = weo?.ulke?.[u.iso] || weo?.ulke?.[a3], buYil = weo?.bu_yil || new Date().getFullYear();
  const yillar = w ? Array.from(new Set(Object.values(w).flatMap((x: any) => Object.keys(x)))).sort() : [];
  const ortak = ticaret?.ortaklar?.filter((o: any) => String(o.m49) === String(Number(u.n3)));
  const arastirma = (deneyler?.sicil || []).filter((r: any) => r._alan?.ulke && String(r._alan.ulke).split("+").some((k: string) => k.split("-")[0] === u.a2));
  const pwAd = Object.keys(kuresel?.pw_bolge?.seri || {}).find((k) => k === u.en || ULKE_ADI_EN_A3[k] === a3);
  const pwHam = pwAd ? kuresel.pw_bolge.seri[pwAd] : null;
  const ESKI = 365;   // bir yıldan eski seri grafik olarak gösterilmez (güncel izlenim verir); envanterde yazılır
  const pw = pwHam && (gunFark(pwHam[pwHam.length - 1]?.tarih) ?? 0) <= ESKI ? pwHam : null;
  const indeed = kuresel?.indeed?.seri?.[u.a2];
  const limanlar = (kuresel?.liman?.son || []).filter((l: any) => l.ulke === a3);
  const agCikis = (ticaretAg?.akislar || []).filter((f: any) => f.r === a3).sort((x: any, y: any) => y.v - x.v);
  const agGiris = (ticaretAg?.akislar || []).filter((f: any) => f.p === a3).sort((x: any, y: any) => y.v - x.v);
  const pwSon = pw?.[pw.length - 1]?.tarih, inSon = indeed?.[indeed.length - 1]?.[0], limSon = limanlar.map((l: any) => l.tarih).sort().pop();
  const ad = (k: string) => ulkeOz[k]?.ad || k;

  // envanter: kaynak · ne ölçer · dönem · güncellik (beklenen güncelleme aralığına göre)
  const env: { ad: string; tur: string; donem: string; gun: number | null; esik: number }[] = [];
  if (w) env.push({ ad: "IMF WEO makro", tur: "tahmini", donem: `${yillar[0]}–${yillar[yillar.length - 1]} (${buYil} ve sonrası tahmin)`, gun: gunFark(weo?.ulke_anlik?.[u.iso] || weo?.ulke_anlik?.[a3] || weo?.anlik), esik: 200 });
  if (agCikis.length || agGiris.length) env.push({ ad: "Küresel ticaret (Comtrade)", tur: "gercek", donem: `${ticaretAg.yil} yıllık`, gun: null, esik: 0 });
  if (ortak?.length) env.push({ ad: "Türkiye ithalat örneklemi", tur: "gercek", donem: `${ticaret.yil} yıllık`, gun: null, esik: 0 });
  if (pwHam) env.push({ ad: "Liman çağrıları (PortWatch)", tur: "gercek", donem: pw ? "günlük" : "günlük · bir yıldan eski, gösterilmiyor", gun: gunFark(pwHam[pwHam.length - 1]?.tarih), esik: 21 });
  if (limanlar.length) env.push({ ad: "İzlenen limanlar (PortWatch)", tur: "gercek", donem: "günlük", gun: gunFark(limSon), esik: 21 });
  if (indeed) env.push({ ad: "İş ilanı endeksi (Indeed)", tur: "gercek", donem: "günlük", gun: gunFark(inSon), esik: 14 });
  if (a3 === "TUR" && turkiye) env.push({ ad: "Türkiye erken uyarı", tur: "tahmini", donem: "haftalık model", gun: gunFark(turkiye.zaman), esik: 9 });
  const yok = [!w && "IMF makro", !(agCikis.length || agGiris.length) && "küresel ticaret", !pwHam && "liman çağrıları", !indeed && "iş ilanı"].filter(Boolean) as string[];

  return <>
    <div className="kart"><h3>Bu ülke için veri</h3>
      <table className="tablo envanter"><thead><tr><th>Kaynak</th><th>Dönem</th><th>Güncellik</th></tr></thead><tbody>
        {env.map((e) => <tr key={e.ad}><td>{e.ad} <Rozet tur={e.tur} /></td><td className="kucuk">{e.donem}</td><td>{e.esik ? <Guncellik gun={e.gun} esik={e.esik} /> : <span className="kucuk">yıllık seri</span>}</td></tr>)}
      </tbody></table>
      <div className="kucuk" style={{ marginTop: 6 }}>Kaynaklar farklı dönemleri ölçer; aynı satırda değil, kendi kartında ve kendi tarihiyle okunmalıdır.{yok.length ? ` Bu ülke için olmayan: ${yok.join(", ")}.` : ""}</div>
    </div>
    {w && <div className="kart"><h3>Makro (IMF WEO) <span className="sag"><Rozet tur="tahmini">IMF tahmini</Rozet></span></h3>
      <table className="tablo"><thead><tr><th>Gösterge</th>{yillar.map((y) => <th key={y} className="num">{y}<div className="kucuk" style={{ textTransform: "none", fontWeight: 400 }}>{Number(y) < buYil ? "IMF derlemesi" : "tahmin"}</div></th>)}</tr></thead><tbody>
        {Object.entries(w).map(([g, v]: any) => <tr key={g}><td>{g === "NGDP_RPCH" ? "Reel büyüme %" : g === "PCPIPCH" ? "Enflasyon (TÜFE ort.) %" : g}</td>{yillar.map((y) => <td key={y} className={`num ${Number(y) >= buYil ? "tahmin-deger" : ""}`}>{v[y] ?? "—"}</td>)}</tr>)}
      </tbody></table>
      <div className="kucuk" style={{ marginTop: 6 }}>Bütün ülkeler için aynı IMF yayını ve aynı yıllar: ülkeler arasında karşılaştırılabilir. Geçmiş yıllar IMF'nin derlediği değerdir; bazı ülkelerde son yıl hâlâ IMF tahmini olabilir.</div>
      <KaynakSatiri k={weo?.kaynak} /></div>}
    {a3 === "TUR" && turkiye ? <TurkiyeOzet t={turkiye} onModul={onModul} /> : null}
    {(agCikis.length > 0 || agGiris.length > 0) && <div className="kart"><h3>Ticaret bağlantıları {ticaretAg.yil} <span className="sag"><Rozet tur="gercek">UN Comtrade</Rozet></span></h3>
      {agCikis.length > 0 && <><div className="kucuk alt-baslik-kucuk">En büyük ihracat ortakları (bu ülkenin beyanı)</div>
        {agCikis.slice(0, 6).map((f: any) => <div className="liste-satir tik" key={f.p} onClick={() => onSecim?.({ tur: "ulke", a3: f.p, ad: ad(f.p), kita: ulkeOz[f.p]?.kita || "" })}><span>{ad(f.p)}</span><span className="sag num">{dolar(f.v, 0)}</span></div>)}</>}
      {agGiris.length > 0 && <><div className="kucuk alt-baslik-kucuk">Bu ülkeye ihracat yapan büyük ekonomiler (onların beyanı)</div>
        {agGiris.slice(0, 6).map((f: any) => <div className="liste-satir tik" key={f.r} onClick={() => onSecim?.({ tur: "ulke", a3: f.r, ad: ad(f.r), kita: ulkeOz[f.r]?.kita || "" })}><span>{ad(f.r)}</span><span className="sag num">{dolar(f.v, 0)}</span></div>)}</>}
      {ortak?.length ? <><div className="kucuk alt-baslik-kucuk">Türkiye ithalat taraması örneklemi ({ticaret.yil}, kısmi)</div>
        {ortak.map((o: any) => <div className="liste-satir" key={o.akis}><span>{o.akis === "ithalat" ? "Türkiye'nin bu ülkeden ithalatı" : "Türkiye'nin bu ülkeye ihracatı"}</span><span className="sag num">{dolar(o.deger_usd, 0)}</span></div>)}</> : null}
      <div className="kucuk" style={{ marginTop: 6 }}>{ticaretAg.kapsam_notu}</div>
      <KaynakSatiri k={ticaretAg.kaynak} /></div>}
    {(pw || limanlar.length > 0) && <div className="kart"><h3>Lojistik (IMF PortWatch) <span className="sag"><Rozet tur="gercek" /></span></h3>
      {pw && <><CizgiGrafik yuk={130} seriler={[{ ad: "Gemi gelişi", renk: "#39a7ff", noktalar: pw.map((r: any) => ({ t: Date.parse(r.tarih) / 1000, v: r.gemi_gelis })) }]} />
        <div className="kucuk">Son kayıt {pwSon}: {sayi(pw[pw.length - 1]?.gemi_gelis)} gemi gelişi</div>
        {(gunFark(pwSon) ?? 0) > 21 ? <div className="uyari-kutu" style={{ marginTop: 6 }}>Eski veri: son kayıt {gunFark(pwSon)} gün önce; güncel durumu yansıtmaz.</div> : null}</>}
      {limanlar.map((l: any) => <div key={l.id} className="liste-satir"><span>{l.ad}</span><span className="sag kucuk">{l.tarih}: {l.gemi_gelis} gemi</span></div>)}
      <KaynakSatiri k={kuresel?.pw_bolge?.kaynak} /></div>}
    {indeed ? <div className="kart"><h3>İş ilanı endeksi (Indeed) <span className="sag"><Rozet tur="gercek" /></span></h3>
      <CizgiGrafik yuk={120} seriler={[{ ad: "Endeks", renk: "#2de2c5", noktalar: indeed.map((r: any) => ({ t: Date.parse(r[0]) / 1000, v: r[1] })) }]} bicim={(v) => v.toFixed(0)} />
      <KaynakSatiri k={kuresel.indeed.kaynak} /></div> : null}
    {arastirma.length > 0 && <div className="kart"><h3>Araştırma kayıtları ({arastirma.length})</h3>
      {arastirma.slice(0, 12).map((r: any) => <div className="liste-satir tik" key={r.id} style={{ cursor: "pointer" }} onClick={() => onModul("lab", { id: r.id })}>
        <span className="mono">{r.id}</span><span className="kucuk">{(r.ad || "").slice(0, 60)}</span><span className="sag"><DurumRozet r={r} /></span></div>)}</div>}
    <div className="kucuk soluk" style={{ margin: "4px 2px 12px" }}>{u.kita} / {u.altbolge} · nüfus ≈ {sayi(u.nufus)} ({u.nufus_yil}, Natural Earth coğrafi referans)</div>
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

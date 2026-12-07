import React, { useEffect, useMemo, useState } from "react";
import { Durum, useVeri, sayi, yuzde, dolar, zaman, yas, GITHUB_DOSYA } from "./veri";
import { KaynakSatiri, Rozet, VeriYok, Yukleniyor, CizgiGrafik, Lejant } from "./Ortak";
import { DurumRozet } from "./harita/Detay";

// =====================================================================================  FİNANS
export function Finans({ portfoy, turkiye, kuresel }: { portfoy: Durum<any>; turkiye: Durum<any>; kuresel: Durum<any> }) {
  const [sekme, setSekme] = useState("P1");
  return <div className="sayfa">
    <h1>Finansal operasyon merkezi</h1>
    <p className="aciklama">P1 ve P2 <b>sanal</b> (kâğıt işlem) deneyleridir; gerçek emir yoktur. İki portföy ayrı kurallarla aynı sinyallerden beslenir; toplamları gerçek bir bakiye değildir ve burada toplanmaz.</p>
    <div className="sekmeler">{[["P1", "P1 karar portföyü"], ["P2", "P2 izleme (oynaklık hedefi)"], ["v3", "Sinyal defteri (v3)"], ["tr", "Türkiye erken uyarı"], ["dijital", "Dijital piyasalar"]].map(([k, a]) =>
      <button key={k} className={sekme === k ? "etkin" : ""} onClick={() => setSekme(k)}>{a}</button>)}</div>
    <Yukleniyor d={portfoy} ad="Portföy kayıtları" />
    {portfoy.veri && (sekme === "P1" || sekme === "P2") && <Portfoy p={portfoy.veri[sekme]} />}
    {portfoy.veri && sekme === "v3" && <V3 v={portfoy.veri.v3_sinyal} />}
    {sekme === "tr" && <><Yukleniyor d={turkiye} ad="Türkiye raporu" />{turkiye.veri && <TurkiyeRapor t={turkiye.veri} />}</>}
    {sekme === "dijital" && <Dijital k={kuresel.veri} />}
  </div>;
}

function Portfoy({ p }: { p: any }) {
  const [sec, setSec] = useState<any>(null);
  if (!p) return <VeriYok>Portföy kaydı yok.</VeriYok>;
  const d = p.durum || {}; const son = p.seri[p.seri.length - 1];
  const gruplar: Record<string, any[]> = { acik: [], kapandi: [], reddedildi: [], diger: [] };
  for (const r of p.islemler) (gruplar[r.durum] || gruplar.diger).push(r);
  const bayat = yas(p.son_calisma_iso);
  return <>
    <div className="uyari-kutu"><b>{p.ad}</b> — {p.aciklama}. <Rozet tur="sanal" /> {p.uyari}</div>
    {d.durduruldu ? <div className="hata-kutu">Bu portföy durduruldu (durdurma kuralı tetiklendi).</div> : null}
    <div className="ust-deger">
      <div className="deger"><div className="e">Cüzdan (gerçekleşen)</div><div className="d">{dolar(d.cuzdan)}</div><div className="a">başlangıç 1.000,00 $ · {zaman(p.baslangic_iso)}</div></div>
      <div className="deger"><div className="e">MTM özkaynak</div><div className="d">{dolar(d.son_mtm)}</div><div className="a">açık K/Z {dolar((d.son_mtm ?? NaN) - (d.cuzdan ?? NaN))}</div></div>
      <div className="deger"><div className="e">Toplam getiri</div><div className={`d ${(d.son_mtm ?? 1000) >= 1000 ? "pozitif" : "negatif"}`}>{yuzde((d.son_mtm ?? NaN) / 1000 - 1, 2)}</div><div className="a">tepe {dolar(d.tepe_mtm)}</div></div>
      <div className="deger"><div className="e">Düşüş (tepe → şimdi)</div><div className="d">{yuzde(son?.dd, 2)}</div><div className="a">açık pozisyon {son?.acik ?? "—"}</div></div>
      <div className="deger"><div className="e">İşlem</div><div className="d">{gruplar.kapandi.length} kapandı · {gruplar.acik.length} açık</div><div className="a">{gruplar.reddedildi.length} sinyal reddedildi</div></div>
      <div className="deger"><div className="e">Son motor çalışması</div><div className="d" style={{ fontSize: 15 }}>{zaman(p.son_calisma_iso, true)}</div><div className={`a ${bayat.saat > 6 ? "negatif" : ""}`}>{bayat.metin}{bayat.saat > 6 ? " — gecikmiş (beklenen ≤ 4 saat)" : ""}</div></div>
    </div>
    {son?.veri_sorun ? <div className="uyari-kutu" style={{ marginTop: 10 }}>Son kayıtta veri sorunu işareti var (veri_sorun={son.veri_sorun}, fiyat_eksik={son.fiyat_eksik}).</div> : null}
    <div className="kart" style={{ marginTop: 12 }}><h3>Özkaynak eğrisi <span className="sag"><Lejant seriler={[{ ad: "MTM", renk: "#2de2c5" }, { ad: "Cüzdan", renk: "#b48cff" }]} /></span></h3>
      {p.seri.length < 3 ? <VeriYok>Henüz {p.seri.length} kayıt var; eğri için yeterli değil. Portföy {zaman(p.baslangic_iso)} tarihinde başladı.</VeriYok> :
        <CizgiGrafik seriler={[{ ad: "MTM", renk: "#2de2c5", noktalar: p.seri.map((r: any) => ({ t: Date.parse(r.ts) / 1000, v: r.mtm })) }, { ad: "Cüzdan", renk: "#b48cff", noktalar: p.seri.map((r: any) => ({ t: Date.parse(r.ts) / 1000, v: r.cuzdan })) }]} bicim={(v) => v.toFixed(0) + " $"} />}
    </div>
    {(["acik", "kapandi", "reddedildi", "diger"] as const).map((g) => gruplar[g].length ? <div className="kart" key={g}>
      <h3>{{ acik: "Açık pozisyonlar", kapandi: "Kapanan işlemler", reddedildi: "Reddedilen sinyaller (kabul/ret nedenleri)", diger: "Diğer kayıtlar" }[g]} ({gruplar[g].length})</h3>
      <div style={{ overflowX: "auto" }}><table className="tablo"><thead><tr><th>Sinyal</th><th>Coin</th><th>Strateji</th><th>Yön</th><th>Durum / neden</th><th className="num">Giriş</th><th className="num">Stop</th><th className="num">Çıkış</th><th className="num">Net</th><th className="num">R</th></tr></thead>
        <tbody>{gruplar[g].map((r: any, i: number) => <tr key={i} className={`tik ${sec === r ? "secili" : ""}`} onClick={() => setSec(sec === r ? null : r)}>
          <td>{zaman(r.sinyal_ts_iso, true)}</td><td>{r.sembol}</td><td className="mono kucuk">{r.aday}</td><td>{Number(r.yon) > 0 ? "uzun" : Number(r.yon) < 0 ? "kısa" : "—"}</td>
          <td>{r.durum}{r.neden ? <div className="kucuk">{r.neden}</div> : null}</td><td className="num">{r.giris ?? "—"}</td><td className="num">{r.stop ?? "—"}</td><td className="num">{r.cikis ?? "—"}</td>
          <td className="num">{r.net_usd ?? r.net ?? "—"}</td><td className="num">{r.R ?? r.R_kotumser ?? "—"}</td></tr>)}</tbody></table></div>
      {sec && gruplar[g].includes(sec) && <div className="kart" style={{ marginTop: 10, background: "var(--panel2)" }}><h3>Kayıt ayrıntısı (tüm alanlar — karar gerekçesi dahil)</h3>
        <table className="tablo"><tbody>{Object.entries(sec).filter(([, v]) => v !== null && v !== "").map(([k, v]) => <tr key={k}><td className="mono kucuk">{k}</td><td className="mono">{String(v)}</td></tr>)}</tbody></table></div>}
    </div> : null)}
    <div className="kart"><h3>Kaynak</h3><KaynakSatiri k={p.kaynak} /></div>
  </>;
}

function V3({ v }: { v: any }) {
  if (!v) return <VeriYok>v3 defteri alınamadı.</VeriYok>;
  const kol = v.son.length ? Object.keys(v.son[0]).filter((k) => ["sinyal_ts", "sembol", "aday", "yon", "skor", "secildi", "durum", "portfoy", "giris", "cikis_nedeni", "R_fiyat", "net_fiyat"].includes(k)) : [];
  return <div className="kart"><h3>v3 canlı uyarı defteri — son {v.son.length} / {v.satir} satır <span className="sag"><Rozet tur="deneysel" /></span></h3>
    <div className="kucuk" style={{ marginBottom: 8 }}>P1/P2'nin sinyal kaynağı. "secildi" modelin kararı; portföy kuralları ayrıca uygulanır.</div>
    <div style={{ overflowX: "auto" }}><table className="tablo"><thead><tr>{kol.map((k) => <th key={k}>{k}</th>)}</tr></thead><tbody>
      {[...v.son].reverse().map((r: any, i: number) => <tr key={i}>{kol.map((k) => <td key={k} className="mono kucuk">{k === "sinyal_ts" ? zaman(Number(r[k]), true) : r[k]}</td>)}</tr>)}</tbody></table></div>
    <KaynakSatiri k={v.kaynak} />
  </div>;
}

function TurkiyeRapor({ t }: { t: any }) {
  return <>
    <div className="kart"><h3>Rejim ve sinyaller <span className="sag"><Rozet tur="tahmini">model çıktısı</Rozet></span></h3>
      <div className="liste-satir"><span>Rapor</span><span className="sag">{t.zaman} · {t.mod}</span></div>
      <div className="liste-satir"><span>Rejim</span><span className="sag">{t.rejim} — {Object.entries(t.rejim_olasilik || {}).map(([k, v]: any) => `${k} %${Math.round(v * 100)}`).join(" · ")}</span></div>
      {(t.sinyaller || []).map((s: any, i: number) => <div key={i} className="kart" style={{ background: "var(--panel2)", marginTop: 8 }}>
        <div><span className="rozet uyari">{s.sinif}</span> <b>{s.varlik_adi}</b> · {s.ufuk_aciklama} · skor {s.skor}</div>
        <div style={{ marginTop: 4 }}>{s.yon}</div>
        {s.neden ? <div className="kucuk" style={{ marginTop: 4 }}>{Array.isArray(s.neden) ? s.neden.join(" · ") : String(s.neden)}</div> : null}
        {s.gecersizlik ? <div className="kucuk">Geçersizlik: {String(s.gecersizlik)}</div> : null}
        {s.gecmis_isabet ? <div className="kucuk">Geçmiş isabet: {JSON.stringify(s.gecmis_isabet)}</div> : null}
      </div>)}
      <KaynakSatiri k={t.kaynak} />
    </div>
    <div className="kart"><h3>Son değerler ({Object.keys(t.son_degerler || {}).length} seri)</h3>
      <table className="tablo"><thead><tr><th>Seri</th><th>Son tarih</th><th className="num">Değer</th></tr></thead><tbody>
        {Object.entries(t.son_degerler || {}).map(([ad, s]: any) => { const k = Object.keys(s).sort(); const son = k[k.length - 1]; return <tr key={ad}><td>{ad.replace(/^\d+ /, "")}</td><td>{son}</td><td className="num">{sayi(s[son], 2)}</td></tr>; })}
      </tbody></table></div>
    <div className="kart"><h3>Veri sağlığı</h3><table className="tablo"><thead><tr><th>Değişken</th><th>Kaynak</th><th>Son veri</th><th>Durum</th></tr></thead><tbody>
      {(t.saglik || []).map((s: any) => <tr key={s.no}><td>{s.degisken}</td><td>{s.kaynak}</td><td>{s.son_veri}</td><td>{s.cekim_durumu === "ok" && !s.kesinti ? <span className="rozet iyi">ok</span> : <span className="rozet hata">{s.cekim_durumu}{s.kesinti ? " · kesinti" : ""}</span>}</td></tr>)}
    </tbody></table></div>
  </>;
}

function Dijital({ k }: { k: any }) {
  const s = k?.kripto_kuresel?.satir || [];
  return <div className="kart"><h3>Küresel kripto piyasası <span className="sag"><Rozet tur="gercek" /></span></h3>
    <div className="kucuk">Kripto piyasalarının coğrafi konumu yoktur; haritada bir ülkeye bağlanmaz.</div>
    {s.length ? <table className="tablo"><thead><tr><th>Tarih</th><th className="num">Toplam değer</th><th className="num">24 s hacim</th><th className="num">BTC payı</th><th className="num">Aktif coin</th></tr></thead><tbody>
      {[...s].reverse().map((r: any, i: number) => <tr key={i}><td>{r.tarih}</td><td className="num">{sayi(Number(r.toplam_deger_usd) / 1e12, 2)} T$</td><td className="num">{sayi(Number(r.hacim_24s_usd) / 1e9, 1)} Mr$</td><td className="num">%{r.btc_pay}</td><td className="num">{sayi(Number(r.aktif_coin))}</td></tr>)}
    </tbody></table> : <VeriYok>Kayıt yok.</VeriYok>}
    <KaynakSatiri k={k?.kripto_kuresel?.kaynak} />
  </div>;
}

// =====================================================================================  TİCARET
export function Ticaret({ ticaret, geo }: { ticaret: Durum<any>; geo: any }) {
  const t = ticaret.veri;
  const n3ad = useMemo(() => { const m: Record<string, string> = {}; if (geo) for (const u of Object.values<any>(geo.ulkeOz)) if (u.n3) m[String(Number(u.n3))] = u.ad; return m; }, [geo]);
  return <div className="sayfa">
    <h1>Uluslararası ticaret ve fırsat merkezi</h1>
    <p className="aciklama">Bu modül yalnız depodaki gerçek ticaret kayıtlarını gösterir. <b>Teyitli alıcı, tedarikçi, teklif veya nakliye kaydı yoktur</b>; olmayan fırsat gösterilmez.</p>
    <Yukleniyor d={ticaret} ad="Ticaret verisi" />
    {t && <div className="iki-sutun">
      <div className="kart"><h3>Türkiye — ortak ülkeler ({t.yil}) <span className="sag"><Rozet tur="gercek" /></span></h3>
        <div className="uyari-kutu">{t.kapsam_notu}</div>
        <table className="tablo"><thead><tr><th>Ortak</th><th>Akış</th><th className="num">Değer</th></tr></thead><tbody>
          {t.ortaklar.slice(0, 60).map((o: any, i: number) => <tr key={i}><td>{n3ad[String(o.m49)] || `M49 ${o.m49}`}</td><td>{o.akis}</td><td className="num">{dolar(o.deger_usd, 0)}</td></tr>)}</tbody></table>
        <KaynakSatiri k={t.kaynak} />
      </div>
      <div className="kart"><h3>İthalat ikamesi kısa listesi <span className="sag"><Rozet tur="tahmini">tarama</Rozet></span></h3>
        {t.rapor?.kisa_liste ? Object.entries(t.rapor.kisa_liste).map(([kod, r]: any) => <div key={kod} className="liste-satir">
          <span className="mono">{kod}</span><span>{r.ad}</span><span className="sag kucuk">TR {dolar(r.tr_deger, 0)} · birim fiyat {r.tr_bf} → kaynak {r.kaynak_bf}</span></div>) : <VeriYok>Kısa liste yok.</VeriYok>}
        <div className="kucuk" style={{ marginTop: 6 }}>Rapor {t.rapor?.zaman} · taranan kod {t.rapor?.taranan_kod}. Kısa liste fiyat farkı taramasıdır; alıcı/tedarikçi teyidi değildir.</div>
        <VeriYok>Teklif, nakliye, gümrük ve komisyon hesabı bağlı değil.</VeriYok>
      </div>
    </div>}
  </div>;
}

// =====================================================================================  ARAŞTIRMA LAB
export function Lab({ deneyler, hafiza, ek }: { deneyler: Durum<any>; hafiza: Durum<any>; ek: any }) {
  const [sekme, setSekme] = useState("sicil");
  const [q, setQ] = useState(""); const [tur, setTur] = useState(""); const [durum, setDurum] = useState("");
  const [sec, setSec] = useState<string | null>(ek?.id ?? null);
  useEffect(() => { if (ek?.id) { setSec(ek.id); setSekme("sicil"); } }, [ek]);
  const S = deneyler.veri?.sicil || [];
  const turler = Array.from(new Set(S.map((r: any) => r.tur))).sort() as string[];
  const filtre = S.filter((r: any) => (!tur || r.tur === tur) && (!durum || (durum === "gecmedi" ? (r.hukum === "gecmedi" || r.durum === "gecmedi") : durum === "gecti" ? (r.hukum === "gecti" || r.durum === "gecti") : r.durum === durum))
    && (!q || (r.id + " " + (r.ad || "") + " " + (r.not || r.not_ || "")).toLocaleLowerCase("tr").includes(q.toLocaleLowerCase("tr"))));
  const secR = S.find((r: any) => r.id === sec);
  const h3 = deneyler.veri?.hiz3;
  return <div className="sayfa">
    <h1>Araştırma laboratuvarı</h1>
    <p className="aciklama">Deney sicili, ön kayıtlar, dersler ve başarısız yöntemler doğrudan depodan okunur. Başarısız ve iptal edilen denemeler gizlenmez.</p>
    <div className="sekmeler">{[["sicil", `Deney sicili (${S.length})`], ["ileri", "Süren deneyler"], ["dersler", `Dersler (${hafiza.veri?.dersler?.length ?? "…"})`], ["onkayit", `Ön kayıtlar (${hafiza.veri?.on_kayitlar?.length ?? "…"})`]].map(([k, a]) =>
      <button key={k} className={sekme === k ? "etkin" : ""} onClick={() => setSekme(k)}>{a}</button>)}</div>
    <Yukleniyor d={deneyler} ad="Sicil" />
    {sekme === "sicil" && deneyler.veri && <div className="iki-sutun">
      <div className="kart">
        <div className="form-izgara" style={{ marginBottom: 10 }}>
          <label>Ara<input className="giris" value={q} onChange={(e) => setQ(e.target.value)} placeholder="kimlik, ad, not" /></label>
          <label>Tür<select className="giris" value={tur} onChange={(e) => setTur(e.target.value)}><option value="">hepsi</option>{turler.map((t) => <option key={t}>{t}</option>)}</select></label>
          <label>Durum<select className="giris" value={durum} onChange={(e) => setDurum(e.target.value)}><option value="">hepsi</option><option value="kayitli">sürüyor</option><option value="gecti">geçti</option><option value="gecmedi">geçmedi</option><option value="sonuclandi">sonuçlandı</option><option value="iptal">iptal</option></select></label>
        </div>
        <div className="kucuk" style={{ marginBottom: 6 }}>{filtre.length} kayıt</div>
        <div style={{ maxHeight: "62vh", overflowY: "auto" }}><table className="tablo"><thead><tr><th>Kimlik</th><th>Tür</th><th>Durum</th><th>Kayıt</th></tr></thead><tbody>
          {[...filtre].reverse().map((r: any) => <tr key={r.id} className={`tik ${sec === r.id ? "secili" : ""}`} onClick={() => setSec(r.id)}>
            <td><div className="mono">{r.id}</div><div className="kucuk">{(r.ad || "").slice(0, 90)}</div></td><td className="kucuk">{r.tur}</td><td><DurumRozet r={r} /></td><td className="kucuk">{zaman(r.kayit_zamani, true)}</td></tr>)}
        </tbody></table></div>
        <KaynakSatiri k={deneyler.veri.kaynak?.[0]} />
      </div>
      <div>{secR ? <div className="kart"><h3>{secR.id} <span className="sag"><DurumRozet r={secR} /></span></h3>
        <div style={{ fontWeight: 600, marginBottom: 8 }}>{secR.ad}</div>
        <table className="tablo"><tbody>{Object.entries(secR).filter(([k, v]) => k !== "_alan" && v !== null && v !== "" && k !== "ad").map(([k, v]) =>
          <tr key={k}><td className="mono kucuk" style={{ width: 120 }}>{k}</td><td className="sarili">{k === "on_kayit" && typeof v === "string" && v.startsWith("docs/") ? <a href={GITHUB_DOSYA(v.split(" ")[0])} target="_blank" rel="noreferrer">{String(v)}</a> : k.endsWith("zamani") ? zaman(String(v)) : String(v)}</td></tr>)}</tbody></table>
        {secR._alan ? <div className="kucuk" style={{ marginTop: 8 }}>Alan: {secR._alan.alan} · ülke {secR._alan.ulke} · varlık {secR._alan.varlik_turu} · veri {secR._alan.veri_kaynagi}{secR._alan.veri_hazirdi === "1" ? " (veri önceden hazırdı)" : ""}</div> : null}
      </div> : <VeriYok>Ayrıntı için soldan bir kayıt seçin.</VeriYok>}</div>
    </div>}
    {sekme === "ileri" && deneyler.veri && <>
      <div className="kart"><h3>E-HIZ-3 — önceden limit emir, 72 saat <span className="sag"><Rozet tur="sanal" /></span></h3>
        {h3 ? <>
          <div className="ust-deger"><div className="deger"><div className="e">İşlenen pencere</div><div className="d">{h3.islenen} / {h3.toplam}</div></div>
            <div className="deger"><div className="e">Eksik pencere</div><div className={`d ${h3.eksik ? "negatif" : ""}`}>{h3.eksik}</div><div className="a">≥5 eksik → sonuç geçersiz</div></div>
            {h3.telafi !== undefined && <div className="deger"><div className="e">Telafi (gecikmeli işlenen)</div><div className={`d ${h3.telafi ? "uyari-metin" : ""}`}>{h3.telafi}</div><div className="a">geçerli; zamanında izlenmiş sayılmaz</div></div>}</div>
          {h3.zaman_notu && <div className="kucuk" style={{ marginTop: 8 }}>{h3.zaman_notu}</div>}
          {h3.sonuc_notu ? <div className="uyari-kutu" style={{ marginTop: 10 }}>{h3.sonuc_notu}</div> : <pre className="sarili kucuk">{JSON.stringify(h3.sonuc?.birincil, null, 1)}</pre>}
          <table className="tablo"><thead><tr><th>Pencere (UTC başlangıç)</th><th>Durum</th><th className="num">Coin</th><th className="num">Aday dk</th><th>Planlanan işlenme</th><th>İşlenme (çıkarım)</th><th className="num">Süre</th><th className="num">API hata</th></tr></thead><tbody>
            {h3.pencereler.map((w: any) => <tr key={w.baslangic}><td>{zaman(w.baslangic, true)}</td><td>{w.durum === "islendi" ? <span className="rozet iyi">işlendi</span> : <span className="rozet hata">{w.durum}</span>}{w.neden ? <div className="kucuk">{w.neden}</div> : null}</td>
              <td className="num">{w.verili ?? "—"}</td><td className="num">{w.aday_dk ?? "—"}</td>
              <td className="kucuk">{w.planlanan ? zaman(w.planlanan, true) : "—"}</td>
              <td className="kucuk">{w.islenme ? <>{zaman(w.islenme, true)} {w.zamanlama === "zamanında" ? <span className="rozet iyi">zamanında</span> : <span className="rozet uyari" title="Planlanandan 1 saatten geç; sonraki çalışmada telafi edildi">telafi +{w.gecikme_saat} sa</span>}</> : "bilinmiyor"}</td>
              <td className="num">{w.sure_sn ? w.sure_sn + " sn" : "—"}</td><td className="num">{w.cagri_hata ?? "—"}</td></tr>)}</tbody></table>
          <KaynakSatiri k={h3.kaynak} /></> : <VeriYok>E-HIZ-3 durumu alınamadı.</VeriYok>}
      </div>
      <div className="kart"><h3>Süren (kayıtlı) sicil girdileri</h3>
        {S.filter((r: any) => r.durum === "kayitli").map((r: any) => <div key={r.id} className="liste-satir"><span className="mono">{r.id}</span><span className="kucuk">{(r.ad || "").slice(0, 100)}</span><span className="sag kucuk">{zaman(r.kayit_zamani, true)}</span></div>)}
      </div>
      <div className="kart"><h3>İstisnai koşul izleme olayları ({deneyler.veri.kosul_olaylari?.length ?? 0})</h3>
        {deneyler.veri.kosul_olaylari?.length ? <table className="tablo"><thead><tr>{Object.keys(deneyler.veri.kosul_olaylari[0]).slice(0, 7).map((k) => <th key={k}>{k}</th>)}</tr></thead><tbody>
          {deneyler.veri.kosul_olaylari.map((r: any, i: number) => <tr key={i}>{Object.values(r).slice(0, 7).map((v: any, j) => <td key={j} className="kucuk mono">{String(v)}</td>)}</tr>)}</tbody></table> : <VeriYok>Henüz olay yok.</VeriYok>}
      </div>
    </>}
    {sekme === "dersler" && <><Yukleniyor d={hafiza} ad="Dersler" />{hafiza.veri?.dersler?.slice().reverse().map((d: any) => <div className="kart" key={d.id}><h3 className="mono">{d.id}</h3>
      <div className="kucuk">{d.aile}</div>{d.ders ? <p>{d.ders}</p> : null}{d.kural ? <div className="uyari-kutu"><b>Kural:</b> {d.kural}</div> : null}
      {d.kanit?.length ? <ul className="kucuk">{d.kanit.map((k: string, i: number) => <li key={i}>{k}</li>)}</ul> : null}{d.acik_soru ? <div className="kucuk">Açık soru: {d.acik_soru}</div> : null}</div>)}</>}
    {sekme === "onkayit" && <div className="kart"><table className="tablo"><thead><tr><th>Ön kayıt</th><th>İlk commit</th></tr></thead><tbody>
      {(hafiza.veri?.on_kayitlar || []).slice().reverse().map((o: any) => <tr key={o.dosya}><td><a href={GITHUB_DOSYA(o.dosya)} target="_blank" rel="noreferrer">{o.baslik || o.dosya}</a><div className="kucuk mono">{o.dosya}</div></td><td className="kucuk">{zaman(o.commit_zamani, true)}</td></tr>)}
    </tbody></table></div>}
  </div>;
}

// =====================================================================================  YAPAY ZEKÂ YÖNETİMİ
export function AiYonetim({ hafiza }: { hafiza: Durum<any> }) {
  const h = hafiza.veri;
  return <div className="sayfa">
    <h1>Yapay zekâ yönetimi</h1>
    <p className="aciklama">Depoda iz bırakan yapay zekâ faaliyeti: oturum dosyaları (insanlı / otonom), eleştirmen raporları ve hazırlık ölçütü. <b>Zamanlanmış görevlerin (Claude tetikleyicileri) iç durumu ve GPT/Gemini değerlendirmeleri depodan gözlemlenemez</b>; yalnız depoya yazılanlar gösterilir.</p>
    <Yukleniyor d={hafiza} ad="Araştırma hafızası" />
    {h && <div className="iki-sutun">
      <div>
        <div className="kart"><h3>Eleştirmen raporları ({h.elestiriler.length})</h3><table className="tablo"><thead><tr><th>Rapor</th><th className="num">Kritik</th><th className="num">Önemli</th><th className="num">Küçük</th><th>Zaman</th></tr></thead><tbody>
          {h.elestiriler.slice().reverse().map((e: any) => <tr key={e.dosya}><td><a href={GITHUB_DOSYA(e.dosya)} target="_blank" rel="noreferrer">{e.dosya.split("/").pop()}</a><div className="kucuk">{(e.baslik || "").slice(0, 110)}</div></td>
            <td className={`num ${e.kritik ? "negatif" : ""}`}>{e.kritik ?? "?"}</td><td className="num">{e.onemli}</td><td className="num">{e.kucuk}</td><td className="kucuk">{zaman(e.commit_zamani, true)}</td></tr>)}</tbody></table></div>
        <div className="kart"><h3>Oturumlar ({h.oturumlar.length})</h3><table className="tablo"><thead><tr><th>Oturum</th><th>Başlatan</th><th>Sicil</th></tr></thead><tbody>
          {h.oturumlar.slice().reverse().map((o: any) => <tr key={o.dosya}><td><a href={GITHUB_DOSYA(o.dosya)} target="_blank" rel="noreferrer">{o.dosya.split("/").pop()}</a><div className="kucuk">{(o.yon || o.baslik || "").toString().slice(0, 120)}</div></td>
            <td className="kucuk">{String(o.baslatan || "—").slice(0, 40)}</td><td className="kucuk mono">{Array.isArray(o.sicil_kayitlari) ? o.sicil_kayitlari.length : "—"}</td></tr>)}</tbody></table></div>
      </div>
      <div className="kart"><h3>Hazırlık ölçütü — son durum</h3>
        <div className="kucuk sarili" style={{ maxHeight: "70vh", overflowY: "auto" }}>{h.hazirlik_son_durum || "—"}</div>
        <KaynakSatiri k={h.kaynak?.[1]} />
      </div>
    </div>}
  </div>;
}

// =====================================================================================  SİSTEM DENETİMİ
export function Sistem({ saglik, meta, oturum }: { saglik: Durum<any>; meta: Durum<any>; oturum: any }) {
  const [sec, setSec] = useState<string | null>(null);
  const [canli, setCanli] = useState<any>(null);
  useEffect(() => { fetch("api/saglik", { credentials: "same-origin" }).then((r) => r.ok ? r.json() : null).then(setCanli).catch(() => setCanli(null)); }, []);
  const S = canli || saglik.veri;
  const sinif: Record<string, string> = { saglikli: "iyi", gecikmis: "uyari", hata: "hata", calisiyor: "deneysel", olay_tetikli: "gri", bilinmiyor: "gri" };
  const ad: Record<string, string> = { saglikli: "sağlıklı", gecikmis: "gecikmiş", hata: "hata", calisiyor: "çalışıyor", olay_tetikli: "olay tetikli", bilinmiyor: "bilinmiyor" };
  const w = S?.is_akislari || [];
  const secW = w.find((x: any) => x.dosya === sec);
  return <div className="sayfa">
    <h1>Sistem denetimi ve otomasyon yönetimi</h1>
    <p className="aciklama">Her iş akışı için cron ifadesinden son beklenen çalışma zamanı hesaplanır; o zamandan sonra çalışma başlamadıysa <b>gecikmiş</b>, başlayıp başarısızsa <b>hata</b> gösterilir. Çalışmayan otomasyon aktif gösterilmez.</p>
    <Yukleniyor d={saglik} ad="Sağlık verisi" />
    {S && <div className="kucuk" style={{ marginBottom: 10 }}>Çalışma geçmişi: {canli ? <><Rozet tur="gercek">canlı (sunucu)</Rozet> GitHub API, {zaman(canli.gecmis_kaynak?.zaman)}</> : <>dışa aktarım anı {zaman(S.gecmis_kaynak?.zaman)} ({yas(S.gecmis_kaynak?.zaman).metin}) — canlı sunucu katmanı bağlı değil</>}</div>}
    {S && <div className="iki-sutun">
      <div className="kart"><h3>İş akışları ({w.length})</h3><table className="tablo"><thead><tr><th>İş akışı</th><th>Durum</th><th>Son başarı</th><th>Son beklenen</th></tr></thead><tbody>
        {w.map((x: any) => <tr key={x.dosya} className={`tik ${sec === x.dosya ? "secili" : ""}`} onClick={() => setSec(x.dosya)}>
          <td>{x.ad}<div className="kucuk mono">{x.dosya}{x.cron?.length ? " · " + x.cron.join(" | ") : ""}</div></td>
          <td><span className={`rozet ${sinif[x.saglik] || "gri"}`}>{ad[x.saglik] || x.saglik}</span>{x.calisiyor ? <span className="rozet deneysel" style={{ marginLeft: 4 }}>şu an çalışıyor</span> : null}<div className="kucuk">{x.saglik_neden}</div></td>
          <td className="kucuk">{x.son_basarili ? <>{zaman(x.son_basarili.guncelleme, true)}<div>{yas(x.son_basarili.guncelleme).metin}</div></> : "—"}</td><td className="kucuk">{x.son_beklenen ? zaman(x.son_beklenen, true) : "—"}</td></tr>)}
      </tbody></table><div className="kucuk" style={{ marginTop: 6 }}>{S.not}</div></div>
      <div>
        {secW ? <div className="kart"><h3>{secW.ad} — çalışma geçmişi</h3>
          {secW.calismalar ? <table className="tablo"><thead><tr><th>Başlangıç</th><th>Olay</th><th>Sonuç</th><th className="num">Süre</th></tr></thead><tbody>
            {secW.calismalar.map((c: any) => <tr key={c.id}><td className="kucuk">{zaman(c.baslangic, true)}</td><td className="kucuk">{c.olay}</td>
              <td>{c.sonuc === "success" ? <span className="rozet iyi">başarılı</span> : c.sonuc ? <span className="rozet hata">{c.sonuc}</span> : <span className="rozet deneysel">{c.durum}</span>}</td>
              <td className="num kucuk">{Math.round((Date.parse(c.guncelleme) - Date.parse(c.baslangic)) / 60000)} dk</td></tr>)}</tbody></table> : <VeriYok>Geçmiş alınamadı ({secW.hata || "bilinmiyor"}).</VeriYok>}
        </div> : <div className="kart"><h3>Veri dalları</h3>
          {(S.dallar || []).map((d: any) => { const y = yas(d.zaman); return <div key={d.dal} className="liste-satir"><span className="mono">{d.dal}</span><span className="kucuk">{d.commit}</span><span className={`sag kucuk ${y.saat > 30 ? "negatif" : ""}`}>{zaman(d.zaman, true)} · {y.metin}</span></div>; })}
        </div>}
        <Eylemler oturum={oturum} isAkislari={w} />
        {meta.veri && <div className="kart"><h3>ATLAS dışa aktarım</h3>
          <div className="liste-satir"><span>Üretim</span><span className="sag">{zaman(meta.veri.uretim)}</span></div>
          <div className="liste-satir"><span>main commit</span><span className="sag mono">{meta.veri.main?.commit}</span></div>
          {Object.entries(meta.veri.hatalar || {}).map(([k, v]: any) => <div key={k} className="hata-kutu">{k}: {v}</div>)}
        </div>}
      </div>
    </div>}
  </div>;
}

function Eylemler({ oturum, isAkislari }: { oturum: any; isAkislari: any[] }) {
  const [sonuc, setSonuc] = useState<Record<string, string>>({});
  const [kayit, setKayit] = useState<any[] | null>(null);
  const [bekle, setBekle] = useState<string | null>(null);
  useEffect(() => { if (oturum?.yetkili) fetch("api/denetim", { credentials: "same-origin" }).then((r) => r.ok ? r.json() : null).then((d) => setKayit(d?.kayitlar || null)); }, [oturum, sonuc]);
  if (!oturum) return <div className="kart"><h3>İzinli yönetim eylemleri</h3>
    <VeriYok>Sunucu katmanı bağlı değil (yerel önizleme). Yayında: yalnız Cloudflare Access ile doğrulanmış ve izin listesindeki hesap, izinli iş akışlarını tetikleyebilir; her eylem denetim izine yazılır.</VeriYok></div>;
  const tetikle = async (e: any) => {
    if (!confirm(`"${e.ad}" tetiklensin mi? (${e.is_akisi}) — gerçek emir/harcama içermez.`)) return;
    setBekle(e.id);
    const anahtar = crypto.randomUUID();
    try {
      const r = await fetch("api/eylem", { method: "POST", credentials: "same-origin", headers: { "content-type": "application/json", "x-atlas-csrf": oturum.csrf, "idempotency-key": anahtar }, body: JSON.stringify({ eylem: e.id }) });
      const j = await r.json().catch(() => ({})); setSonuc((s) => ({ ...s, [e.id]: r.ok ? `tetiklendi (${zaman(new Date().toISOString(), true)})` : `reddedildi: ${j.hata || r.status}` }));
    } finally { setBekle(null); }
  };
  return <div className="kart"><h3>İzinli yönetim eylemleri <span className="sag kucuk">{oturum.email}{oturum.yetkili ? "" : " · yetkisiz"}</span></h3>
    {(oturum.eylemler || []).map((e: any) => { const w = isAkislari.find((x) => x.dosya === e.is_akisi); return <div key={e.id} className="liste-satir">
      <div><div>{e.ad}</div><div className="kucuk">{e.aciklama} · {w ? <>durum: {w.saglik}</> : null}</div>{sonuc[e.id] ? <div className="kucuk">{sonuc[e.id]}</div> : null}</div>
      <button className="btn ana sag" disabled={!oturum.yetkili || bekle === e.id} onClick={() => tetikle(e)}>{bekle === e.id ? "…" : "Tetikle"}</button></div>; })}
    <div className="kucuk" style={{ marginTop: 6 }}>Serbest komut çalıştırma yoktur. Aynı eylem 10 dakika içinde ikinci kez tetiklenemez; her istek tek kullanımlık anahtarla gönderilir.</div>
    {kayit && <><h3 style={{ marginTop: 12 }}>Denetim izi (son {kayit.length})</h3><table className="tablo"><tbody>{kayit.map((k: any) => <tr key={k.id}><td className="kucuk">{zaman(k.zaman, true)}</td><td className="kucuk">{k.email}</td><td className="mono kucuk">{k.eylem}</td><td>{k.sonuc}</td></tr>)}</tbody></table></>}
  </div>;
}

// =====================================================================================  SERMAYE
export function Sermaye({ portfoy }: { portfoy: Durum<any> }) {
  const p = portfoy.veri;
  return <div className="sayfa">
    <h1>Sermaye ve risk yönetimi</h1>
    <p className="aciklama">Gerçek gelir/gider ile sanal sonuçlar ayrı tutulur. Para birimi her satırda belirtilir.</p>
    <div className="kart"><h3>Gerçek sermaye <span className="sag"><Rozet tur="gercek" /></span></h3>
      <VeriYok>Depoda gerçek gelir, gider veya gerçek hesap bakiyesi kaydı yok. Gerçek işlem yapılmadı; gerçek para hareketi gösterilecek bir şey uydurulmaz.</VeriYok></div>
    <Yukleniyor d={portfoy} ad="Sanal portföyler" />
    {p && <div className="kart"><h3>Sanal sonuçlar (USD, kâğıt işlem) <span className="sag"><Rozet tur="sanal" /></span></h3>
      <table className="tablo"><thead><tr><th>Portföy</th><th className="num">Başlangıç</th><th className="num">Cüzdan</th><th className="num">MTM</th><th className="num">Getiri</th><th>Risk kuralı</th></tr></thead><tbody>
        {["P1", "P2"].map((k) => { const d = p[k]?.durum || {}; return <tr key={k}><td>{k}<div className="kucuk">{p[k]?.aciklama}</div></td><td className="num">1.000,00 $</td><td className="num">{dolar(d.cuzdan)}</td><td className="num">{dolar(d.son_mtm)}</td><td className="num">{yuzde(d.son_mtm / 1000 - 1, 2)}</td>
          <td className="kucuk">işlem başı risk %1 · toplam ≤ %5 · yön ≤ %3 · nominal ≤ 3× · {k === "P1" ? "k=1 cüzdan boyutu" : "oynaklık hedefi %30, tavan 1,4×"}</td></tr>; })}
      </tbody></table>
      <div className="kucuk" style={{ marginTop: 6 }}>İki satır ayrı deneylerdir; toplanmaz. Durdurma kuralı: düşüş ≤ −%35 ya da ön kayıtlı zarar testleri (E-SANAL-1).</div>
    </div>}
  </div>;
}

// =====================================================================================  ARŞİV
export function Arsiv() {
  const a = useVeri<any>("arsiv"); const bugun = useVeri<any>("deneyler");
  const [gun, setGun] = useState<string | null>(null);
  const G = a.veri?.gunler || [];
  const g = G.find((x: any) => x.gun === gun) || G[G.length - 1];
  const pg = (a.veri?.portfoy_gunleri || []).find((x: any) => x.gun === g?.gun);
  const sonra = g && bugun.veri ? bugun.veri.sicil.filter((r: any) => !g.sicil.some((s: any) => s.id === r.id)).length : null;
  const say = (d: string) => g?.sicil.filter((s: any) => (d === "gecti" ? s.hukum === "gecti" || s.durum === "gecti" : d === "gecmedi" ? s.hukum === "gecmedi" || s.durum === "gecmedi" : s.durum === d)).length;
  return <div className="sayfa">
    <h1>Tarihsel arşiv (zaman makinesi)</h1>
    <p className="aciklama">Seçilen günün sonunda depoda bulunan bilgi gösterilir: o günkü commit okunur, daha sonra öğrenilen bilgi geçmişe taşınmaz. Kapsam: sicil, dersler, oturum/eleştiri sayıları ve P1/P2 durum dosyası.</p>
    <Yukleniyor d={a} ad="Arşiv" />
    {G.length > 0 && <>
      <div className="kart"><h3>Gün seçimi</h3>
        <input type="range" min={0} max={G.length - 1} value={G.indexOf(g)} onChange={(e) => setGun(G[Number(e.target.value)].gun)} style={{ width: "100%", accentColor: "var(--vurgu)" }} />
        <div style={{ display: "flex", justifyContent: "space-between" }} className="kucuk"><span>{G[0].gun}</span><b style={{ color: "var(--yazi)" }}>{g.gun}</b><span>{G[G.length - 1].gun}</span></div>
        <div className="kucuk">Okunan commit: <span className="mono">{g.commit}</span> ({zaman(g.commit_zamani)})</div>
      </div>
      <div className="ust-deger">
        <div className="deger"><div className="e">Sicil kaydı</div><div className="d">{g.sicil.length}</div><div className="a">{sonra !== null ? `${sonra} kayıt o günden sonra eklendi` : ""}</div></div>
        <div className="deger"><div className="e">Süren</div><div className="d">{say("kayitli")}</div></div>
        <div className="deger"><div className="e">Geçti / geçmedi</div><div className="d">{say("gecti")} / {say("gecmedi")}</div></div>
        <div className="deger"><div className="e">Ders</div><div className="d">{g.ders_sayisi}</div></div>
        <div className="deger"><div className="e">Oturum / eleştiri</div><div className="d">{g.oturum_dosyalari} / {g.elestiri_dosyalari}</div></div>
      </div>
      <div className="iki-sutun" style={{ marginTop: 12 }}>
        <div className="kart"><h3>O gün bilinen sicil</h3><div style={{ maxHeight: "50vh", overflowY: "auto" }}><table className="tablo"><tbody>
          {g.sicil.slice().reverse().map((s: any) => <tr key={s.id}><td className="mono">{s.id}<div className="kucuk">{(s.ad || "").slice(0, 80)}</div></td><td><DurumRozet r={s} /></td></tr>)}</tbody></table></div></div>
        <div className="kart"><h3>P1 / P2 durumu (o gün sonu)</h3>
          {pg ? ["P1", "P2"].map((k) => pg.portfoy[k] ? <div key={k} className="liste-satir"><span>{k}</span><span className="sag">cüzdan {dolar(pg.portfoy[k].cuzdan)} · MTM {dolar(pg.portfoy[k].son_mtm)} · sürüm {pg.portfoy[k].surum}</span></div>
            : <div key={k} className="liste-satir"><span>{k}</span><span className="sag kucuk">o gün henüz yok</span></div>) : <VeriYok>Bu gün için sanal portföy kaydı yok (E-SANAL-1, 5 Aralık'ta başladı).</VeriYok>}
        </div>
      </div>
    </>}
  </div>;
}

// =====================================================================================  KILAVUZ
export function Kilavuz() {
  const B = ({ b, children }: { b: string; children: React.ReactNode }) => <div className="kart"><h3>{b}</h3><div style={{ lineHeight: 1.6 }}>{children}</div></div>;
  return <div className="sayfa">
    <h1>Kullanım kılavuzu</h1>
    <p className="aciklama">ATLAS, ekonomi-takip deposunun kayıtlarını salt okunur gösteren kişisel bir komuta merkezidir. Araştırma motorları değiştirilmedi; ATLAS yalnız okur, yönetim eylemleri izinli iş akışlarıyla sınırlıdır.</p>
    <div className="iki-sutun">
      <div>
        <B b="Harita">Sürükleyerek gezin, tekerlek/iki parmakla yakınlaşın. Ülkeye tıklayınca sağda (telefonda altta) ülke profili açılır; ülke seçiliyken il/eyalet sınırları ve şehirler belirir; şehre veya bölgeye tıklayarak inebilirsiniz.
          Üstteki kırıntı (Dünya › Kıta › Ülke › Şehir) her düzeye geri dönmenizi sağlar; ‹ › düğmeleri ve tarayıcı geri tuşu önceki görünüme döner. Küre düğmesi 2D Mercator ile 3D küre arasında geçer.
          Coğrafi sınırlar Natural Earth'tendir (kamu malı); harici harita karosu kullanılmaz, bu yüzden kota veya ücret yoktur.</B>
        <B b="Katmanlar">Makro: IMF WEO büyüme/enflasyon (tahmin). Renksiz ülke = veri yok; sıfır anlamına gelmez. Lojistik: PortWatch boğaz/kanal ve liman kayıtları; konumlar adlandırılmış geçidin yaklaşık merkezidir.
          Ticaret: Türkiye ↔ ortak akışları (Comtrade örneklemi, Türkiye'nin toplam ticareti değil). Araştırmalar: sicil kayıtlarının ülke etiketi. Enerji, mevzuat, jeopolitik ve risk katmanları <b>bağlı değil</b> olarak işaretlidir. Kripto bir ülkeye bağlanmaz.</B>
        <B b="Veri türleri ve tazelik">Her kartın altında kaynak satırı vardır: veri türü rozeti (Gerçek gözlem / Sanal / Tarihsel test / Deneysel / Tahmin / Coğrafi referans), depo dalı ve dosya yolu (tıklayınca GitHub'da açılır), dosyanın son güncellenme zamanı ve commit.
          Eksik veri boş ya da çizgili kutu olarak gösterilir, asla sıfır yazılmaz. Üst çubuktaki "Veri" yaşı, dışa aktarımın ne kadar eski olduğunu; ışıklar otomasyon sağlığını gösterir.</B>
        <B b="Simülasyon">Senaryo simülatörü, K-REJİM-1b portföy motorunun tarayıcıda çalışan birebir eşleniğidir (Python referansıyla 9 senaryoda ve 1b raporunun 4 sayısında aynı sonucu verdiği test edildi).
          Parametreler: tarih aralığı, başlangıç sermayesi, işlem başı risk, toplam/yön riski, nominal tavanı, maliyet çarpanı, fonlama dahil/hariç, model eşiği, strateji ve coin seçimi. Her senaryonun kimliği parametre + veri sürümü + motor sürümünden türetilir; aynı girdi aynı sonucu verir.
          Sonuçlar <b>tarihsel</b>dir; canlı ya da sanal portföylere yazılmaz. Giriş gecikmesi ve likidasyon motorca desteklenmez ve öyle gösterilir.</B>
      </div>
      <div>
        <B b="Klavye ve dokunmatik"><div>{[["/", "Arama"], ["G", "2D / 3D"], ["L", "Katmanlar"], ["T", "Zaman çizelgesi"], ["F", "Tam ekran"], ["Esc", "Çekmeceyi kapat"], ["Alt+← / Alt+→", "Geri / ileri"], ["1 … 0", "Modüller"], ["?", "Kısayollar"]].map(([k, a]) => <div key={k} className="liste-satir"><span className="kbd">{k}</span><span className="sag">{a}</span></div>)}</div>
          <p>Telefonda: harita tam ekran, alt menüden modüller, detay çekmecesindeki tutamağa dokunarak küçült/büyüt.</p></B>
        <B b="Modüller">Finans: P1/P2 ayrı (sanal), açık/kapanan/reddedilen işlemler ve her kaydın tüm alanları. Ticaret: gerçek Comtrade örneklemi; teyitli alıcı/tedarikçi yoktur. Lab: sicil, ön kayıtlar, dersler, süren deneyler (E-HIZ-3 sonucu ön kayıt gereği 72 saat dolmadan gösterilmez).
          YZ yönetimi: oturum ve eleştiri kayıtları; depoda izi olmayan ajan faaliyeti gösterilmez. Sistem: iş akışı sağlığı, çalışma geçmişi, veri dalları ve izinli eylemler. Arşiv: seçilen gün itibarıyla bilinen durum.</B>
        <B b="Yönetim yetkileri ve güvenlik">Yayında erişim Cloudflare Access ile korunur; sunucu her istekte Access kimlik belirtecini ayrıca doğrular ve yalnız izin listesindeki e-postaya yönetim yetkisi verir.
          Eylemler yalnız sabit listedeki iş akışlarını tetikler (serbest komut yok), tek kullanımlık anahtar ve CSRF belirteci ister, aynı eylemi 10 dakika içinde tekrar etmez ve denetim izine yazılır. API anahtarları yalnız sunucuda gizli değişken olarak durur; tarayıcıya, URL'ye veya depoya yazılmaz.
          Gerçek finansal emir, ticari taahhüt veya ücretli abonelik işlevi yoktur.</B>
        <B b="Hata durumları">"alınamadı" kutusu: ilgili veri dosyası yüklenemedi (gösterilen hiçbir değer varsayılan değildir). "gecikmiş": GitHub zamanlayıcısı beklenen çalışmayı başlatmadı. "bağlı değil": o katmanın veri kaynağı henüz yok. Yerel önizlemede sunucu katmanı olmadığından kimlik ve eylemler devre dışıdır.</B>
      </div>
    </div>
  </div>;
}

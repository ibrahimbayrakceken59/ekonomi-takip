import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Harita, HaritaApi, KatmanDurum, Secim, Kamera, KaliteBilgi, KALITE_AD, KALITE_ACIKLAMA, KALITE_SIRA, kaliteSecimi, otomatikBaslangic } from "./harita/Harita";
import { Radar } from "./harita/Radar";
import { Detay } from "./harita/Detay";
import { Ikon, Rozet } from "./Ortak";
import { useVeri, getir, zaman, yas } from "./veri";
import { Finans, Ticaret, Lab, AiYonetim, Sistem, Sermaye, Arsiv, Kilavuz } from "./Moduller";
import { Simulasyon } from "./Simulasyon";

const MODULLER: { id: string; ad: string; ikon: string; kisa: string }[] = [
  { id: "radar", ad: "Küresel radar", ikon: "radar", kisa: "Radar" },
  { id: "finans", ad: "Finansal operasyon", ikon: "finans", kisa: "Finans" },
  { id: "ticaret", ad: "Ticaret ve fırsat", ikon: "ticaret", kisa: "Ticaret" },
  { id: "lab", ad: "Araştırma laboratuvarı", ikon: "lab", kisa: "Lab" },
  { id: "ai", ad: "Yapay zekâ yönetimi", ikon: "ai", kisa: "YZ" },
  { id: "sistem", ad: "Sistem denetimi", ikon: "sistem", kisa: "Sistem" },
  { id: "sermaye", ad: "Sermaye ve risk", ikon: "sermaye", kisa: "Sermaye" },
  { id: "arsiv", ad: "Tarihsel arşiv", ikon: "arsiv", kisa: "Arşiv" },
  { id: "sim", ad: "Senaryo simülatörü", ikon: "sim", kisa: "Sim" },
  { id: "kilavuz", ad: "Kullanım kılavuzu", ikon: "kilavuz", kisa: "Kılavuz" },
];
const MOBIL_ALT = ["radar", "finans", "lab", "sistem", "sim"];

const KATMAN0: KatmanDurum = { makro: true, makroGosterge: "NGDP_RPCH", makroYil: String(new Date().getFullYear()), finans: false, ticaret: true, ticaretAg: true, lojistik: true,
  enerji: false, mevzuat: false, jeopolitik: false, risk: false, arastirma: true, sehirler: true, bolgeler: true };

function hashOku(): { modul: string; secim: Secim | null } {
  const h = decodeURIComponent(location.hash.slice(1));
  const [modul, q] = h.split("?");
  let secim: Secim | null = null;
  if (q) try { secim = JSON.parse(q); } catch { /* */ }
  return { modul: MODULLER.some((m) => m.id === modul) ? modul : "radar", secim };
}

export default function App() {
  const ilk = useMemo(hashOku, []);
  const [modul, setModul] = useState(ilk.modul);
  const [modulEk, setModulEk] = useState<any>(null);
  const [secim, setSecimHam] = useState<Secim>(ilk.secim || { tur: "dunya" });
  const [cekmece, setCekmece] = useState<"kapali" | "kucuk" | "orta" | "tam">(ilk.secim && ilk.secim.tur !== "dunya" ? "orta" : "kapali");
  const [katman, setKatman] = useState<KatmanDurum>(() => { try { return { ...KATMAN0, ...JSON.parse(localStorage.getItem("atlas.katman") || "{}") }; } catch { return KATMAN0; } });
  const [katmanAcik, setKatmanAcik] = useState(false);
  // küre varsayılan açık; kullanıcı düşük kaliteyi seçtiyse düz harita ile başlar
  const [kure, setKure] = useState(() => { try { const k = JSON.parse(localStorage.getItem("atlas.katman") || "{}"); const s = kaliteSecimi(k); return s === "otomatik" ? otomatikBaslangic() !== "dusuk" : s !== "dusuk"; } catch { return true; } });
  const [radarAcik, setRadarAcik] = useState(() => { try { return localStorage.getItem("atlas.radar") !== "0"; } catch { return true; } });
  useEffect(() => { try { localStorage.setItem("atlas.radar", radarAcik ? "1" : "0"); } catch { /* */ } }, [radarAcik]);
  const [zc, setZc] = useState(false);
  const [yardim, setYardim] = useState(false);
  const [olcek, setOlcek] = useState(1.6);
  const [haritaHazir, setHaritaHazir] = useState(false);   // radar paneli harita hazır olduktan sonra çizilir (ilk açılışı yavaşlatmasın)
  const ticaretAg = useVeri<any>(haritaHazir ? "ticaret_ag" : null);   // küresel ağ: harita açıldıktan sonra yüklenir
  const [kaliteBilgi, setKaliteBilgi] = useState<KaliteBilgi | null>(null);
  const [ileriYigin, setIleriYigin] = useState<Secim[]>([]);
  const geriYigin = useRef<Secim[]>([]);
  const [suruk, setSuruk] = useState<number | null>(null);
  const surukBas = useRef<{ y: number; h: number; t: number } | null>(null);
  const suruklendi = useRef(false);
  const harita = useRef<HaritaApi>(null);

  const meta = useVeri<any>("meta"), kuresel = useVeri<any>("kuresel"), ticaret = useVeri<any>("ticaret"), deneyler = useVeri<any>("deneyler"),
    turkiye = useVeri<any>("turkiye"), saglik = useVeri<any>("saglik"), portfoy = useVeri<any>("portfoy"), hafiza = useVeri<any>("hafiza");
  const [geo, setGeo] = useState<{ ulkeOz: Record<string, any>; kitalar: any[]; sehir: any } | null>(null);
  const [oturum, setOturum] = useState<any>(undefined);
  useEffect(() => {
    Promise.all([getir("geo/ulkeler.json"), getir("geo/kitalar.json"), getir("geo/sehirler.json")]).then(([u, k, s]) => {
      const ulkeOz: Record<string, any> = {}; for (const f of u.features) ulkeOz[f.properties.a3] = f.properties; setGeo({ ulkeOz, kitalar: k, sehir: s });
    });
    fetch("api/oturum", { credentials: "same-origin" }).then((r) => r.ok ? r.json() : null).then(setOturum).catch(() => setOturum(null));
  }, []);
  useEffect(() => { try { localStorage.setItem("atlas.katman", JSON.stringify(katman)); } catch { /* */ } }, [katman]);

  // ---- gezinme: seçim + geçmiş (Geri/İleri) + URL ----
  const secimYap = useCallback((s: Secim, opt: { gecmis?: boolean; odak?: boolean } = {}) => {
    setSecimHam((onceki) => { if (opt.gecmis !== false) { geriYigin.current.push(onceki); setIleriYigin([]); } return s; });
    setCekmece(s.tur === "dunya" ? "kapali" : (c) => (c === "kapali" ? "orta" : c));
    if (opt.odak !== false) setTimeout(() => harita.current?.odakla(s), 0);
    setModul("radar");
  }, []);
  const geri = useCallback(() => {
    const s = geriYigin.current.pop(); if (!s) return;
    setSecimHam((simdi) => { setIleriYigin((y) => [...y, simdi]); return s; });
    setCekmece(s.tur === "dunya" ? "kapali" : "orta"); setTimeout(() => harita.current?.odakla(s), 0);
  }, []);
  const ileri = useCallback(() => {
    setIleriYigin((y) => { if (!y.length) return y; const s = y[y.length - 1]; setSecimHam((simdi) => { geriYigin.current.push(simdi); return s; });
      setCekmece(s.tur === "dunya" ? "kapali" : "orta"); setTimeout(() => harita.current?.odakla(s), 0); return y.slice(0, -1); });
  }, []);
  useEffect(() => {
    const h = `#${modul}${modul === "radar" && secim.tur !== "dunya" ? "?" + JSON.stringify(secim) : ""}`;
    if (location.hash !== h) history.replaceState(null, "", h);
  }, [modul, secim]);
  useEffect(() => { if (ilk.secim) setTimeout(() => harita.current?.odakla(ilk.secim!, false), 600); }, [ilk]);

  const modulAc = useCallback((m: string, ek?: any) => { setModul(m); setModulEk(ek ?? null); }, []);

  // ---- kırıntı: Dünya › Kıta › Ülke › Bölge/Şehir ----
  const kirinti = useMemo(() => {
    const l: { ad: string; s: Secim }[] = [{ ad: "Dünya", s: { tur: "dunya" } }];
    if (!geo) return l;
    const kitaOf = (en: string) => geo.kitalar.find((k) => k.en === en);
    const kitaEkle = (en: string) => { const k = kitaOf(en); if (k) l.push({ ad: k.ad, s: { tur: "kita", ad: k.ad, en: k.en, kutu: k.kutu } }); };
    if (secim.tur === "kita") kitaEkle(secim.en);
    if (secim.tur === "ulke" || secim.tur === "bolge" || secim.tur === "sehir") {
      kitaEkle(secim.kita);
      const u = geo.ulkeOz[secim.a3]; if (u) l.push({ ad: u.ad, s: { tur: "ulke", a3: u.a3, ad: u.ad, kita: u.kita } });
      if (secim.tur === "bolge") l.push({ ad: secim.ad, s: secim });
      if (secim.tur === "sehir") l.push({ ad: secim.ad, s: secim });
    }
    if (secim.tur === "nokta") { if (secim.a3 && geo.ulkeOz[secim.a3]) { const u = geo.ulkeOz[secim.a3]; kitaEkle(u.kita); l.push({ ad: u.ad, s: { tur: "ulke", a3: u.a3, ad: u.ad, kita: u.kita } }); } l.push({ ad: secim.ad, s: secim }); }
    return l;
  }, [secim, geo]);

  // ---- sistem sağlığı özeti ----
  const saglikOzet = useMemo(() => {
    const w = saglik.veri?.is_akislari || []; const say = (d: string) => w.filter((x: any) => x.saglik === d).length;
    return { iyi: say("saglikli"), gec: say("gecikmis"), hata: say("hata"), bil: say("bilinmiyor") };
  }, [saglik.veri]);

  // ---- klavye ----
  useEffect(() => {
    const f = (e: KeyboardEvent) => {
      const hedef = e.target as HTMLElement; if (hedef && (hedef.tagName === "INPUT" || hedef.tagName === "SELECT" || hedef.tagName === "TEXTAREA")) { if (e.key === "Escape") hedef.blur(); return; }
      if (e.key === "/") { e.preventDefault(); document.getElementById("ara")?.focus(); }
      else if (e.key === "Escape") { setCekmece("kapali"); setKatmanAcik(false); setYardim(false); }
      else if (e.key === "g") { setKure((k) => { harita.current?.kure(!k); return !k; }); }
      else if (e.key === "l") setKatmanAcik((k) => !k);
      else if (e.key === "t") setZc((k) => !k);
      else if (e.key === "f") { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen?.(); }
      else if (e.key === "?") setYardim(true);
      else if (e.key === "w") (document.querySelector('button[title^="Çalışma alanları"]') as HTMLButtonElement | null)?.click();
      else if (e.altKey && e.key === "ArrowLeft") geri();
      else if (e.altKey && e.key === "ArrowRight") ileri();
      else if (e.key === "Backspace") geri();
      else if (/^[0-9]$/.test(e.key)) { const m = MODULLER[(Number(e.key) + 9) % 10]; if (m) modulAc(m.id); }
    };
    window.addEventListener("keydown", f); return () => window.removeEventListener("keydown", f);
  }, [geri, ileri, modulAc]);

  const cekmeceBaslik = secim.tur === "dunya" ? "Dünya" : secim.tur === "kita" ? secim.ad : secim.tur === "ulke" ? secim.ad : secim.tur === "nokta" ? secim.ad : secim.ad;
  const cekmeceAlt = secim.tur === "ulke" ? "Ülke profili" : secim.tur === "bolge" ? `Bölge · ${secim.ulkeAd}` : secim.tur === "sehir" ? `Şehir · ${secim.ulkeAd}` : secim.tur === "kita" ? "Kıta" : secim.tur === "nokta" ? (secim.alt === "bogaz" ? "Boğaz / kanal" : "Liman") : "";
  const olcekAd = olcek < 2.6 ? "Dünya ölçeği: ülke sınırları, büyük şehirler, kümelenmiş katmanlar" : olcek < 4 ? "Kıta ölçeği: ülke etiketleri ve başkentler" : olcek < 6.5 ? "Ülke ölçeği: il/eyalet sınırları ve şehirler" : "Bölge/şehir ölçeği: yerleşimler";

  return (
    <div className="uygulama">
      <header className="ust">
        <div className="logo"><span style={{ width: 22, height: 22, color: "var(--vurgu)" }}><Ikon ad="kure" /></span>ATLAS <small>Küresel ekonomik istihbarat</small></div>
        <Arama geo={geo} deneyler={deneyler.veri} onSecim={(s) => secimYap(s)} onModul={modulAc} />
        <div className="bilgi">
          <Saat />
          <span className="masaustu" title={meta.veri ? `ATLAS dışa aktarımı ${zaman(meta.veri.uretim)} (verilerin gözlem zamanı değildir; her kartın kaynak satırında ayrı yazar); main ${meta.veri.main?.commit}` : ""}>
            Dışa aktarım: {meta.veri ? yas(meta.veri.uretim).metin : meta.hata ? <span className="negatif">alınamadı</span> : "…"}</span>
          <CalismaAlanlari al={() => ({ modul, secim, katman, kamera: harita.current?.kamera() || null, cekmece })}
            uygula={(c) => { setKatman(c.katman); setModul(c.modul); setSecimHam(c.secim); setCekmece(c.cekmece); if (c.kamera) { if (c.kamera.kure !== kure) { harita.current?.kure(c.kamera.kure); setKure(c.kamera.kure); } setTimeout(() => harita.current?.kameraUygula(c.kamera!), 50); } }} />
          <button className="ikon-btn" style={{ width: "auto", padding: "0 10px", height: 30, gap: 6, display: "flex" }} onClick={() => modulAc("sistem")} title="Otomasyon sağlığı">
            {saglik.veri ? <>
              <span><span className="isik iyi" />{saglikOzet.iyi}</span>
              <span><span className="isik uyari" />{saglikOzet.gec}</span>
              <span><span className="isik hata" />{saglikOzet.hata}</span>
            </> : <span><span className="isik gri" />sağlık ?</span>}
          </button>
          <span className="masaustu" title="Kimlik">{oturum === undefined ? "…" : oturum ? oturum.email : <span title="Yerel önizleme: sunucu kimlik katmanı yok">yerel önizleme</span>}</span>
          <button className="ikon-btn" onClick={() => setYardim(true)} title="Kısayollar (?)">?</button>
        </div>
      </header>

      <nav className="sol" aria-label="Modüller">
        {MODULLER.map((m, i) => <button key={m.id} className={modul === m.id ? "etkin" : ""} onClick={() => modulAc(m.id)} title={`${m.ad} (${(i + 1) % 10})`}><Ikon ad={m.ikon} />{m.kisa}</button>)}
      </nav>

      <main className="icerik">
        <div className={`harita-kap ${modul === "radar" ? "" : "gizli"} ${(cekmece !== "kapali" && secim.tur !== "dunya") || (secim.tur === "dunya" && radarAcik) ? "cekmece-acik" : ""}`}>
          <Harita ref={harita} katman={katman} onKalite={setKaliteBilgi} kureBaslangic={kure} sagPanel={modul === "radar" && ((cekmece !== "kapali" && secim.tur !== "dunya") || (secim.tur === "dunya" && radarAcik))} secim={secim} onSecim={(s) => secimYap(s)} onOlcek={(z) => { setOlcek(z); setHaritaHazir(true); }} cekmeceAcik={cekmece !== "kapali"}
            kuresel={kuresel.veri} ticaret={ticaret.veri} deneyler={deneyler.veri} turkiye={turkiye.veri} ticaretAg={ticaretAg.veri} />
          <div className="kirinti">
            <button className="ikon-btn geri" onClick={geri} disabled={!geriYigin.current.length} title="Geri (Alt+←)"><Ikon ad="geri" /></button>
            <button className="ikon-btn geri" onClick={ileri} disabled={!ileriYigin.length} title="İleri (Alt+→)"><Ikon ad="ileri" /></button>
            {kirinti.map((k, i) => <React.Fragment key={i}>{i > 0 && <span className="ayrac">›</span>}<button className="parca" onClick={() => secimYap(k.s)}>{k.ad}</button></React.Fragment>)}
          </div>
          <div className="harita-ara">
            <button className={`ikon-btn ${katmanAcik ? "etkin" : ""}`} onClick={() => setKatmanAcik(!katmanAcik)} title="Katmanlar (L)"><Ikon ad="katman" /></button>
            <button className={`ikon-btn ${kure ? "etkin" : ""}`} onClick={() => { harita.current?.kure(!kure); setKure(!kure); }} title="2D / 3D küre (G)"><Ikon ad="kure" /></button>
            <button className="ikon-btn" onClick={() => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.())} title="Tam ekran (F)"><Ikon ad="tam" /></button>
            <YerImi secim={secim} onSecim={(s) => secimYap(s)} katman={katman} setKatman={setKatman} />
          </div>
          {katmanAcik && <KatmanPanel kalite={kaliteBilgi} ticaretAg={ticaretAg.veri} k={katman} setK={setKatman} kuresel={kuresel.veri} ticaret={ticaret.veri} turkiye={turkiye.veri} deneyler={deneyler.veri} />}
          {katman.makro && <div className="lejant">
            <b>{katman.makroGosterge === "NGDP_RPCH" ? "Reel büyüme" : "Enflasyon"} {katman.makroYil}</b> <Rozet tur="tahmini">IMF WEO</Rozet>
            <div className="bar" style={{ background: katman.makroGosterge === "NGDP_RPCH" ? "linear-gradient(90deg,#7a2531,#3a3f4a,#1d5a6b,#1f8f86,#2de2c5)" : "linear-gradient(90deg,#2de2c5,#1f8f86,#1d5a6b,#3a3f4a,#7a2531)" }} />
            <div style={{ display: "flex", justifyContent: "space-between" }} className="kucuk">{katman.makroGosterge === "NGDP_RPCH" ? <><span>−5%</span><span>0</span><span>+8%</span></> : <><span>0%</span><span>~8%</span><span>≥40%</span></>}</div>
            <div className="kucuk"><span style={{ display: "inline-block", width: 10, height: 10, background: "#0f2230", border: "1px solid #2b5468", verticalAlign: "middle" }} /> veri yok (sıfır değil)</div>
            <div className="kucuk soluk" style={{ marginTop: 3 }}>Tüm ülkeler: aynı IMF yayını, aynı yıl ({Number(katman.makroYil) < (kuresel.veri?.weo?.bu_yil || new Date().getFullYear()) ? "IMF derlemesi; bazı ülkelerde hâlâ tahmin" : "tahmin"}) · çekim {kuresel.veri?.weo?.anlik || "—"}</div>
          </div>}
          {((katman.ticaret && ticaret.veri?.ortaklar?.length > 0) || (katman.ticaretAg && ticaretAg.veri?.akislar?.length > 0)) && <div className="lejant yay-lejant">
            <b>Ticaret bağlantıları</b> <Rozet tur="gercek">UN Comtrade</Rozet>
            {katman.ticaretAg && ticaretAg.veri && <div className="kucuk"><span className="cizgi-ornek" style={{ background: "#2de2c5" }} /> küresel ihracat {ticaretAg.veri.yil} · kalınlık ve parlaklık = değer</div>}
            {katman.ticaret && ticaret.veri && <div className="kucuk"><span className="cizgi-ornek" style={{ background: "#39a7ff" }} /> ortak → Türkiye ithalat {ticaret.veri.yil} (örneklem)</div>}
            <div className="kucuk soluk">Yay yüksekliği ve hareketli noktalar yalnız akış yönünü gösterir; veri değildir. Kapsam: katman panelinde.</div>
          </div>}
          <div className="olcek-bilgi">{olcekAd}</div>
          {secim.tur === "dunya" && modul === "radar" && (radarAcik
            ? <aside className="cekmece radar" aria-label="Küresel ekonomik radar">
                <div className="cekmece-bas"><div><h2>Küresel ekonomik radar</h2><div className="alt-baslik">Dünya ölçeği · gerçek gözlem ve IMF tahmini ayrı etiketli</div></div>
                  <button className="ikon-btn kapat" onClick={() => setRadarAcik(false)} title="Radarı gizle"><Ikon ad="kapat" /></button></div>
                <div className="cekmece-govde">{haritaHazir && <Radar kuresel={kuresel.veri} ticaret={ticaret.veri} ticaretAg={ticaretAg.veri} onSecim={(s) => secimYap(s)} ulkeOz={geo?.ulkeOz} />}</div>
              </aside>
            : <button className="ikon-btn radar-ac" onClick={() => setRadarAcik(true)} title="Küresel radarı göster"><Ikon ad="radar" /></button>)}
          {cekmece !== "kapali" && secim.tur !== "dunya" && geo && (
            <aside className={`cekmece ${cekmece === "kucuk" ? "kucuk" : cekmece === "tam" ? "tam" : ""} ${suruk !== null ? "surukleniyor" : ""}`} aria-label="Seçim detayları"
              style={suruk !== null ? { height: suruk } : undefined}>
              <div className="tutamak" role="slider" aria-label="Detay panelini sürükle" aria-valuetext={cekmece}
                onClick={() => { if (suruklendi.current) { suruklendi.current = false; return; } setCekmece((c) => (c === "kucuk" ? "orta" : c === "orta" ? "tam" : "kucuk")); }}
                onPointerDown={(e) => { if (window.innerWidth > 820) return; (e.target as HTMLElement).setPointerCapture(e.pointerId); suruklendi.current = false; surukBas.current = { y: e.clientY, h: (e.currentTarget.parentElement as HTMLElement).getBoundingClientRect().height, t: Date.now() }; }}
                onPointerMove={(e) => { if (!surukBas.current) return; if (Math.abs(surukBas.current.y - e.clientY) > 6) suruklendi.current = true; if (!suruklendi.current) return;
                  const h = surukBas.current.h + (surukBas.current.y - e.clientY); setSuruk(Math.max(90, Math.min(window.innerHeight - 60, h))); }}
                onPointerUp={(e) => { const b = surukBas.current; surukBas.current = null; if (!b || suruk === null) { setSuruk(null); return; }
                  const hiz = (b.y - e.clientY) / Math.max(1, Date.now() - b.t); const H = window.innerHeight; const oran = suruk / H;
                  setCekmece(hiz > 0.6 ? "tam" : hiz < -0.6 ? (oran < 0.35 ? "kapali" : "kucuk") : oran > 0.75 ? "tam" : oran > 0.32 ? "orta" : oran > 0.12 ? "kucuk" : "kapali"); setSuruk(null); }} />
              <div className="cekmece-bas">
                <div><h2>{cekmeceBaslik}</h2><div className="alt-baslik">{cekmeceAlt}</div></div>
                <button className="ikon-btn kapat" onClick={() => setCekmece("kapali")} title="Kapat (Esc)"><Ikon ad="kapat" /></button>
              </div>
              <div className="cekmece-govde">
                <Detay s={secim} ulkeOz={geo.ulkeOz} kuresel={kuresel.veri} ticaret={ticaret.veri} ticaretAg={ticaretAg.veri} deneyler={deneyler.veri} turkiye={turkiye.veri} onSecim={(s) => secimYap(s)} onModul={modulAc} />
              </div>
            </aside>)}
        </div>
        {modul === "finans" && <Finans portfoy={portfoy} turkiye={turkiye} kuresel={kuresel} />}
        {modul === "ticaret" && <Ticaret ticaret={ticaret} geo={geo} />}
        {modul === "lab" && <Lab deneyler={deneyler} hafiza={hafiza} ek={modulEk} />}
        {modul === "ai" && <AiYonetim hafiza={hafiza} />}
        {modul === "sistem" && <Sistem saglik={saglik} meta={meta} oturum={oturum} />}
        {modul === "sermaye" && <Sermaye portfoy={portfoy} />}
        {modul === "arsiv" && <Arsiv />}
        {modul === "sim" && <Simulasyon />}
        {modul === "kilavuz" && <Kilavuz />}
      </main>

      <section className="alt" aria-label="Olay zaman çizelgesi">
        <ZamanCizelgesi acik={zc} setAcik={setZc} deneyler={deneyler.veri} hafiza={hafiza.veri} portfoy={portfoy.veri} saglik={saglik.veri} onModul={modulAc} />
      </section>
      <nav className="alt-nav" aria-label="Mobil menü">
        {MOBIL_ALT.map((id) => { const m = MODULLER.find((x) => x.id === id)!; return <button key={id} className={modul === id ? "etkin" : ""} onClick={() => modulAc(id)}><Ikon ad={m.ikon} />{m.kisa}</button>; })}
        <button className={!MOBIL_ALT.includes(modul) ? "etkin" : ""} onClick={() => setYardim(true)}><Ikon ad="daha" />Daha</button>
      </nav>
      {yardim && <Yardim kapat={() => setYardim(false)} modulAc={(m) => { setYardim(false); modulAc(m); }} />}
    </div>
  );
}

function Saat() {
  const [t, setT] = useState(new Date());
  useEffect(() => { const i = setInterval(() => setT(new Date()), 1000); return () => clearInterval(i); }, []);
  return <span className="mono masaustu">{t.toLocaleString("tr-TR", { timeZone: "Europe/Istanbul", weekday: "short", day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit", second: "2-digit" })} TSİ</span>;
}

function Arama({ geo, deneyler, onSecim, onModul }: { geo: any; deneyler: any; onSecim: (s: Secim) => void; onModul: (m: string, ek?: any) => void }) {
  const [q, setQ] = useState(""); const [acik, setAcik] = useState(false); const [i, setI] = useState(0);
  const norm = (s: string) => s.toLocaleLowerCase("tr").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ı/g, "i");
  const sonuc = useMemo(() => {
    if (!geo || q.trim().length < 2) return [];
    const n = norm(q.trim()); const out: { ad: string; alt: string; tur: string; git: () => void }[] = [];
    for (const k of geo.kitalar) if (norm(k.ad).includes(n) || norm(k.en).includes(n)) out.push({ ad: k.ad, alt: "", tur: "kıta", git: () => onSecim({ tur: "kita", ad: k.ad, en: k.en, kutu: k.kutu }) });
    for (const u of Object.values<any>(geo.ulkeOz)) if (norm(u.ad).startsWith(n) || norm(u.en).startsWith(n) || (n.length > 3 && norm(u.ad).includes(n))) out.push({ ad: u.ad, alt: u.kita, tur: "ülke", git: () => onSecim({ tur: "ulke", a3: u.a3, ad: u.ad, kita: u.kita }) });
    let c = 0;
    for (const s of geo.sehir.veri) {
      if (c > 25) break;
      if (norm(s[0]).startsWith(n) || norm(s[1]).startsWith(n)) { const u = geo.ulkeOz[s[2]] || { ad: s[2], kita: "" }; c++;
        out.push({ ad: s[0], alt: `${u.ad}${s[3] ? " · " + s[3] : ""}`, tur: "şehir", git: () => onSecim({ tur: "sehir", a3: s[2], ad: s[0], il: s[3], lon: s[4], lat: s[5], ulkeAd: u.ad, kita: u.kita, nufus: s[6], wikidata: s[10], baskent: s[8] }) }); }
    }
    for (const r of deneyler?.sicil || []) if (norm(r.id).includes(n) || (n.length > 3 && norm(r.ad || "").includes(n))) out.push({ ad: r.id, alt: (r.ad || "").slice(0, 50), tur: "deney", git: () => onModul("lab", { id: r.id }) });
    return out.slice(0, 40);
  }, [q, geo, deneyler]);
  return (
    <div className="ara-kutu">
      <input id="ara" className="giris" placeholder="Ülke, şehir, kıta veya deney ara  ( / )" value={q} onChange={(e) => { setQ(e.target.value); setAcik(true); setI(0); }}
        onFocus={() => setAcik(true)} onBlur={() => setTimeout(() => setAcik(false), 180)}
        onKeyDown={(e) => { if (e.key === "ArrowDown") { setI((x) => Math.min(x + 1, sonuc.length - 1)); e.preventDefault(); } else if (e.key === "ArrowUp") { setI((x) => Math.max(x - 1, 0)); e.preventDefault(); }
          else if (e.key === "Enter" && sonuc[i]) { sonuc[i].git(); setAcik(false); setQ(""); (e.target as HTMLInputElement).blur(); } }} aria-label="Arama" />
      {acik && sonuc.length > 0 && <div className="ara-sonuc" role="listbox">
        {sonuc.map((s, k) => <button key={k} className={k === i ? "secili" : ""} onMouseDown={() => { s.git(); setQ(""); }}><b>{s.ad}</b><span className="kucuk">{s.alt}</span><span className="tur">{s.tur}</span></button>)}
      </div>}
    </div>
  );
}

function KatmanPanel({ kalite, ticaretAg, k, setK, kuresel, ticaret, turkiye, deneyler }: { kalite: KaliteBilgi | null; ticaretAg: any; k: KatmanDurum; setK: (k: KatmanDurum) => void; kuresel: any; ticaret: any; turkiye: any; deneyler: any }) {
  const yillar = ["2025", "2026", "2027", "2028"];
  const satir = (anahtar: keyof KatmanDurum, ad: string, not: React.ReactNode, bagli: boolean) => (
    <label className="katman" key={anahtar}>
      <input type="checkbox" checked={!!k[anahtar]} disabled={!bagli} onChange={(e) => setK({ ...k, [anahtar]: e.target.checked })} />
      <div><div className="ad">{ad} {!bagli && <span className="rozet gri">bağlı değil</span>}</div><div className="not">{not}</div></div>
    </label>);
  return <div className="katman-panel" role="dialog" aria-label="Katmanlar">
    <div style={{ fontWeight: 700, marginBottom: 6 }}>Grafik kalitesi</div>
    <div className="kalite-sec" role="radiogroup" aria-label="Grafik kalitesi">{(["otomatik", ...KALITE_SIRA] as const).map((a) =>
      <button key={a} role="radio" aria-checked={kaliteSecimi(k) === a} className={`btn ${kaliteSecimi(k) === a ? "ana" : ""}`} onClick={() => { const { ayrinti: _, ...r } = k; setK({ ...r, kalite: a }); }}>{KALITE_AD[a]}</button>)}</div>
    <div className="kucuk" style={{ margin: "6px 0 10px" }}>Şu an: <b>{kalite ? KALITE_AD[kalite.efektif] : "…"}</b> ({kalite?.neden || "ölçülüyor"}{kalite?.fps ? `, son hareket ${kalite.fps} kare/sn` : ""}). {kalite ? KALITE_ACIKLAMA[kalite.efektif] : ""}
      {kalite && !kalite.doku && <> Uydu dokusu bu yayında yok (düz vektör zemin).</>}</div>
    <div style={{ fontWeight: 700, marginBottom: 4 }}>Bilgi katmanları</div>
    {satir("makro", "Makro", <>IMF WEO büyüme/enflasyon tahmini; renksiz ülke = veri yok.
      {k.makro && <div style={{ display: "flex", gap: 6, marginTop: 6 }}>
        <select className="giris" value={k.makroGosterge} onChange={(e) => setK({ ...k, makroGosterge: e.target.value as any })}><option value="NGDP_RPCH">Reel büyüme</option><option value="PCPIPCH">Enflasyon</option></select>
        <select className="giris" value={k.makroYil} onChange={(e) => setK({ ...k, makroYil: e.target.value })}>{yillar.map((y) => <option key={y} value={y}>{y} · {Number(y) < (kuresel?.weo?.bu_yil || new Date().getFullYear()) ? "IMF derlemesi" : "IMF tahmini"}</option>)}</select></div>}</>, !!kuresel?.weo)}
    {satir("ticaret", "Ticaret", "Türkiye ↔ ortak ülke akışları (UN Comtrade, ithalat taraması örneklemi). Mavi: ithalat, yeşil: ihracat. Yüksek/ultra kalitede 3B yay.", !!ticaret?.ortaklar?.length)}
    {satir("ticaretAg", "Küresel ticaret ağı", <>UN Comtrade: büyük ekonomilerin en büyük ihracat ortakları{ticaretAg ? ` (${ticaretAg.yil}, ${ticaretAg.bildirenler?.length} bildiren)` : ""}. Kaliteye göre en büyük 60/120/270 akış (düşük kalitede gösterilmez); yüksek/ultra kalitede 3B yay. Bir ülke seçince yalnız onun bağlantıları parlar.</>, !!ticaretAg?.akislar?.length)}
    {satir("lojistik", "Lojistik", "IMF PortWatch boğaz/kanal geçişleri ve izlenen limanlar (yaklaşık konum).", !!kuresel?.bogaz)}
    {satir("arastirma", "Araştırmalar", "Sicildeki deneylerin ülke etiketi (GLOBAL/EM gibi coğrafi olmayanlar gösterilmez).", !!deneyler?.sicil)}
    {satir("sehirler", "Şehirler", "Natural Earth yerleşimleri; yakınlaştıkça yoğunlaşır.", true)}
    <div className="kucuk soluk" style={{ marginTop: 8 }}>Haritada yalnız verisi bağlı katmanlar gösterilir. Enerji, mevzuat, jeopolitik ve ülke riski için haritaya bağlı veri yok; kapsam Sistem modülünde.</div>
    {satir("bolgeler", "İl/eyalet sınırları", "Seçili ülkenin 1. düzey idari bölgeleri.", true)}
  </div>;
}

function YerImi({ secim, onSecim, katman, setKatman }: { secim: Secim; onSecim: (s: Secim) => void; katman: KatmanDurum; setKatman: (k: KatmanDurum) => void }) {
  const [acik, setAcik] = useState(false);
  const [liste, setListe] = useState<{ ad: string; secim: Secim; katman: KatmanDurum }[]>(() => { try { return JSON.parse(localStorage.getItem("atlas.yerimi") || "[]"); } catch { return []; } });
  const kaydet = (l: typeof liste) => { setListe(l); try { localStorage.setItem("atlas.yerimi", JSON.stringify(l)); } catch { /* */ } };
  return <div style={{ position: "relative" }}>
    <button className={`ikon-btn ${acik ? "etkin" : ""}`} onClick={() => setAcik(!acik)} title="Yer imleri ve çalışma alanları"><Ikon ad="yer" /></button>
    {acik && <div className="katman-panel" style={{ right: 46, top: 0 }}>
      <div style={{ fontWeight: 700, marginBottom: 6 }}>Yer imleri / çalışma alanları</div>
      <button className="btn" style={{ width: "100%", marginBottom: 8 }} onClick={() => {
        const ad = prompt("Yer imi adı", secim.tur === "dunya" ? "Dünya" : (secim as any).ad); if (ad) kaydet([...liste, { ad, secim, katman }]);
      }}>+ Bu görünümü kaydet (seçim + katmanlar)</button>
      {liste.length === 0 && <div className="bos">Kayıtlı yer imi yok.</div>}
      {liste.map((y, i) => <div key={i} className="liste-satir"><a href="#" onClick={(e) => { e.preventDefault(); setKatman(y.katman); onSecim(y.secim); setAcik(false); }}>{y.ad}</a>
        <button className="btn sag" style={{ padding: "2px 8px" }} onClick={() => kaydet(liste.filter((_, k) => k !== i))}>sil</button></div>)}
      <div className="kucuk">Yer imleri bu tarayıcıda saklanır.</div>
    </div>}
  </div>;
}

function ZamanCizelgesi({ acik, setAcik, deneyler, hafiza, portfoy, saglik, onModul }: any) {
  const olaylar = useMemo(() => {
    const o: { t: string; baslik: string; alt: string; tur: string; git: () => void }[] = [];
    for (const r of deneyler?.sicil || []) { o.push({ t: r.kayit_zamani, baslik: `Sicil kaydı: ${r.id}`, alt: (r.ad || "").slice(0, 80), tur: "deneysel", git: () => onModul("lab", { id: r.id }) });
      if (r.sonuc_zamani) o.push({ t: r.sonuc_zamani, baslik: `Sonuç: ${r.id}`, alt: (r.not || r.not_ || "").slice(0, 80), tur: "deneysel", git: () => onModul("lab", { id: r.id }) }); }
    for (const e of hafiza?.elestiriler || []) if (e.commit_zamani) o.push({ t: e.commit_zamani, baslik: `Eleştiri: ${e.dosya.split("/").pop()}`, alt: `kritik ${e.kritik ?? "?"} · önemli ${e.onemli} · küçük ${e.kucuk}`, tur: "deneysel", git: () => onModul("ai") });
    for (const ad of ["P1", "P2"]) for (const r of portfoy?.[ad]?.islemler || []) o.push({ t: r.sinyal_ts_iso, baslik: `${ad}: ${r.sembol} ${r.aday}`, alt: `${r.durum}${r.neden ? " · " + r.neden : ""}`, tur: "sanal", git: () => onModul("finans") });
    for (const w of saglik?.is_akislari || []) if (w.saglik === "gecikmis" || w.saglik === "hata") o.push({ t: w.son_beklenen || w.son_calisma?.baslangic, baslik: `Otomasyon: ${w.ad}`, alt: w.saglik_neden, tur: "uyari", git: () => onModul("sistem") });
    return o.filter((x) => x.t).sort((a, b) => b.t.localeCompare(a.t)).slice(0, 80);
  }, [deneyler, hafiza, portfoy, saglik]);
  return <>
    <div className="zc-bas" onClick={() => setAcik(!acik)} role="button" aria-expanded={acik}>
      <span style={{ width: 16, height: 16, display: "inline-block" }}><Ikon ad="arsiv" /></span><b>Olay zaman çizelgesi</b> {olaylar.length} gerçek kayıt · {acik ? "gizle" : "göster"} <span className="kbd">T</span>
      {olaylar[0] && !acik && <span className="kucuk" style={{ marginLeft: 12, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>Son: {zaman(olaylar[0].t, true)} · {olaylar[0].baslik}</span>}
    </div>
    {acik && <div className="zc-govde">{olaylar.map((x, i) => <div key={i} className="zc-olay" onClick={x.git}>
      <div className="z">{zaman(x.t, true)} <Rozet tur={x.tur === "uyari" ? "uyari" : x.tur}>{x.tur === "uyari" ? "uyarı" : undefined}</Rozet></div>
      <div style={{ fontWeight: 600, margin: "3px 0" }}>{x.baslik}</div><div className="kucuk">{x.alt}</div></div>)}</div>}
  </>;
}

function Yardim({ kapat, modulAc }: { kapat: () => void; modulAc: (m: string) => void }) {
  return <div className="modal-arka" onClick={kapat}><div className="modal" onClick={(e) => e.stopPropagation()}>
    <h3 style={{ marginTop: 0 }}>Kısayollar ve modüller</h3>
    <div className="iki-sutun" style={{ gridTemplateColumns: "1fr 1fr" }}>
      <div>{[["/", "Arama"], ["G", "2D / 3D küre"], ["L", "Katmanlar"], ["T", "Zaman çizelgesi"], ["F", "Tam ekran"], ["Esc", "Çekmeceyi kapat"], ["Alt+← / Alt+→", "Geri / ileri"], ["1–0", "Modüller"]].map(([k, a]) => <div key={k} className="liste-satir"><span className="kbd">{k}</span><span className="sag">{a}</span></div>)}</div>
      <div>{MODULLER.map((m, i) => <div key={m.id} className="liste-satir"><a href="#" onClick={(e) => { e.preventDefault(); modulAc(m.id); }}>{m.ad}</a><span className="kbd sag">{(i + 1) % 10}</span></div>)}</div>
    </div>
    <button className="btn" style={{ marginTop: 12 }} onClick={kapat}>Kapat</button>
  </div></div>;
}

interface CalismaAlani { ad: string; zaman: string; modul: string; secim: Secim; katman: KatmanDurum; kamera: Kamera | null; cekmece: "kapali" | "kucuk" | "orta" | "tam" }
function CalismaAlanlari({ al, uygula }: { al: () => Omit<CalismaAlani, "ad" | "zaman">; uygula: (c: CalismaAlani) => void }) {
  const [acik, setAcik] = useState(false);
  const [liste, setListe] = useState<CalismaAlani[]>(() => { try { return JSON.parse(localStorage.getItem("atlas.calisma") || "[]"); } catch { return []; } });
  const kaydet = (l: CalismaAlani[]) => { setListe(l); try { localStorage.setItem("atlas.calisma", JSON.stringify(l)); } catch { /* */ } };
  const kok = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (!acik) return;
    const tus = (e: KeyboardEvent) => { if (e.key === "Escape") setAcik(false); };
    const tik = (e: MouseEvent) => { if (kok.current && !kok.current.contains(e.target as Node)) setAcik(false); };
    window.addEventListener("keydown", tus); window.addEventListener("mousedown", tik);
    return () => { window.removeEventListener("keydown", tus); window.removeEventListener("mousedown", tik); };
  }, [acik]);
  const MODUL_AD = Object.fromEntries(MODULLER.map((m) => [m.id, m.kisa]));
  return <div style={{ position: "relative" }} ref={kok}>
    <button className={`ikon-btn ${acik ? "etkin" : ""}`} onClick={() => setAcik(!acik)} title="Çalışma alanları (W)" aria-expanded={acik}><Ikon ad="kaydet" /></button>
    {acik && <div className="katman-panel ca-menu" role="dialog" aria-label="Çalışma alanları">
      <div style={{ fontWeight: 700, marginBottom: 4 }}>Çalışma alanları</div>
      <div className="kucuk" style={{ marginBottom: 8 }}>Modül, seçim, katmanlar, harita kamerası (2D/3D dahil) ve panel durumu birlikte saklanır.</div>
      <button className="btn ana" style={{ width: "100%", marginBottom: 8 }} onClick={() => { const ad = prompt("Çalışma alanı adı", "Çalışma alanı " + (liste.length + 1)); if (ad) kaydet([{ ...al(), ad, zaman: new Date().toISOString() }, ...liste.filter((x) => x.ad !== ad)]); }}>+ Şu anki görünümü kaydet</button>
      {liste.length === 0 && <div className="bos">Kayıtlı çalışma alanı yok.</div>}
      {liste.map((c) => <div key={c.ad} className="ca-satir" onClick={() => { uygula(c); setAcik(false); }}>
        <span className="ad">{c.ad}<div className="kucuk">{MODUL_AD[c.modul] || c.modul}{c.secim.tur !== "dunya" ? " · " + (c.secim as any).ad : ""}{c.kamera?.kure ? " · 3D" : ""}</div></span>
        <button className="btn" style={{ padding: "2px 8px" }} onClick={(e) => { e.stopPropagation(); kaydet(liste.filter((x) => x.ad !== c.ad)); }}>sil</button></div>)}
      <div style={{ display: "flex", gap: 6, marginTop: 8 }}>
        <button className="btn" onClick={() => { const b = new Blob([JSON.stringify(liste, null, 1)], { type: "application/json" }); const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = "atlas-calisma-alanlari.json"; a.click(); }}>Dışa aktar</button>
        <label className="btn" style={{ cursor: "pointer" }}>İçe aktar<input type="file" accept="application/json" hidden onChange={async (e) => { const f = e.target.files?.[0]; if (!f) return; try { const l = JSON.parse(await f.text()); if (Array.isArray(l)) kaydet(l); } catch { alert("Dosya okunamadı"); } }} /></label>
      </div>
      <div className="kucuk" style={{ marginTop: 6 }}>Bu tarayıcıda saklanır; dışa aktarılan dosya başka cihaza aktarılabilir.</div>
    </div>}
  </div>;
}

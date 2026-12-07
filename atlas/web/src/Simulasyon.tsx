import React, { useEffect, useMemo, useState } from "react";
import { cozumle, simule, senaryoKimligi, Parametre, Sonuc, SimVeri, VARSAYILAN } from "./sim/motor";
import { getir, getirIkili, dolar, yuzde, sayi, zaman } from "./veri";
import { CizgiGrafik, Lejant, Rozet, VeriYok } from "./Ortak";

const TREND4 = ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"];
const HAZIR: Record<string, { ad: string; p: Partial<Parametre> }> = {
  "1b": { ad: "K-REJİM-1b (tüm adaylar, model seçimi)", p: {} },
  p1: { ad: "P1 kuralı (4 trend stratejisi, model seçimi)", p: { stratlar: TREND4 } },
  filtresiz: { ad: "Filtresiz (model seçimi yok)", p: { secim: false } },
  maliyet2: { ad: "Maliyet ×2 (dayanıklılık)", p: { mal_kat: 2 } },
};
interface Kayit { id: string; ad: string; p: Partial<Parametre>; zaman: string; ozet: { son: number; n: number; dd: number }; motor: string; veri: string }

const tarihStr = (t: number) => new Date(t * 1000).toISOString().slice(0, 10);
const tarihTs = (s: string) => Math.floor(Date.parse(s + "T00:00:00Z") / 1000);

export function Simulasyon() {
  const [V, setV] = useState<SimVeri | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [ilerleme, setIlerleme] = useState("meta");
  const [A, setA] = useState<Partial<Parametre>>(HAZIR.p1.p);
  const [B, setB] = useState<Partial<Parametre>>({ ...HAZIR.p1.p, tau: 0.1 });
  const [sonuc, setSonuc] = useState<{ a: Sonuc; b: Sonuc; idA: string; idB: string; zaman: string; sure: number } | null>(null);
  const [kayitlar, setKayitlar] = useState<Kayit[]>(() => { try { return JSON.parse(localStorage.getItem("atlas.senaryo") || "[]"); } catch { return []; } });
  const [dogrulama, setDogrulama] = useState<string | null>(null);
  const [islemSekme, setIslemSekme] = useState<"a" | "b">("a");

  useEffect(() => {
    (async () => {
      try {
        const meta = await getir("sim/meta.json"); setIlerleme("sinyaller (~10 MB)");
        const [s, k] = await Promise.all([getirIkili("sim/sinyal.bin"), getirIkili("sim/kapanis.bin")]);
        setV(cozumle(meta, s, k)); setIlerleme("hazır");
      } catch (e: any) { setHata(String(e.message || e)); }
    })();
  }, []);

  const calistir = async () => {
    if (!V) return; const t = performance.now();
    const a = simule(V, A), b = simule(V, B);
    setSonuc({ a, b, idA: await senaryoKimligi(V.meta, A), idB: await senaryoKimligi(V.meta, B), zaman: new Date().toISOString(), sure: performance.now() - t });
  };
  const kaydet = async (p: Partial<Parametre>, s: Sonuc) => {
    if (!V) return; const id = await senaryoKimligi(V.meta, p); const ad = prompt("Senaryo adı", id) || id;
    const l = [{ id, ad, p, zaman: new Date().toISOString(), ozet: { son: s.son, n: s.n, dd: s.dd }, motor: V.meta.motor_surum, veri: V.meta.veri_surum }, ...kayitlar.filter((k) => k.id !== id)];
    setKayitlar(l); try { localStorage.setItem("atlas.senaryo", JSON.stringify(l)); } catch { /* */ }
  };
  const yenidenUret = async (k: Kayit) => {
    if (!V) return;
    if (k.veri !== V.meta.veri_surum || k.motor !== V.meta.motor_surum) { setDogrulama(`${k.ad}: kayıt farklı veri/motor sürümüyle üretilmiş (${k.veri}); aynı sonuç beklenmez.`); return; }
    const s = simule(V, k.p); const ayni = s.son === k.ozet.son && s.n === k.ozet.n && s.dd === k.ozet.dd;
    setDogrulama(`${k.ad} (${k.id}) yeniden çalıştırıldı: ${ayni ? "sonuç birebir aynı ✓" : `FARKLI — kayıt ${k.ozet.son}, şimdi ${s.son}`}`);
    setA(k.p);
  };

  if (hata) return <div className="sayfa"><h1>Senaryo simülatörü</h1><div className="hata-kutu">Simülasyon verisi yüklenemedi: {hata}. Sonuç üretilmez.</div></div>;
  return <div className="sayfa">
    <h1>Ekonomik senaryo simülatörü</h1>
    <p className="aciklama">Mevcut <b>K-REJİM-1b portföy motoru</b> tarayıcıda çalışır (Python referansıyla birebir aynı sonucu verdiği test edildi). Sonuçlar <Rozet tur="tarihsel" /> geriye dönük hesaptır; P1/P2 sanal portföylerine ve ileri deneylere hiçbir şey yazılmaz.</p>
    {!V ? <div className="bos">Yükleniyor: {ilerleme}…</div> : <>
      <div className="uyari-kutu">{V.meta.uyari}</div>
      <div className="iki-sutun" style={{ gridTemplateColumns: "1fr 1fr" }}>
        <ParamForm baslik="Temel senaryo (A)" renk="#2de2c5" p={A} setP={setA} V={V} />
        <ParamForm baslik="Alternatif senaryo (B)" renk="#f5b14a" p={B} setP={setB} V={V} />
      </div>
      <div style={{ display: "flex", gap: 10, alignItems: "center", margin: "4px 0 14px" }}>
        <button className="btn ana" onClick={calistir}>Senaryoları çalıştır</button>
        <span className="kucuk">Veri sürümü <span className="mono">{V.meta.veri_surum}</span> · motor <span className="mono">{V.meta.motor_surum.split(" (")[0]}</span> · {sayi(V.meta.n)} aday sinyal · {V.meta.semboller.length} coin</span>
      </div>
      {sonuc && <Sonuclar r={sonuc} V={V} onKaydet={kaydet} A={A} B={B} islemSekme={islemSekme} setIslemSekme={setIslemSekme} />}
      <div className="kart"><h3>Kaydedilen senaryolar ({kayitlar.length})</h3>
        {dogrulama && <div className={dogrulama.includes("✓") ? "uyari-kutu" : "hata-kutu"} style={dogrulama.includes("✓") ? { borderColor: "#1e5c38", background: "#0b2415", color: "#bff0cf" } : {}}>{dogrulama}</div>}
        {kayitlar.length === 0 ? <div className="bos">Kayıt yok. Bir sonucu "Kaydet" ile saklayın; kimlik, parametre, veri ve motor sürümü birlikte saklanır.</div> :
          <table className="tablo"><thead><tr><th>Senaryo</th><th>Kimlik</th><th className="num">Son sermaye</th><th className="num">İşlem</th><th className="num">Düşüş</th><th>Kaydedildi</th><th /></tr></thead><tbody>
            {kayitlar.map((k) => <tr key={k.id}><td>{k.ad}</td><td className="mono kucuk">{k.id}</td><td className="num">{dolar(k.ozet.son)}</td><td className="num">{k.ozet.n}</td><td className="num">{yuzde(k.ozet.dd, 1)}</td><td className="kucuk">{zaman(k.zaman, true)}</td>
              <td><button className="btn" onClick={() => yenidenUret(k)}>Yeniden üret</button> <button className="btn" onClick={() => { const l = kayitlar.filter((x) => x.id !== k.id); setKayitlar(l); localStorage.setItem("atlas.senaryo", JSON.stringify(l)); }}>sil</button></td></tr>)}
          </tbody></table>}
        <div className="kucuk">Senaryolar bu tarayıcıda saklanır.</div>
      </div>
      <div className="kart"><h3>Desteklenmeyen / modellenmeyen</h3>
        {Object.entries(V.meta.desteklenmeyen).map(([k, v]) => <div key={k} className="liste-satir"><span className="rozet gri">{k}</span><span>{v}</span></div>)}
        <div className="liste-satir"><span className="rozet gri">canlı</span><span>Canlı/sanal sonuç burada üretilmez; P1/P2 için Finans modülüne bakın.</span></div>
      </div>
    </>}
  </div>;
}

function ParamForm({ baslik, renk, p, setP, V }: { baslik: string; renk: string; p: Partial<Parametre>; setP: (p: Partial<Parametre>) => void; V: SimVeri }) {
  const q = { ...VARSAYILAN, ...p };
  const ayar = (k: keyof Parametre, v: any) => setP({ ...p, [k]: v });
  const M = V.meta;
  return <div className="kart" style={{ borderTop: `2px solid ${renk}` }}>
    <h3>{baslik} <span className="sag"><select className="giris" style={{ width: "auto" }} value="" onChange={(e) => e.target.value && setP(HAZIR[e.target.value].p)}>
      <option value="">hazır senaryo…</option>{Object.entries(HAZIR).map(([k, h]) => <option key={k} value={k}>{h.ad}</option>)}</select></span></h3>
    <div className="form-izgara">
      <label>Başlangıç tarihi<input type="date" className="giris" min={tarihStr(M.aralik_t0)} max={tarihStr(M.aralik_t1)} value={tarihStr(q.t0 ?? M.aralik_t0)} onChange={(e) => ayar("t0", e.target.value ? tarihTs(e.target.value) : null)} /></label>
      <label>Bitiş tarihi (hariç)<input type="date" className="giris" min={tarihStr(M.aralik_t0)} max={tarihStr(M.aralik_t1)} value={tarihStr(q.t1 ?? M.aralik_t1)} onChange={(e) => ayar("t1", e.target.value ? tarihTs(e.target.value) : null)} /></label>
      <label>Başlangıç sermayesi ($)<input type="number" className="giris" min={100} step={100} value={q.bas} onChange={(e) => ayar("bas", Math.max(100, Number(e.target.value)))} /></label>
      <label>İşlem başı risk (%)<input type="number" className="giris" min={0.1} max={5} step={0.1} value={+(q.risk * 100).toFixed(2)} onChange={(e) => ayar("risk", Number(e.target.value) / 100)} /></label>
      <label>Toplam açık risk ≤ (%)<input type="number" className="giris" min={0.5} max={50} step={0.5} value={+(q.top * 100).toFixed(2)} onChange={(e) => ayar("top", Number(e.target.value) / 100)} /></label>
      <label>Aynı yön riski ≤ (%)<input type="number" className="giris" min={0.5} max={50} step={0.5} value={+(q.yon * 100).toFixed(2)} onChange={(e) => ayar("yon", Number(e.target.value) / 100)} /></label>
      <label>Nominal tavanı (× özkaynak)<input type="number" className="giris" min={0.5} max={20} step={0.5} value={q.nom} onChange={(e) => ayar("nom", Number(e.target.value))} /></label>
      <label>Maliyet çarpanı (×)<input type="number" className="giris" min={0} max={5} step={0.25} value={q.mal_kat} onChange={(e) => ayar("mal_kat", Number(e.target.value))} /><span className="kucuk">temel: yön başına %0,08 + stop %0,05</span></label>
      <label>Fonlama<select className="giris" value={q.fon ? "1" : "0"} onChange={(e) => ayar("fon", e.target.value === "1")}><option value="1">gerçek fonlama dahil</option><option value="0">hariç</option></select></label>
      <label>Model seçimi<select className="giris" value={q.secim ? "1" : "0"} onChange={(e) => ayar("secim", e.target.value === "1")}><option value="1">tahmin &gt; eşik</option><option value="0">kapalı (tüm adaylar)</option></select></label>
      <label>Model eşiği τ (beklenen R)<input type="number" className="giris" step={0.01} disabled={!q.secim} value={q.tau} onChange={(e) => ayar("tau", Number(e.target.value))} /></label>
      <label>Giriş gecikmesi<input className="giris" disabled value="henüz desteklenmiyor" /></label>
    </div>
    <div style={{ marginTop: 10 }} className="kucuk">Stratejiler</div>
    <div style={{ display: "flex", flexWrap: "wrap", gap: "4px 12px", fontSize: 12.5 }}>
      {M.stratlar.map((s) => { const sec = !q.stratlar || q.stratlar.includes(s); return <label key={s}><input type="checkbox" checked={sec} onChange={(e) => {
        const cur = q.stratlar ?? M.stratlar; const yeni = e.target.checked ? [...cur, s] : cur.filter((x) => x !== s); ayar("stratlar", yeni.length === M.stratlar.length ? null : yeni.sort());
      }} /> {s}</label>; })}
    </div>
    <details style={{ marginTop: 8 }}><summary className="kucuk" style={{ cursor: "pointer" }}>Coinler ({q.semboller ? q.semboller.length : M.semboller.length}/{M.semboller.length})</summary>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "4px 12px", fontSize: 12.5, marginTop: 6 }}>
        {M.semboller.map((s) => { const sec = !q.semboller || q.semboller.includes(s); return <label key={s}><input type="checkbox" checked={sec} onChange={(e) => {
          const cur = q.semboller ?? M.semboller; const yeni = e.target.checked ? [...cur, s] : cur.filter((x) => x !== s); ayar("semboller", yeni.length === M.semboller.length ? null : yeni.sort());
        }} /> {s.replace("USDT", "")}</label>; })}
      </div></details>
  </div>;
}

function Sonuclar({ r, V, onKaydet, A, B, islemSekme, setIslemSekme }: any) {
  const satir = (ad: string, f: (s: Sonuc) => React.ReactNode) => <tr><td>{ad}</td><td className="num">{f(r.a)}</td><td className="num">{f(r.b)}</td></tr>;
  const basA = { ...VARSAYILAN, ...A }.bas, basB = { ...VARSAYILAN, ...B }.bas;
  const ay = (s: Sonuc, bas: number) => { const ilk = s.egri.find((x) => true)!; const sure = (s.egri[s.egri.length - 1].t - ilk.t) / 86400 / 30.44; return Math.pow(s.son / bas, 1 / Math.max(sure, 1)) - 1; };
  const sec: Sonuc = islemSekme === "a" ? r.a : r.b;
  return <>
    <div className="iki-sutun">
      <div className="kart"><h3>Karşılaştırma <span className="sag kucuk">{zaman(r.zaman, true)} · {r.sure.toFixed(0)} ms</span></h3>
        <table className="tablo"><thead><tr><th /><th className="num" style={{ color: "#2de2c5" }}>A <span className="mono">{r.idA}</span></th><th className="num" style={{ color: "#f5b14a" }}>B <span className="mono">{r.idB}</span></th></tr></thead><tbody>
          {satir("Net K/Z", (s) => <span className={s.son >= (s === r.a ? basA : basB) ? "pozitif" : "negatif"}>{dolar(s.son - (s === r.a ? basA : basB))}</span>)}
          {satir("Son sermaye (tüm pozisyonlar kapandığında)", (s) => dolar(s.son))}
          {satir("Toplam getiri", (s) => yuzde(s.son / (s === r.a ? basA : basB) - 1, 1))}
          {satir("Aylık bileşik getiri", (s) => yuzde(ay(s, s === r.a ? basA : basB), 2))}
          {satir("En derin MTM düşüşü (saatlik)", (s) => <span className="negatif">{yuzde(s.dd, 1)}</span>)}
          {satir("Aylık getiri / düşüş", (s) => (ay(s, s === r.a ? basA : basB) / -s.dd).toFixed(3))}
          {satir("Alınan işlem", (s) => sayi(s.n))}
          {satir("Aday sinyal", (s) => sayi(s.aday))}
          {satir("Red: aynı coinde açık / toplam risk / yön riski / nominal", (s) => `${sayi(s.neden.sembol)} / ${sayi(s.neden.toplam)} / ${sayi(s.neden.yon)} / ${sayi(s.neden.nominal)}`)}
          {satir("Toplam işlem maliyeti", (s) => dolar(s.maliyet))}
          {satir("İşlem başı ort. net R", (s) => s.islemler.length ? (s.islemler.reduce((a, x) => a + x.R, 0) / s.islemler.length).toFixed(3) : "—")}
          {satir("İsabet (net > 0)", (s) => s.islemler.length ? yuzde(s.islemler.filter((x) => x.net > 0).length / s.islemler.length, 0, false) : "—")}
        </tbody></table>
        <div style={{ display: "flex", gap: 8, marginTop: 10 }}><button className="btn" onClick={() => onKaydet(A, r.a)}>A'yı kaydet</button><button className="btn" onClick={() => onKaydet(B, r.b)}>B'yi kaydet</button></div>
        <div className="kucuk" style={{ marginTop: 8 }}>Likidasyon varsayımı: modellenmez (nominal tavanı dışında kaldıraç kısıtı yok). Kayma: maliyet çarpanına dahil sabit oran; boyuta göre artan etki modellenmez.</div>
      </div>
      <div className="kart"><h3>Sermaye eğrisi (MTM, günlük örnek) <span className="sag"><Lejant seriler={[{ ad: "A", renk: "#2de2c5" }, { ad: "B", renk: "#f5b14a" }]} /></span></h3>
        <CizgiGrafik yuk={260} seriler={[{ ad: "A", renk: "#2de2c5", noktalar: r.a.egri.map((x: any) => ({ t: x.t, v: x.e })) }, { ad: "B", renk: "#f5b14a", noktalar: r.b.egri.map((x: any) => ({ t: x.t, v: x.e })) }]} bicim={(v) => sayi(v, 0) + " $"} />
        <h3 style={{ marginTop: 12 }}>Aylık getiri (A / B)</h3>
        <div style={{ maxHeight: 220, overflowY: "auto" }}><table className="tablo"><tbody>{r.a.aylik.map((x: any, i: number) => { const b = r.b.aylik[i]; return x.getiri === 0 && (!b || b.getiri === 0) ? null :
          <tr key={x.ay}><td className="mono kucuk">{x.ay}</td><td className={`num ${x.getiri >= 0 ? "pozitif" : "negatif"}`}>{yuzde(x.getiri, 1)}</td><td className={`num ${b?.getiri >= 0 ? "pozitif" : "negatif"}`}>{yuzde(b?.getiri, 1)}</td></tr>; })}</tbody></table></div>
      </div>
    </div>
    <div className="kart"><h3>İşlemler <span className="sag"><span className="sekmeler" style={{ margin: 0, border: 0 }}><button className={islemSekme === "a" ? "etkin" : ""} onClick={() => setIslemSekme("a")}>A</button><button className={islemSekme === "b" ? "etkin" : ""} onClick={() => setIslemSekme("b")}>B</button></span></span></h3>
      <div style={{ maxHeight: 360, overflowY: "auto" }}><table className="tablo"><thead><tr><th>Giriş</th><th>Çıkış</th><th>Coin</th><th>Strateji</th><th>Yön</th><th className="num">Nominal</th><th className="num">Net %</th><th className="num">R</th><th className="num">Maliyet</th></tr></thead><tbody>
        {sec.islemler.slice(-300).reverse().map((x, i) => <tr key={i}><td className="kucuk">{zaman(x.tg, true)}</td><td className="kucuk">{zaman(x.tc, true)}</td><td>{x.sembol.replace("USDT", "")}</td><td className="mono kucuk">{x.strat}</td><td>{x.yon > 0 ? "uzun" : "kısa"}</td>
          <td className="num">{dolar(x.nom, 0)}</td><td className={`num ${x.net >= 0 ? "pozitif" : "negatif"}`}>{yuzde(x.net, 2)}</td><td className="num">{x.R.toFixed(2)}</td><td className="num">{dolar(x.maliyet)}</td></tr>)}
      </tbody></table></div>
      <div className="kucuk">Son 300 işlem gösteriliyor ({sec.islemler.length} toplam).</div>
    </div>
  </>;
}

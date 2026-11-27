"""Kendi kendine yeten HTML kontrol paneli (rapor/panel.html). İnternet bağlantısı gerektirmez.
Sadece görünüm katmanıdır: rapor sözlüğünü okur, hiçbir hesaplama yapmaz."""
import html
from collections import Counter
from .analiz import FAKTORLER, REJIMLER
from .ayarlar import degiskenler
from . import RAPOR
from .sinyal import VARLIK_ADI
UFUK_AD = {"gunluk": "1-5 iş günü", "haftalik": "1-4 hafta"}

SINIF_RENK = {"ÇOK GÜÇLÜ FIRSAT": "var(--iyi)", "GÜÇLÜ FIRSAT": "var(--iyi)", "İZLEME": "var(--izle)",
              "RİSK UYARISI": "var(--risk)", "SİNYAL YOK": "var(--mut)"}
SINIF_KISA = {"ÇOK GÜÇLÜ FIRSAT": "Çok güçlü fırsat", "GÜÇLÜ FIRSAT": "Güçlü fırsat", "İZLEME": "İzleme",
              "RİSK UYARISI": "Risk uyarısı", "SİNYAL YOK": "Sinyal yok"}
DURUM_AD = {"aktif": "Aktif (otomatik)", "aktif-kod-kesfi": "Aktif, kod keşifle bulunuyor", "turetilmis": "Türetilmiş",
            "pasif-planli": "Ücretsiz kaynak var, sonraki aşamada", "pasif-nitel": "Nitel, haber puanlaması sonraki aşamada",
            "pasif-ucretli": "Sadece ücretli kaynak", "pasif-kazima": "Kazıma, hukuki kontrol bekliyor",
            "pasif-turetilmis": "Türetilecek, sonraki aşamada", "pasif-api-yok": "Resmi kaynak, API yok",
            "pasif-tahmin": "Sadece tahmin/vekil"}
VARLIK_SIRA = ["usdtry", "gramaltin", "xu100", "xbank", "tlmevduat"]


def e(x):
    return html.escape("" if x is None else str(x))


def _cubuk(v, olcek=2.0):
    """Ortası sıfır olan yatay çubuk."""
    if v is None:
        return '<div class="cb"></div>'
    w = min(abs(v) / olcek, 1) * 50
    sol = 50 if v >= 0 else 50 - w
    renk = "var(--poz)" if v >= 0 else "var(--neg)"
    return f'<div class="cb"><span style="left:{sol:.1f}%;width:{w:.1f}%;background:{renk}"></span><i></i></div>'


def _etiket(sinif):
    return f'<span class="et" style="--c:{SINIF_RENK.get(sinif, "var(--mut)")}">{e(SINIF_KISA.get(sinif, sinif))}</span>'


def _sinyal_detay(s):
    deg = "".join(
        f"<li><b>{e(d['faktor_adi'])}</b> <span class='mut'>(katkı {d['katki']:+.2f})</span><ul>" +
        "".join(f"<li>{e(o['degisken'])}: <b>{e(o['deger'])}</b> <span class='mut'>· {e(o['veri_tarihi'])} · {e(o['kaynak'])} · z {o['z']:+.2f}</span></li>"
                for o in d["ornekler"]) + "</ul></li>" for d in s["degiskenler"])
    satir = [("Neden", s["neden"]), ("Hedef", s["hedef"]), ("Geçersizlik", s["gecersizlik"]),
             ("Risk/getiri", s["risk_getiri"]), ("Tarihsel isabet", s["tarihsel_olasilik"]),
             ("Öznel güven", s["oznel_guven"]), ("Fiyatlama", s.get("fiyatlama", "")),
             ("Bozabilecekler", "; ".join(s["gecersiz_kilar"])), ("Veri tazeliği", s["veri_tazeligi"])]
    dl = "".join(f"<dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in satir)
    return f"<ul class='deg'>{deg}</ul><dl>{dl}</dl>"


def _varlik_kartlari(sinyaller):
    gr = {}
    for s in sinyaller:
        gr.setdefault(s["varlik"], {})[s["ufuk"]] = s
    out = []
    for v in VARLIK_SIRA:
        if v not in gr:
            continue
        ad = next(iter(gr[v].values()))["varlik_adi"]
        satirlar = ""
        for uf in ("gunluk", "haftalik"):
            s = gr[v].get(uf)
            if not s:
                continue
            satirlar += (f"<details class='uf'><summary><span class='ufa'>{e(s['ufuk_aciklama'])}</span>{_etiket(s['sinif'])}"
                         f"<span class='yon'>{e(s['yon'])}</span>{_cubuk(s['skor'], 3)}<span class='sk'>{s['skor']:+.2f}</span></summary>"
                         f"{_sinyal_detay(s)}</details>")
        out.append(f"<div class='kart varlik'><h3>{e(ad)}</h3>{satirlar}</div>")
    return "".join(out)


def _stopek(t):
    return f" <span class='mut'>(%{t['stop_mesafe_yuzde']})</span>" if t.get("stop") else ""


def _zayif(x):
    return "zayif" if x is not None and x < 0.5 else ""


def _yz(x):
    return "—" if x is None else f"%{x*100:.0f}"


def _bos(x):
    return "—" if x is None else e(x)


def uret(r):
    RAPOR.mkdir(exist_ok=True)
    rp = r.get("rejim_olasilik", {})
    rejim_ad = REJIMLER.get(r.get("rejim"), "—")
    sinyaller = r.get("sinyaller", [])
    say = Counter(s["sinif"] for s in sinyaller)
    saglik = r.get("saglik", [])
    kes = [d for d in saglik if d["kesinti"]]
    kat = r.get("katalog", {})

    kpi = f"""
<div class="kpi"><div class="kl">Piyasa rejimi</div><div class="kv">{e(rejim_ad)}</div>
  <div class="ks">baskın rejim · olasılık değil, kalibre edilmemiş skor sıralaması</div></div>
<div class="kpi"><div class="kl">Sinyaller</div><div class="kv">{say.get('RİSK UYARISI', 0)} risk · {say.get('GÜÇLÜ FIRSAT', 0) + say.get('ÇOK GÜÇLÜ FIRSAT', 0)} fırsat</div>
  <div class="ks">{say.get('İZLEME', 0)} izleme · 5 varlık × 2 ufuk</div></div>
<div class="kpi"><div class="kl">Veri sağlığı</div><div class="kv">{len(saglik) - len(kes)}/{len(saglik)} güncel</div>
  <div class="ks">{('kesinti: ' + ', '.join(str(d['no']) for d in kes[:8])) if kes else 'kesinti yok'}</div></div>
<div class="kpi"><div class="kl">Kapsam</div><div class="kv">{kat.get('aktif', '—')}/{kat.get('toplam', 500)} değişken</div>
  <div class="ks">model sürümü {e(r.get('surum', '1'))} · {r.get('revizyon_sayisi', 0)} veri revizyonu kayıtlı</div></div>"""

    # yüzde gösterilmez (softmax skoru olasılık değil); yalnızca sıra
    rejim = "".join(f"<div class='rj'><span>{e(REJIMLER[k])}</span><b>{i}.</b></div>"
                    for i, (k, v) in enumerate(sorted(rp.items(), key=lambda kv: -kv[1]), 1))
    fak = "".join(f"<div class='fk'><span class='fn'>{e(FAKTORLER[k])}</span>{_cubuk(v)}<span class='fv'>{'—' if v is None else f'{v:+.2f}'}</span>"
                  f"<span class='mut fu'>{r.get('faktor_uye', {}).get(k, 0)} üye</span></div>" for k, v in r.get("faktorler", {}).items())
    uy = "".join(f"<li><b>[{e(u['durum'])}]</b> {e(u['baslik'])}: {e(u['aciklama'])}</li>" for u in r.get("uyarilar", [])) \
        or "<li class='mut'>Erken uyarı yok</li>"
    an = "".join(f"<li>{e(a['degisken'])} <span class='mut'>(no {a['no']})</span> <b>z {a['z']:+.2f}</b> {e(a['tetik'])}</li>"
                 for a in r.get("anomaliler", [])) or "<li class='mut'>Olağan dışı hareket yok</li>"
    bt = "".join(f"<tr><td>{e(VARLIK_ADI.get(b['varlik'], b['varlik']))}</td><td>{e(UFUK_AD.get(b['ufuk'], b['ufuk']))}</td><td>{b['toplam_gun']}</td><td>{b['guclu_ve_ustu']}</td>"
                 f"<td class='{_zayif(b['isabet_guclu'])}'>{_yz(b['isabet_guclu'])}</td><td>{_bos(b['ort_net_guclu'])}</td>"
                 f"<td>{b.get('risk_uyarisi_n', '—')}</td><td class='{_zayif(b.get('isabet_risk'))}'>{_yz(b.get('isabet_risk'))}</td>"
                 f"<td>{b['buyuk_hareket']}</td><td>{_bos(b['kacirma_orani'])}</td></tr>"
                 for b in r.get("backtest", [])) or "<tr><td colspan=10 class='mut'>Henüz test yapılmadı</td></tr>"
    MOD_AD = {"makro": "Sadece makro", "trend": "Sadece trend", "birlesik": "Birleşik"}
    tk = "".join(f"<tr><td>{e(t['varlik_adi'])}</td><td><b>{t['trend_skor']:+.2f}</b></td><td>%{t['r252']:+.1f}</td><td>%{t['r63']:+.1f}</td>"
                 f"<td>%{t['sma200']:+.1f}</td><td>{ {1: 'yukarı', -1: 'aşağı', 0: 'yok'}.get(t['kirilim'], '—') }</td>"
                 f"<td>{_bos(t['makro_skor'])}</td><td>{e(t['uyum'])}</td><td><b>{e(t['birlesik'])}</b></td>"
                 f"<td>{_bos(t['stop'])}{_stopek(t)}</td></tr>"
                 for t in r.get("teknik", [])) or "<tr><td colspan=10 class='mut'>Trend verisi yok</td></tr>"
    tt = "".join(f"<tr><td>{e(x['varlik_adi'])}</td><td>{e(MOD_AD.get(x['model'], x['model']))}</td><td>{"Geliştirme (2022 öncesi)" if x["donem"] == "gelistirme" else "SAKLI (2022+)"}</td><td>{x['islem']}</td>"
                 f"<td class='{_zayif(x['isabet'])}'>{_yz(x['isabet'])}</td><td>{_bos(x['ort_net'])}</td><td>{_bos(x['toplam_net'])}</td><td>{_bos(x['al_tut_ort'])}</td></tr>"
                 for x in r.get("teknik_test", [])) or "<tr><td colspan=8 class='mut'>Karşılaştırma henüz yapılmadı</td></tr>"
    il = "".join(f"<tr><td>{e(i['iliski'])}</td><td>{e(i.get('durum'))}</td><td>{_bos(i.get('korelasyon_onceki_yil'))}</td>"
                 f"<td>{_bos(i.get('korelasyon_120g'))}</td><td>{_bos(i.get('en_guclu_gecikme_gun'))}</td><td>{e(i.get('yorum', ''))}</td></tr>"
                 for i in r.get("iliskiler", []))
    sd = "".join(f"<tr><td>{e(k)}</td>" + "".join(f"<td><span class='mut'>{e(t)}</span><br>{e(v)}</td>" for t, v in d.items()) + "</tr>"
                 for k, d in r.get("son_degerler", {}).items())
    tes = "".join(f"<li>Değişken {e(k)}: {e(v)}</li>" for k, v in r.get("veri_tespitleri", {}).items())
    sg = "".join(f"<tr class='{'kes' if d['kesinti'] else ''}'><td>{d['no']}</td><td>{e(d['degisken'])}</td><td>{e(d['kaynak'])}</td>"
                 f"<td>{e(d['son_veri'] or '—')}</td><td>{e(d['cekim_durumu'])}</td><td>{'KESİNTİ' if d['kesinti'] else 'güncel'}</td></tr>"
                 for d in sorted(saglik, key=lambda d: (not d["kesinti"], d["no"])))
    sayim = Counter(v["durum"] for v in degiskenler())
    katalog = "".join(f"<tr><td>{e(DURUM_AD.get(k, k))}</td><td>{n}</td></tr>" for k, n in sayim.most_common())

    sayfa = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Türkiye Ekonomi Takip Paneli</title><style>
:root{{--bg:#f6f7f9;--kart:#fff;--fg:#14181f;--mut:#6a7280;--ln:#e3e6eb;--ana:#1f3a5f;--poz:#2f8f5b;--neg:#c2413b;
--iyi:#2f8f5b;--izle:#b7791f;--risk:#c2413b;--zemin:#eef1f5}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0f1216;--kart:#171b21;--fg:#e8eaee;--mut:#8d95a3;--ln:#262c35;--ana:#8fb3e0;--zemin:#1f252e}}}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:14px/1.5 -apple-system,"Segoe UI",Roboto,sans-serif}}
.sayfa{{max-width:1180px;margin:auto;padding:24px 16px 48px}}
header{{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;border-bottom:2px solid var(--ana);padding-bottom:12px}}
h1{{margin:0;font-size:22px;color:var(--ana);letter-spacing:-.2px}}header p{{margin:4px 0 0;color:var(--mut);font-size:13px}}
.rozet{{background:var(--zemin);border-radius:6px;padding:6px 10px;font-size:12px;color:var(--mut)}}
h2{{font-size:15px;margin:32px 0 12px;color:var(--ana);text-transform:uppercase;letter-spacing:.6px}}
.izgara{{display:grid;gap:12px}}.k4{{grid-template-columns:repeat(auto-fit,minmax(220px,1fr))}}.k2{{grid-template-columns:repeat(auto-fit,minmax(340px,1fr))}}
.kart,.kpi{{background:var(--kart);border:1px solid var(--ln);border-radius:10px;padding:14px 16px}}
.kl{{color:var(--mut);font-size:12px;text-transform:uppercase;letter-spacing:.5px}}.kv{{font-size:19px;font-weight:650;margin:4px 0 2px}}.ks{{color:var(--mut);font-size:12px}}
.varlik h3{{margin:0 0 8px;font-size:15px}}.varlik{{min-width:0}}
details.uf{{border-top:1px solid var(--ln)}}details.uf summary{{list-style:none;cursor:pointer;display:grid;grid-template-columns:96px 130px minmax(0,1fr) 180px 52px;align-items:center;gap:10px;padding:9px 0}}
details.uf summary::-webkit-details-marker{{display:none}}.ufa{{color:var(--mut);font-size:12px}}.yon{{font-size:13px}}.sk{{text-align:right;font-variant-numeric:tabular-nums}}
details.uf[open] summary{{border-bottom:1px dashed var(--ln)}}
.et{{display:inline-block;border:1px solid var(--c);color:var(--c);border-radius:999px;padding:1px 9px;font-size:12px;font-weight:600;white-space:nowrap;text-align:center}}
.cb{{position:relative;height:8px;background:var(--zemin);border-radius:4px}}.cb span{{position:absolute;top:0;height:8px;border-radius:4px}}
.cb i{{position:absolute;left:50%;top:-3px;height:14px;border-left:1px solid var(--mut)}}
ul.deg{{padding-left:18px;margin:10px 0}}ul.deg ul{{padding-left:16px}}dl{{display:grid;grid-template-columns:130px 1fr;gap:4px 12px;margin:8px 0 12px;font-size:13px}}
dt{{color:var(--mut)}}dd{{margin:0}}
.rj{{display:grid;grid-template-columns:210px 1fr 44px;gap:10px;align-items:center;margin:7px 0}}
.pb{{background:var(--zemin);height:10px;border-radius:5px}}.pb span{{display:block;height:10px;background:var(--ana);border-radius:5px}}
.fk{{display:grid;grid-template-columns:200px 1fr 52px 52px;gap:10px;align-items:center;margin:6px 0}}.fv{{text-align:right;font-variant-numeric:tabular-nums}}.fu{{font-size:12px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{text-align:left;padding:7px 8px;border-bottom:1px solid var(--ln);vertical-align:top}}
th{{color:var(--mut);font-weight:600;font-size:12px}}td.zayif{{color:var(--neg)}}tr.kes td{{color:var(--neg)}}
.not{{background:var(--zemin);border-left:3px solid var(--ana);border-radius:6px;padding:10px 12px;color:var(--mut);font-size:13px;margin:10px 0}}
details.bolum{{background:var(--kart);border:1px solid var(--ln);border-radius:10px;margin:10px 0}}details.bolum>summary{{cursor:pointer;padding:12px 16px;font-weight:600}}
details.bolum>div{{padding:0 16px 14px;overflow-x:auto}}.mut{{color:var(--mut)}}ul{{margin:0;padding-left:18px}}li{{margin:3px 0}}
footer{{margin-top:36px;color:var(--mut);font-size:12px;border-top:1px solid var(--ln);padding-top:12px}}
@media (max-width:640px){{details.uf summary{{grid-template-columns:1fr auto;}}details.uf summary .cb,details.uf summary .ufa{{display:none}}
.rj,.fk{{grid-template-columns:1fr 60px}}.rj .pb,.fk .cb,.fk .fu{{display:none}}dl{{grid-template-columns:1fr}}}}
</style></head><body><div class="sayfa">
<header><div><h1>Türkiye Ekonomi Takip Paneli</h1>
<p>Rapor {e(r.get('zaman'))} (TSİ) · {'Haftalık' if r.get('mod') == 'haftalik' else 'Günlük'} çalışma · piyasa verileri günlük kapanış, makro veriler yayın tarihinden itibaren</p></div>
<div class="rozet">Gözlem dönemi · model kalibre edilmedi · sistem işlem yapmaz</div></header>

<div class="izgara k4" style="margin-top:18px">{kpi}</div>

<h2>Varlıklar</h2>
<div class="not">Her satır bir ufuk içindir. Ayrıntı için satıra tıklayın. Çubuk, skorun yönünü ve gücünü gösterir (sağ: yükseliş/olumlu, sol: düşüş).
Hedef ve isabet yalnızca geçmişte en az 30 benzer örnek varsa verilir.</div>
<div class="izgara">{_varlik_kartlari(sinyaller)}</div>

<div class="izgara k2">
<div><h2>Piyasa rejimi</h2><div class="kart">{rejim}
<p class="mut" style="margin:10px 0 0;font-size:12px">Yüzdeler kural tabanlı modelin normalleştirilmiş skorudur, gerçek olasılık değildir. Gözlem döneminden sonra geçmiş verilere göre kalibre edilecek.</p></div></div>
<div><h2>12 faktör</h2><div class="kart">{fak}
<p class="mut" style="margin:10px 0 0;font-size:12px">Değerler son 3 yıla göre z-skorudur: 0 normal, ±2 olağan dışı.</p></div></div>
</div>

<div class="izgara k2">
<div><h2>Erken uyarılar</h2><div class="kart"><ul>{uy}</ul></div></div>
<div><h2>Olağan dışı hareketler</h2><div class="kart"><ul>{an}</ul></div></div>
</div>

<h2>Geçmiş test</h2>
<div class="not">2002'den bugüne yürüyen pencere testi. Sinyal ertesi iş günü uygulanmış, işlem maliyeti düşülmüş, TL mevduatta gerçek mevduat faizi ve stopaj kullanılmıştır.
Kırmızı isabet oranları %50'nin altındadır: o sinyal türü henüz yazı turadan iyi değildir.</div>
<div class="kart" style="overflow-x:auto"><table><tr><th>Varlık</th><th>Ufuk</th><th>Gün</th><th>Güçlü+ sinyal</th><th>İsabet</th><th>Ort. net %</th>
<th>Risk uyarısı</th><th>Risk isabeti</th><th>Büyük hareket</th><th>Kaçırma</th></tr>{bt}</table></div>

<h2>Trend ve birleşik sinyal</h2>
<div class="not">Trend skoru dört basit kuralın ortalamasıdır: 12 ay ve 3 ay getirisi, 200 günlük ortalamaya göre konum, 55 günlük kırılım. +1 tam yukarı, −1 tam aşağı.
Birleşik sinyal trendi izler, ancak makro model ters yönde güçlüyse sinyal verilmez. Stop, 2 × ortalama günlük hareket kadar uzaktadır. İzleme amaçlıdır, işlem önerisi değildir.</div>
<div class="kart" style="overflow-x:auto"><table><tr><th>Varlık</th><th>Trend</th><th>12 ay</th><th>3 ay</th><th>200g ort.</th><th>Kırılım</th><th>Makro</th><th>Uyum</th><th>Birleşik</th><th>Stop</th></tr>{tk}</table></div>

<h2>Üçlü karşılaştırma (20 iş günü ufuk)</h2>
<div class="not">Aynı kurallarla üç model: sadece makro, sadece trend, ikisinin birleşimi. Getiriler TL mevduata göre fazla getiridir (net mevduat faizi düşülmüş); ertesi gün uygulama ve işlem maliyeti dahildir. Şu an yalnızca geliştirme dönemi (2022 öncesi) gösterilir;
2022 sonrası saklı tutulur ve Ocak kalibrasyonundan sonra tek sefer açılacaktır. "Al-tut" sütunu aynı günlerde varlığı sadece tutmanın mevduata göre ortalama fazla getirisidir.</div>
<div class="kart" style="overflow-x:auto"><table><tr><th>Varlık</th><th>Model</th><th>Dönem</th><th>İşlem</th><th>İsabet</th><th>Ort. net %</th><th>Toplam net %</th><th>Al-tut ort. %</th></tr>{tt}</table></div>

<h2>Ayrıntılar</h2>
<details class="bolum"><summary>Ana serilerin son değerleri (kaynakla karşılaştırma için)</summary><div><table>{sd}</table>
{f"<p class='mut'>Otomatik veri tespitleri:</p><ul>{tes}</ul>" if tes else ""}</div></details>
<details class="bolum"><summary>Değişkenler arası ilişkiler</summary><div><table><tr><th>İlişki</th><th>Durum</th><th>Önceki yıl</th><th>Son 120 gün</th><th>Gecikme (gün)</th><th>Yorum</th></tr>{il}</table></div></details>
<details class="bolum"><summary>Veri sağlığı ({len(saglik) - len(kes)}/{len(saglik)} güncel)</summary><div><table><tr><th>No</th><th>Değişken</th><th>Kaynak</th><th>Son veri</th><th>Son çekim</th><th>Durum</th></tr>{sg}</table></div></details>
<details class="bolum"><summary>500 değişkenlik kataloğun durumu</summary><div><table><tr><th>Durum</th><th>Sayı</th></tr>{katalog}</table></div></details>

<footer>Otomatik analizdir, yatırım tavsiyesi değildir. Sistem hiçbir alım-satım işlemi yapmaz. Öznel güven bir olasılık değildir; tarihsel isabet ancak yeterli örnek olduğunda gösterilir.</footer>
</div></body></html>"""
    yol = RAPOR / "panel.html"
    yol.write_text(sayfa, encoding="utf-8")
    return yol

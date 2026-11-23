"""Kendi kendine yeten HTML kontrol paneli (rapor/panel.html). İnternet bağlantısı gerektirmez."""
import html
from collections import Counter
from .analiz import FAKTORLER, REJIMLER
from .ayarlar import degiskenler
from . import RAPOR

RENK = {"ÇOK GÜÇLÜ FIRSAT": "#1f7a3a", "GÜÇLÜ FIRSAT": "#2e9e52", "İZLEME": "#b58900", "RİSK UYARISI": "#c0392b", "SİNYAL YOK": "#888"}
DURUM_AD = {"aktif": "Aktif (otomatik)", "aktif-kod-kesfi": "Aktif, EVDS kodu keşfedilecek", "turetilmis": "Türetilmiş (hesaplanıyor)",
            "pasif-planli": "Ücretsiz kaynak var, bağlantı sonraki aşamada", "pasif-nitel": "Nitel, haber puanlaması sonraki aşamada",
            "pasif-ucretli": "Sadece ücretli kaynak (kapalı)", "pasif-kazima": "Kazıma, hukuki kontrol bekliyor",
            "pasif-turetilmis": "Türetilecek, sonraki aşamada", "pasif-api-yok": "Resmi kaynak, API yok", "pasif-tahmin": "Sadece tahmin/vekil"}


def e(x):
    return html.escape(str(x))


def _bar(v, olcek=2.0):
    if v is None:
        return ""
    w = min(abs(v) / olcek, 1) * 50
    sol = 50 if v >= 0 else 50 - w
    renk = "#2e9e52" if v >= 0 else "#c0392b"
    return f'<div class="bar"><span style="left:{sol}%;width:{w}%;background:{renk}"></span><i></i></div>'


def uret(r):
    RAPOR.mkdir(exist_ok=True)
    reg = "".join(f'<div class="rj"><b>{e(REJIMLER[k])}</b><div class="pb"><span style="width:{v*100:.0f}%"></span></div>%{v*100:.0f}</div>'
                  for k, v in r["rejim_olasilik"].items())
    fak = "".join(f"<tr><td>{k}</td><td>{e(FAKTORLER[k])}</td><td>{'' if v is None else f'{v:+.2f}'}</td><td>{_bar(v)}</td><td>{r['faktor_uye'].get(k,0)}</td></tr>"
                  for k, v in r["faktorler"].items())
    sig = ""
    for s in r["sinyaller"]:
        detay = "".join(f"<li>{e(d['faktor_adi'])} ({d['katki']:+.2f}): " +
                        ", ".join(f"{e(o['degisken'])} = {o['deger']} <small>[{e(o['veri_tarihi'])}, {e(o['kaynak'])}, z {o['z']:+.2f}]</small>" for o in d["ornekler"]) + "</li>"
                        for d in s["degiskenler"])
        sig += (f"<tr><td>{e(s['varlik_adi'])}</td><td>{e(s['ufuk_aciklama'])}</td>"
                f"<td><span class='tag' style='background:{RENK[s['sinif']]}'>{e(s['sinif'])}</span></td><td>{s['skor']:+.2f}</td>"
                f"<td><details><summary>{e(s['yon'])}</summary><ul>{detay}</ul><p><b>Neden:</b> {e(s['neden'])}</p>"
                f"<p><b>Hedef:</b> {e(s['hedef'])}<br><b>Geçersizlik:</b> {e(s['gecersizlik'])}<br><b>Risk/getiri:</b> {e(s['risk_getiri'])}<br>"
                f"<b>Tarihsel olasılık:</b> {e(s['tarihsel_olasilik'])}<br><b>Öznel güven:</b> {e(s['oznel_guven'])}<br>"
                f"<b>Geçersiz kılabilecekler:</b> {e('; '.join(s['gecersiz_kilar']))}<br><b>Fiyatlama:</b> {e(s.get('fiyatlama',''))}<br><b>Veri tazeliği:</b> {e(s['veri_tazeligi'])}</p></details></td></tr>")
    uy = "".join(f"<li><b>[{e(u['durum'])}]</b> {e(u['baslik'])}: {e(u['aciklama'])}</li>" for u in r["uyarilar"]) or "<li>Uyarı yok</li>"
    an = "".join(f"<li>{e(a['degisken'])} (no {a['no']}, katman {a['katman']}): z {a['z']:+.2f} {e(a['tetik'])}</li>" for a in r["anomaliler"]) or "<li>Olağan dışı hareket yok</li>"
    il = "".join(f"<tr><td>{e(i['iliski'])}</td><td>{e(i.get('durum'))}</td><td>{i.get('korelasyon_onceki_yil','')}</td><td>{i.get('korelasyon_120g','')}</td>"
                 f"<td>{i.get('en_guclu_gecikme_gun','')}</td><td>{e(i.get('yorum',''))}</td></tr>" for i in r["iliskiler"])
    sg = "".join(f"<tr class='{'kes' if d['kesinti'] else ''}'><td>{d['no']}</td><td>{e(d['degisken'])}</td><td>{e(d['kaynak'])}</td>"
                 f"<td>{e(d['son_veri'] or '—')}</td><td>{e(d['cekim_durumu'])}</td><td>{'KESİNTİ' if d['kesinti'] else 'güncel'}</td></tr>" for d in r["saglik"])
    def _yz(x):
        return "" if x is None else f"%{x*100:.0f}"
    def _bos(x):
        return "" if x is None else x
    bt = "".join(f"<tr><td>{e(b['varlik'])}</td><td>{e(b['ufuk'])}</td><td>{b['toplam_gun']}</td><td>{b['guclu_ve_ustu']}</td>"
                 f"<td>{_yz(b['isabet_guclu'])}</td><td>{_bos(b['ort_net_guclu'])}</td><td>{b['buyuk_hareket']}</td>"
                 f"<td>{_bos(b['kacirma_orani'])}</td><td>{_bos(b['ort_oncu_sure_gun'])}</td></tr>"
                 for b in r.get("backtest", [])) or "<tr><td colspan=9>Henüz test yapılmadı</td></tr>"
    sayim = Counter(v["durum"] for v in degiskenler())
    kayit = "".join(f"<tr><td>{e(DURUM_AD.get(k,k))}</td><td>{n}</td></tr>" for k, n in sayim.most_common())
    sayfa = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Ekonomi Takip Paneli</title><style>
:root{{--bg:#fff;--fg:#1d1d1f;--mut:#6b6b70;--ln:#e4e4e7;--card:#fafafa}}
@media (prefers-color-scheme:dark){{:root{{--bg:#151517;--fg:#ececee;--mut:#9a9aa0;--ln:#2c2c30;--card:#1c1c1f}}}}
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--fg);margin:0;padding:16px;max-width:1100px;margin:auto;font-size:14px}}
h1{{font-size:20px}}h2{{font-size:16px;margin-top:28px;border-bottom:1px solid var(--ln);padding-bottom:6px}}
table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid var(--ln);padding:6px;text-align:left;vertical-align:top}}
th{{color:var(--mut);font-weight:600}}.tag{{color:#fff;padding:2px 8px;border-radius:10px;font-size:12px;white-space:nowrap}}
.bar{{position:relative;height:10px;background:var(--card);width:160px;border-radius:5px}}.bar span{{position:absolute;top:0;height:10px;border-radius:5px}}
.bar i{{position:absolute;left:50%;top:-2px;height:14px;border-left:1px solid var(--mut)}}
.rj{{display:grid;grid-template-columns:220px 1fr 50px;gap:8px;align-items:center;margin:4px 0}}
.pb{{background:var(--card);height:12px;border-radius:6px}}.pb span{{display:block;height:12px;background:#3b82c4;border-radius:6px}}
.kes td{{color:#c0392b}}small,.mut{{color:var(--mut)}}details summary{{cursor:pointer}}
</style></head><body>
<h1>Türkiye Ekonomisi Takip Paneli</h1>
<p class="mut">Rapor: {e(r['zaman'])} (TSİ) · Mod: {e(r['mod'])} · Veriler gecikmelidir: piyasa fiyatları günlük kapanış, makro veriler açıklandığı tarihten itibaren. Sistem işlem yapmaz; bu sayfa yatırım tavsiyesi değildir.</p>
<h2>Ekonomik rejim</h2>{reg}<p class="mut">Kural tabanlı başlangıç modeli. Gözlem döneminden sonra kalibre edilecek.</p>
<h2>Sinyaller</h2><table><tr><th>Varlık</th><th>Ufuk</th><th>Sınıf</th><th>Skor</th><th>Yön ve ayrıntı</th></tr>{sig}</table>
<h2>Erken uyarılar</h2><ul>{uy}</ul>
<h2>12 faktör (z-skor, + yüksek)</h2><table><tr><th></th><th>Faktör</th><th>Skor</th><th></th><th>Aktif üye</th></tr>{fak}</table>
<h2>Olağan dışı hareketler</h2><ul>{an}</ul>
<h2>Değişkenler arası ilişkiler</h2><table><tr><th>İlişki</th><th>Durum</th><th>Önceki yıl kor.</th><th>Son 120 gün kor.</th><th>Gecikme (gün)</th><th>Yorum</th></tr>{il}</table>
<h2>Geriye dönük test (maliyet düşülmüş)</h2><table><tr><th>Varlık</th><th>Ufuk</th><th>Gün</th><th>Güçlü+ sinyal</th><th>İsabet</th><th>Ort. net %</th><th>Büyük hareket</th><th>Kaçırma</th><th>Öncü süre (gün)</th></tr>{bt}</table>
<h2>500 değişkenin durumu</h2><table><tr><th>Durum</th><th>Sayı</th></tr>{kayit}</table>
<h2>Veri sağlığı (aktif seriler)</h2><table><tr><th>No</th><th>Değişken</th><th>Kaynak</th><th>Son veri</th><th>Son çekim</th><th>Durum</th></tr>{sg}</table>
</body></html>"""
    yol = RAPOR / "panel.html"
    yol.write_text(sayfa, encoding="utf-8")
    return yol

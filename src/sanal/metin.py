"""E-SANAL-1 bildirim ve panel metinleri (saf; ağ yok). Strateji ve deney kurallarına dokunmaz, yalnız biçimlendirir."""
import numpy as np


def para(x, isaret=False):
    """1234.5 → '1.234,50 $' (Türkçe biçim)"""
    if x is None or not np.isfinite(x): return "—"
    s = f"{abs(x):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return (("+" if x >= 0 else "−") if isaret else ("−" if x < 0 else "")) + s + " $"


def yuzde(x, isaret=True):
    if x is None or not np.isfinite(x): return "—"
    return (("+" if x >= 0 else "−") if isaret else ("−" if x < 0 else "")) + "%" + f"{abs(x) * 100:.2f}".replace(".", ",")


def rr(x):
    if x is None or not np.isfinite(x): return "—"
    return ("+" if x >= 0 else "−") + f"{abs(x):.2f}".replace(".", ",") + " R"


def kal(x):
    return "—" if x is None or not np.isfinite(x) else f"{x:.2f}".replace(".", ",") + "×"


def fiyat(x):
    if x is None or not np.isfinite(x): return "—"
    b = 2 if x >= 100 else 4 if x >= 0.01 else 6
    return f"{x:,.{b}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def acilis(p_ad, sembol, yon, giris, nominal, miktar, ozkaynak, toplam_nominal, stop, risk):
    """pozisyon açılış satırı. Kaldıraç: pozisyon nominali / özkaynak (çapraz teminat varsayımı) ve hesap toplamı."""
    kal_f = globals()["kal"]
    kal = nominal / ozkaynak if ozkaynak else np.nan; kal_t = toplam_nominal / ozkaynak if ozkaynak else np.nan
    return (f"🟢 {p_ad} AÇILDI — {sembol} {'LONG' if yon > 0 else 'SHORT'}\n"
            f"   giriş {fiyat(giris)} | büyüklük {para(nominal)} ({miktar:g} {sembol})\n"
            f"   kaldıraç: pozisyon {kal_f(kal)}, hesap toplam {kal_f(kal_t)}\n"
            f"   stop {fiyat(stop)} ({yuzde(-(abs(giris - stop) / giris))}) | riske edilen {para(risk)} ({yuzde(risk / ozkaynak, False)} sermaye)")


def kapanis(p_ad, sembol, yon, giris, cikis, pnl, nominal, ozkaynak_once, R, sure_saat, tip, fon_bekliyor, tahmin):
    ok = "✅" if pnl >= 0 else "🔴"
    ek = []
    if tahmin: ek.append("çıkış maliyeti tahmini")
    if fon_bekliyor: ek.append("fonlama bekleniyor, sonra eklenecek")
    return (f"{ok} {p_ad} KAPANDI — {sembol} {'LONG' if yon > 0 else 'SHORT'} ({'boşluk' if tip == 'bosluk' else 'stop' if tip == 'stop' else tip})\n"
            f"   {fiyat(giris)} → {fiyat(cikis)} | süre {sure_saat:.0f} s\n"
            f"   net {para(pnl, True)} | pozisyona göre {yuzde(pnl / nominal)} | sermayeye göre {yuzde(pnl / ozkaynak_once)} | {rr(R)}"
            + (f"\n   ({'; '.join(ek)})" if ek else ""))


def portfoy_ozet(ad, aciklama, D, durum, A, fiyatlar, simdi, baslangic=1000.0):
    """Günlük/panel özeti için sözlük. D: defter, A: anlık görüntüler, fiyatlar: {sembol: güncel fiyat}"""
    import pandas as pd
    D = D if len(D) and "durum" in D else pd.DataFrame(columns=["durum"])
    acik = D[D.durum == "acik"]; K = D[D.durum == "kapandi"]
    cuz = float(durum.get("cuzdan", baslangic)); poz = []; eksik = 0; top_nom = 0.0
    for r in acik.itertuples():
        p = fiyatlar.get(r.sembol, np.nan)
        u = float(r.nominal) * int(r.yon) * (p / float(r.giris) - 1) if np.isfinite(p) else np.nan
        if not np.isfinite(u): eksik += 1
        top_nom += float(r.nominal)
        poz.append(dict(sembol=r.sembol, yon=int(r.yon), giris=float(r.giris), fiyat=p, stop=float(r.stop), nominal=float(r.nominal), u=u,
                        u_yuzde=u / float(r.nominal) if np.isfinite(u) else np.nan, saat=(simdi - float(r.giris_ts)) / 3600))
    mtm = cuz + sum(x["u"] for x in poz) if eksik == 0 else (float(A.mtm.dropna().iloc[-1]) if len(A) and A.mtm.notna().any() else np.nan)
    dun = np.nan
    if len(A) and "mtm" in A:
        g = A[(A.ts <= simdi - 86400) & A.mtm.notna()]
        dun = float(g.mtm.iloc[-1]) if len(g) else baslangic
    else:
        dun = baslangic
    seri = list(A.mtm.dropna()) + ([mtm] if np.isfinite(mtm) else []) if len(A) and "mtm" in A else ([mtm] if np.isfinite(mtm) else [])
    dd = float(np.min(np.array(seri) / np.maximum.accumulate(np.array(seri)) - 1)) if len(seri) else np.nan
    R = K.R.astype(float) if len(K) and "R" in K else pd.Series(dtype=float)
    pnl = K.pnl.astype(float) if len(K) and "pnl" in K else pd.Series(dtype=float)
    son24_ac = int(((D.durum.isin(["acik", "kapandi"])) & (D.get("giris_ts", pd.Series(dtype=float)).astype(float) >= simdi - 86400)).sum()) if "giris_ts" in D else 0
    son24_kap = int((K.get("cikis_ts", pd.Series(dtype=float)).astype(float) >= simdi - 86400).sum()) if len(K) else 0
    return dict(ad=ad, aciklama=aciklama, mtm=mtm, cuzdan=cuz, gunluk=mtm - dun if np.isfinite(mtm) else np.nan, gunluk_yuzde=(mtm / dun - 1) if np.isfinite(mtm) and dun else np.nan,
                toplam=mtm - baslangic if np.isfinite(mtm) else np.nan, toplam_yuzde=mtm / baslangic - 1 if np.isfinite(mtm) else np.nan,
                acik=poz, kaldirac=top_nom / mtm if np.isfinite(mtm) and mtm > 0 else np.nan, fiyat_eksik=eksik,
                kapanan=len(K), isabet=float((pnl > 0).mean()) if len(pnl) else np.nan, ort_R=float(R.mean()) if len(R) else np.nan,
                net_toplam=float(pnl.sum()) if len(pnl) else 0.0, maliyet=float(K.maliyet_usd.sum()) if len(K) and "maliyet_usd" in K else 0.0,
                en_iyi=float(pnl.max()) if len(pnl) else np.nan, en_kotu=float(pnl.min()) if len(pnl) else np.nan, dd=dd,
                son24_acilan=son24_ac, son24_kapanan=son24_kap, durduruldu=bool(durum.get("durduruldu", False)),
                raporlanan=list(durum.get("raporlanan", [])), bekleyen=sorted(int(k) for k in durum.get("bekleyen", {})))


def gunluk_metin(ozetler, tarih_str):
    s = [f"📊 SANAL PORTFÖY GÜNLÜK ÖZET — {tarih_str} (gerçek işlem değildir)"]
    for o in ozetler:
        s.append(f"\n▪️ {o['ad']} — {o['aciklama']}{' — ⛔ DURDURULDU' if o['durduruldu'] else ''}")
        s.append(f"   Sermaye: {para(o['mtm'])} | Bugün: {para(o['gunluk'], True)} ({yuzde(o['gunluk_yuzde'])}) | Toplam: {para(o['toplam'], True)} ({yuzde(o['toplam_yuzde'])})")
        s.append(f"   Açık pozisyon: {len(o['acik'])}, hesap kaldıracı {kal(o['kaldirac'])}")
        for x in o["acik"]:
            s.append(f"     • {x['sembol']} {'L' if x['yon'] > 0 else 'S'} {fiyat(x['giris'])} → {fiyat(x['fiyat'])} | {para(x['u'], True)} ({yuzde(x['u_yuzde'])}) | stop {fiyat(x['stop'])}")
        if o["kapanan"]:
            s.append(f"   İşlemler: {o['kapanan']} kapandı | isabet {yuzde(o['isabet'], False)} | ort {rr(o['ort_R'])} | net {para(o['net_toplam'], True)} | maliyet {para(o['maliyet'])}")
            s.append(f"   En iyi {para(o['en_iyi'], True)}, en kötü {para(o['en_kotu'], True)} | en derin düşüş {yuzde(o['dd'])} | son 24 s: {o['son24_acilan']} açıldı, {o['son24_kapanan']} kapandı")
        else:
            s.append(f"   Henüz kapanan işlem yok | son 24 s: {o['son24_acilan']} açıldı")
        if o["fiyat_eksik"]: s.append(f"   ({o['fiyat_eksik']} pozisyonun güncel fiyatı alınamadı; sermaye son kayıttan)")
    p1 = ozetler[0]; hedef = next((e for e in (30, 100, 300) if p1["kapanan"] < e), None)
    s.append(f"\nDeğerlendirme: P1 {p1['kapanan']} kapanan işlem" + (f"; sonraki eşik {hedef}" if hedef else "") +
             (f"; veri bekleyen eşik {p1['bekleyen']}" if p1["bekleyen"] else "") + ". Pilot kararı 100 işlemde, ön kayıtlı kurala göre.")
    return "\n".join(s)

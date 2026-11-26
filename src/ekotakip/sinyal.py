"""Fırsat ve sinyal motoru.

Varlık skoru = rejim olasılıklarıyla karıştırılmış, faktör ağırlıklarının toplamı:
    S_j = Σ_r P(R_r) Σ_k w_jk(R_r) F_k   (ağırlık vektörünün uzunluğuna bölünerek ölçeklenir)
Ağırlıklar ilk aşamada önceden belirlenmiştir (geçmişe uydurulmamıştır, böylece aşırı uyum riski yoktur).
Gözlem döneminden sonra yürüyen pencere testine göre kalibre edilecektir."""
import numpy as np, pandas as pd
from .ayarlar import ayarlar
from .analiz import FAKTORLER, REJIMLER

VARLIK_ADI = {"usdtry": "USD/TRY", "gramaltin": "Gram altın", "xu100": "BIST 100", "xbank": "BIST Banka",
              "tlmevduat": "TL mevduat (carry)"}
# pozitif skor anlamı
YON = {"usdtry": ("USD/TRY yükselir (TL değer kaybeder)", "USD/TRY geriler (TL güçlenir)"),
       "gramaltin": ("Gram altın yükselir", "Gram altın geriler"),
       "xu100": ("BIST 100 yükselir", "BIST 100 geriler"),
       "xbank": ("Banka endeksi yükselir", "Banka endeksi geriler"),
       "tlmevduat": ("TL'de kalmak döviz/altına göre avantajlı", "Döviz/altın, TL mevduata göre avantajlı")}

W = {
 "usdtry":   {"F1": -.6, "F2": .8, "F3": .4, "F4": -.8, "F5": .4, "F6": -.6, "F7": -.8, "F8": .5, "F9": .4, "F10": .7, "F11": .2, "F12": .3},
 "gramaltin":{"F1": .5, "F2": .6, "F3": .3, "F4": -.4, "F5": .3, "F6": -.3, "F7": -.4, "F8": .3, "F10": .5, "F12": .2},
 "xu100":    {"F1": .5, "F2": -.8, "F4": -.5, "F5": .2, "F6": .3, "F7": .8, "F10": -.7, "F11": .4, "F12": -.3},
 "xbank":    {"F1": .4, "F2": -.8, "F4": -.7, "F6": .3, "F7": .9, "F10": -.8, "F11": .3, "F12": -.3},
 "tlmevduat":{"F2": -.5, "F4": .9, "F6": .4, "F7": .5, "F8": -.4, "F9": -.3, "F10": -.5, "F12": -.3},
}
# rejime göre çarpanlar
CARPAN = {"R1": {"F4": 1.3}, "R2": {"F8": 1.3, "F9": 1.3, "F4": 1.3},
          "R3": {"F2": 1.5, "F10": 1.5, "F7": 1.5}, "R4": {"F7": 1.2, "F2": 1.2}}
FIYAT = {"usdtry": "a_usdtry", "gramaltin": "a_gramaltin", "xu100": "a_xu100", "xbank": "a_xbank"}

NEDEN = {
 "F2": "küresel risk iştahındaki değişim sıcak parayı doğrudan etkiliyor",
 "F7": "yabancı ve yerleşiklerin para akışı kuru ve hisseleri en hızlı etkileyen kanal",
 "F4": "reel faiz TL tutmanın getirisini belirliyor",
 "F6": "rezerv ve dış denge kuru savunma kapasitesini gösteriyor",
 "F10": "siyasi risk risk primini yükseltiyor",
 "F8": "reel kurdaki birikim düzeltme baskısı yaratıyor",
 "F1": "küresel dolar likiditesi gelişmekte olan ülke varlıklarını taşıyor",
 "F3": "emtia ve enerji fiyatı enflasyon ve cari açık üzerinden etkiliyor",
 "F5": "enflasyon dinamiği faiz politikasının yönünü belirliyor",
 "F9": "seçim ve mali gevşeme döngüsü baskıyı biriktiriyor",
 "F11": "kredi ve iç talep döviz talebini etkiliyor",
 "F12": "oynaklık rejimi pozisyon riskini değiştiriyor",
}


def skorla(F, R, yumusat=1):
    Fs = F.rolling(yumusat, min_periods=1).mean() if yumusat > 1 else F
    Fs = Fs.fillna(0)
    out, katki = {}, {}
    for v, w in W.items():
        top = pd.Series(0.0, index=F.index); kat = {k: pd.Series(0.0, index=F.index) for k in w}
        for r in REJIMLER:
            for k, wk in w.items():
                if k not in Fs:
                    continue
                c = wk * CARPAN.get(r, {}).get(k, 1.0) * Fs[k] * R[r]
                top += c; kat[k] += c
        # Skor, kendi geçmiş dağılımına göre standartlaştırılır (sadece geçmiş pencere):
        # böylece "güçlü" sinyal, olağan dışı bir faktör birleşimi anlamına gelir.
        ort = top.rolling(756, min_periods=120).mean().shift(1)
        ss = top.rolling(756, min_periods=120).std().shift(1).replace(0, np.nan)
        out[v] = (top - ort) / ss
        katki[v] = pd.DataFrame(kat).div(ss, axis=0)
    return pd.DataFrame(out), katki


def siniflandir(skor, katki_satir, a, fsayi_satir=None):
    s = a["sinyal"]
    if pd.isna(skor):
        return "SİNYAL YOK", 0
    yon = np.sign(skor)
    uyumlu = sum(1 for k, c in katki_satir.items() if pd.notna(c) and np.sign(c) == yon and abs(c) > 0.1)
    if abs(skor) >= s["cok_guclu"]["skor"] and uyumlu >= s["cok_guclu"]["min_faktor"]:
        return "ÇOK GÜÇLÜ FIRSAT", uyumlu
    if abs(skor) >= s["guclu"]["skor"] and uyumlu >= s["guclu"]["min_faktor"]:
        return "GÜÇLÜ FIRSAT", uyumlu
    if abs(skor) >= s["izleme"]["skor"] and uyumlu >= s["izleme"]["min_faktor"]:
        return "İZLEME", uyumlu
    return "SİNYAL YOK", uyumlu


def nihai_sinif(v, skor, katki_satir, r3, a):
    """Canlı sinyal ve geçmiş test için TEK ortak kural: temel sınıf + stres rejiminde risk uyarısı."""
    sinif, uyumlu = siniflandir(skor, katki_satir, a)
    if pd.notna(skor) and pd.notna(r3) and r3 >= a["sinyal"]["risk_uyarisi_r3_olasilik"]:
        if (v == "usdtry" and skor > 0) or (v not in ("usdtry", "tlmevduat") and skor < 0):
            sinif = "RİSK UYARISI"
    return sinif, uyumlu


def _deger_ozeti(sonuc, faktor, n=3):
    """Bir faktörü oluşturan en uç z-skorlu değişkenler ve güncel ham değerleri."""
    Z = sonuc["Z"]; meta = sonuc["meta"]; ham = sonuc["ham"]; P = sonuc["P"]
    uyeler = [k for k, v in meta.items() if v["faktor"] == faktor and k in Z]
    son = Z[uyeler].iloc[-1].dropna() if uyeler else pd.Series(dtype=float)
    out = []
    for k in son.abs().sort_values(ascending=False).index[:n]:
        h = ham.get(k)
        out.append({"no": int(k), "degisken": meta[k]["degisken"], "z": round(float(son[k]), 2),
                    "deger": round(float(h.iloc[-1]), 4) if h is not None and len(h) else round(float(P[k].iloc[-1]), 4),
                    "veri_tarihi": str(h.index[-1].date()) if h is not None and len(h) else "türetilmiş",
                    "kaynak": meta[k]["konektor"] or "türetilmiş"})
    return out


def sinyaller(sonuc, istatistik=None, simdi=None):
    """Son gün için her varlık ve ufukta 12 alanlı sinyal kayıtları üretir."""
    a = ayarlar(); F = sonuc["F"]; R = sonuc["R"]
    simdi = simdi or pd.Timestamp.now(tz="Europe/Istanbul").strftime("%Y-%m-%d %H:%M")
    rejim = R.iloc[-1].idxmax(); rejim_p = R.iloc[-1]
    liste = []
    for ufuk, yum in (("gunluk", 1), ("haftalik", 5)):
        S, K = skorla(F, R, yumusat=yum)
        for v in W:
            sk = float(S[v].iloc[-1]) if pd.notna(S[v].iloc[-1]) else 0.0; kat = K[v].iloc[-1].fillna(0).to_dict()
            sinif, uyumlu = nihai_sinif(v, sk, kat, rejim_p["R3"], a)
            yon = YON[v][0] if sk > 0 else YON[v][1]
            ayrisma = _ayrisma(sonuc, v, sk)
            ana = sorted(kat.items(), key=lambda x: -abs(x[1]))[:3]
            ana = [(k, c) for k, c in ana if pd.notna(c) and abs(c) > 0.1]
            ist = (istatistik or {}).get(f"{v}|{ufuk}|{sinif}")
            yeterli = ist and ist.get("n", 0) >= a["sinyal"]["min_backtest_ornek"]
            if yeterli:
                hedef = f"%{ist['medyan_getiri']:+.2f} (geçmiş medyan, {a['ufuklar'][ufuk]['ileri_gun']} iş günü)"
                gecersiz = f"%{-ist['sigma']:+.2f} ters hareket (1 standart sapma)"
                rr = f"{abs(ist['medyan_getiri']) / ist['sigma']:.2f}" if ist["sigma"] else "Yetersiz veri"
                olasilik = f"%{ist['isabet']*100:.0f} isabet ({ist['n']} geçmiş örnek, maliyet düşülmüş)"
            else:
                hedef = gecersiz = rr = "Yetersiz veri: hedef üretilmedi"
                olasilik = f"Yetersiz veri ({ist['n'] if ist else 0} geçmiş örnek)"
            tazelik = _tazelik(sonuc)
            oznel = min(100, int(20 * uyumlu + 10 * min(abs(sk), 3)) - (20 if tazelik < 0.7 else 0))
            liste.append({
                "zaman": simdi, "varlik": v, "varlik_adi": VARLIK_ADI[v], "ufuk": ufuk,
                "ufuk_aciklama": a["ufuklar"][ufuk]["aciklama"], "sinif": sinif, "skor": round(sk, 2), "yon": yon,
                "rejim": rejim, "rejim_adi": REJIMLER[rejim], "rejim_olasilik": {k: round(float(x), 2) for k, x in rejim_p.items()},
                "degiskenler": [{"faktor": k, "faktor_adi": FAKTORLER[k], "katki": round(float(c), 2),
                                 "ornekler": _deger_ozeti(sonuc, k)} for k, c in ana],
                "neden": "; ".join(f"{FAKTORLER[k]}: {NEDEN[k]}" for k, _ in ana) or "Belirgin faktör yok",
                "hedef": hedef, "gecersizlik": gecersiz, "risk_getiri": rr,
                "tarihsel_olasilik": olasilik,
                "gecmis_isabet": round(float(ist["isabet"]), 2) if yeterli else None,
                "oznel_guven": f"{max(oznel, 0)}/100 (model içi uyum; olasılık değildir)",
                "gecersiz_kilar": [f"{FAKTORLER[k]} ters yöne dönerse" for k, _ in ana] + ["Rejim olasılığının değişmesi"],
                "veri_tazeligi": f"%{tazelik*100:.0f} değişken güncel",
                "fiyatlama": ayrisma,
            })
    return liste


def _tazelik(sonuc):
    """Analize giren değişkenlerden kaçının ham verisi beklenen sıklıkta güncel."""
    lim = {"Sn": 5, "G": 6, "H": 15, "A": 75, "Ç": 130, "Y": 400, "O": 9999}
    bugun = pd.Timestamp.today().normalize(); tamam = toplam = 0
    for k, h in sonuc["ham"].items():
        toplam += 1
        if len(h) and (bugun - h.index[-1]).days <= lim.get(sonuc["meta"][k]["siklik"], 30):
            tamam += 1
    return tamam / toplam if toplam else 0


def _ayrisma(sonuc, v, sk):
    """Temel skor ile fiyatın son 20 günlük hareketi ters yöndeyse, gelişme henüz fiyatlanmamış olabilir."""
    f = sonuc["fiyat"].get(FIYAT.get(v, ""))
    if f is None or len(f.dropna()) < 300 or abs(sk) < 1.0:
        return "Değerlendirilmedi"
    m = f.pct_change(20, fill_method=None)
    mz = (m.iloc[-1] - m.iloc[-756:].mean()) / (m.iloc[-756:].std() or 1)
    if np.sign(mz) != np.sign(sk) and abs(mz) > 0.5:
        return f"Fiyat ters yönde hareket etmiş (20 günlük momentum z {mz:+.2f}): gelişme henüz fiyatlanmamış olabilir"
    if np.sign(mz) == np.sign(sk) and abs(mz) > 1.5:
        return f"Fiyat aynı yönde güçlü hareket etmiş (z {mz:+.2f}): büyük kısmı fiyatlanmış olabilir"
    return f"Fiyat ve temel skor uyumlu (momentum z {mz:+.2f})"

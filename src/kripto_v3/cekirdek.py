"""Kripto uyarı v3 — saf hesap fonksiyonları (5 Aralık 2026; GPT kod incelemesi maddeleri 1, 2, 5, 7).
Ağ yok; tests/test_kripto_v3.py ile sınanır.

Tanımlar (K-REJİM-1b tarihsel kurallarıyla uyumlu):
- Giriş fiyatı E: karar (bildirim) anından sonraki ilk 1 dk mumun açılışı. Ek kayma EKLENMEZ: yön başı maliyet YON_MAL
  (taker %0,05 + yarım makas %0,01 + kayma %0,02) zaten kaymayı içerir (v2'deki çift sayım düzeltildi).
- Stop mesafesi = 2 × ATR14(4 s, sinyal mumu kapanışı); R paydası = bu mesafe / E (gerçek girişe göre).
- Yalnız GİRİŞTEN SONRAKİ fiyatlar kullanılır: girişin düştüğü mumun giriş öncesi kısmı sonuca girmez.
- Trend adayı: hareketli stop = en uç fiyat − 3 × ATR(o mumun kapanışındaki). ATR yoksa hesap durur ("atr_eksik"), en güncel ATR'ye
  düşülmez.
- Tepki adayı: sabit stop, girişten tam 24 saat sonra çıkış (1 dk mumla).
- Aynı mumda stop ve hareketli stop güncellemesi: önce stop kontrolü, sonra (mum kapanışında) güncelleme.
"""
import numpy as np

YON_MAL, STOP_EK = 0.0008, 0.0005


def giris_fiyati(m1_t, m1_o, karar_ts):
    """karar_ts'den sonra (dahil) açılan ilk 1 dk mumun zamanı ve açılışı; yoksa (None, None)."""
    m1_t = np.asarray(m1_t); m1_o = np.asarray(m1_o)
    k = np.searchsorted(m1_t, karar_ts, side="left")
    if k >= len(m1_t): return None, None
    return int(m1_t[k]), float(m1_o[k])


def mum_listesi(giris_ts, m1, b4, adim=14400):
    """Trend pozisyonu için girişten sonraki mumlar: girişin düştüğü 4 s mumunun yalnız giriş SONRASI kısmı (1 dk mumlardan) +
    sonraki tam 4 s mumları. m1, b4: dict(t, o, h, l, c, [atr]) dizileri. Dönüş: [(t_bas, t_son, o, h, l, c, atr_kapanis)]."""
    bas4 = giris_ts // adim * adim; son4 = bas4 + adim
    t1 = np.asarray(m1["t"]); sec = (t1 >= giris_ts) & (t1 < son4)
    liste = []
    if sec.any():
        atr_k = _atr_bul(b4, bas4)
        liste.append((giris_ts, son4, float(np.asarray(m1["o"])[sec][0]), float(np.asarray(m1["h"])[sec].max()),
                      float(np.asarray(m1["l"])[sec].min()), float(np.asarray(m1["c"])[sec][-1]), atr_k))
    t4 = np.asarray(b4["t"])
    for j in np.where(t4 >= son4)[0]:
        liste.append((int(t4[j]), int(t4[j]) + adim, float(b4["o"][j]), float(b4["h"][j]), float(b4["l"][j]), float(b4["c"][j]),
                      float(b4["atr"][j]) if np.isfinite(b4["atr"][j]) else np.nan))
    return liste


def _atr_bul(b4, t):
    t4 = np.asarray(b4["t"]); k = np.where(t4 == t)[0]
    if not len(k): return np.nan
    v = b4["atr"][k[0]]
    return float(v) if np.isfinite(v) else np.nan


def trend_simule(yon, E, atr_giris, mumlar):
    """Hareketli stoplu trend pozisyonu. Dönüş dict(durum, X, neden, t_cikis, stop, uc)."""
    st = E - yon * 2 * atr_giris; uc = E
    for n, (tb, ts, o, h, l, c, a) in enumerate(mumlar):
        if n > 0 and ((yon > 0 and o <= st) or (yon < 0 and o >= st)):
            return dict(durum="kapandi", X=o, neden="stop-boşluk", t_cikis=tb, stop=st, uc=uc)
        if (yon > 0 and l <= st) or (yon < 0 and h >= st):
            return dict(durum="kapandi", X=st, neden="stop", t_cikis=ts, stop=st, uc=uc)
        if not np.isfinite(a):
            return dict(durum="atr_eksik", X=None, neden=None, t_cikis=None, stop=st, uc=uc)
        uc = max(uc, h) if yon > 0 else min(uc, l)
        st = max(st, uc - 3 * a) if yon > 0 else min(st, uc + 3 * a)
    return dict(durum="acik", X=None, neden=None, t_cikis=None, stop=st, uc=uc)


def tepki_simule(yon, E, giris_ts, atr_giris, m1):
    """Sabit stop + tam 24 s süre çıkışı, 1 dk mumlarla, yalnız girişten sonrası."""
    st = E - yon * 2 * atr_giris; bitis = giris_ts + 86400
    t = np.asarray(m1["t"]); o, h, l = (np.asarray(m1[k]) for k in "ohl")
    for j in np.where(t >= giris_ts)[0]:
        if t[j] >= bitis:
            return dict(durum="kapandi", X=float(o[j]), neden="süre", t_cikis=int(t[j]), stop=st, uc=E)
        if t[j] > giris_ts and ((yon > 0 and o[j] <= st) or (yon < 0 and o[j] >= st)):
            return dict(durum="kapandi", X=float(o[j]), neden="stop-boşluk", t_cikis=int(t[j]), stop=st, uc=E)
        if (yon > 0 and l[j] <= st) or (yon < 0 and h[j] >= st):
            return dict(durum="kapandi", X=st, neden="stop", t_cikis=int(t[j]) + 60, stop=st, uc=E)
    return dict(durum="acik", X=None, neden=None, t_cikis=None, stop=st, uc=E)


def net_getiri(yon, E, X, neden):
    """Fonlama HARİÇ maliyet sonrası getiri (fonlama arşivden ayrıca eklenir)."""
    return yon * (X / E - 1) - 2 * YON_MAL - (STOP_EK if str(neden).startswith("stop") else 0.0)


def r_degeri(net, atr_giris, E):
    return net / (2 * atr_giris / E)


def mtm_ozkaynak(gerceklesen, acik_pozisyonlar, fiyatlar):
    """Gerçekleşen özkaynak + açık pozisyonların piyasa değeri (giriş maliyeti düşülmüş).
    acik_pozisyonlar: [(sembol, yon, nominal, E)], fiyatlar: {sembol: son fiyat}."""
    u = 0.0
    for s, yon, nom, E in acik_pozisyonlar:
        f = fiyatlar.get(s, np.nan)
        if f is None or not np.isfinite(f):
            return np.nan  # v3.2: açık pozisyonun fiyatı eksikse değerleme güvenilmez → NaN (yok sayılmaz)
        u += nom * (yon * (f / E - 1) - YON_MAL)
    return gerceklesen + u


# ---- v3.1 ekleri (5 Aralık 2026, GPT incelemesi C) ----
def bosluk_var(t, adim, bas, bit):
    """[bas, bit) aralığını kapsaması gereken TÜM mumlar (başlangıcı bas'ı içeren mumdan, başlangıcı bit'ten küçük son muma kadar)
    var mı? İlk, son ya da aradaki herhangi bir mum eksikse True (sonuç güvenilmez). v3.2: ilk ve son eksik mum da yakalanır."""
    t = np.asarray(t, dtype=np.int64)
    ilk = bas // adim * adim
    son = (bit - 1) // adim * adim
    if son < ilk: return False  # kapsanacak mum yok
    beklenen = np.arange(ilk, son + 1, adim)
    return not np.isin(beklenen, t).all()


def gercek_buyukluk(risk, atr_giris, E, acik_nominal, ozkaynak, nominal_tavan=3.0):
    """Gerçek giriş fiyatına göre: stop oranı = 2×ATR/E, nominal = risk / stop oranı; toplam nominal tavanı aşılırsa küçültülür.
    Dönüş (nominal, gercek_risk, stop_orani, kucultuldu)."""
    sp = 2 * atr_giris / E; nom = risk / sp
    kalan = nominal_tavan * ozkaynak - acik_nominal
    if nom > kalan:
        nom = max(kalan, 0.0); return nom, nom * sp, sp, True
    return nom, risk, sp, False


def gecikmeli_giris(m1_t, m1_o, karar_ts, gecikmeler=(60, 300, 900)):
    """Kullanıcının bildirimden 1/5/15 dk sonra işlem yapabildiği varsayımıyla giriş fiyatları {gecikme: (ts, fiyat)}."""
    return {d: giris_fiyati(m1_t, m1_o, karar_ts + d) for d in gecikmeler}

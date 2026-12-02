"""BIST kâr sürprizi — aylık canlı liste ve ileriye dönük gölge defter (F18 kuralı, sürüm 2; GPT denetimi 2 Aralık 2026).

Tarihsel F18 ile aynı ölçüm:
- Karar: ay sonu bilgisiyle (ayın 1'inde çalışır). Üst üçte bir = ay sonuna kadar erişilebilir en son SUE (yasal süre erişim tarihleri, ≤200 gün).
- Evren karar anında sabitlenir (evren_v2.csv) ve yalnız o günkü bilgiyle kurulur; gelecekteki fiyat varlığı evreni belirlemez.
- Getiri: önceki ayın son işlem günü kapanışı → bu ayın son işlem günü kapanışı (tarihsel ile aynı). Ayrıca liste günü kapanışından
  ölçülen "gerçekleştirilebilir" getiri ayrı tutulur.
- Maliyet: sürüklenen ağırlıklara göre gerçek devir × %0,3 düşülür.
- Eksik fiyat sessizce atılmaz: sayısı kaydedilir; ana sonuç eksik=0, duyarlılık eksik=−%100.
- Tekrar çalıştırma: aynı ay için liste/defter ikinci kez yazılmaz.
- Kâr verisi sürümlü: değişen her değer görüldüğü tarihle kar_surum.csv'ye eklenir; ilk görülme ilk_gorulme.csv'de.
- 2 Aralık 2026 tarihli ilk liste (listeler.csv, sürüm 1) değiştirilmeden korunur.
Mod: --gozlem → yalnız cari yıl taranır, sürüm/ilk görülme kaydı; liste ve Telegram yok. Sistem işlem yapmaz."""
import os, re, sys, time, json, datetime as dt
import numpy as np, pandas as pd, requests

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) Chrome/124 Safari/537.36"}
B = "https://www.isyatirim.com.tr/_layouts/15/IsYatirim.Website/Common/Data.aspx/"
KL = "data/sue"; os.makedirs(KL, exist_ok=True)
MAL = 0.003
GOZLEM = "--gozlem" in sys.argv
BUGUN = pd.Timestamp(dt.date.today())
KAR, SURUM, IG = f"{KL}/kar.csv", f"{KL}/kar_surum.csv", f"{KL}/ilk_gorulme.csv"
LISTE, EVREN, DEFTER, AGIRLIK = f"{KL}/listeler_v2.csv", f"{KL}/evren_v2.csv", f"{KL}/defter_v2.csv", f"{KL}/agirlik_v2.json"
TOHUM = "data/kazanc/sue_kar_tohum.csv"


def oku(p, kol):
    return pd.read_csv(p) if os.path.exists(p) else pd.DataFrame(columns=kol)


# ---------- 1) kâr verisi: güncelle, sürümle ----------
h = requests.get("https://www.isyatirim.com.tr/tr-tr/analiz/hisse/Sayfalar/Temel-Degerler-Ve-Oranlar.aspx", headers=UA, timeout=60).text
kodlar = sorted(set(re.findall(r'hisse=([A-Z0-9]{3,6})', h)))
K = pd.read_csv(KAR) if os.path.exists(KAR) else (pd.read_csv(TOHUM) if os.path.exists(TOHUM) else pd.DataFrame(columns=["kod", "yil", "ay", "birikimli"]))
eski = {(r.kod, int(r.yil), int(r.ay)): float(r.birikimli) for r in K.itertuples()}
yeni = []
for kod in kodlar:
    for y in ((BUGUN.year,) if GOZLEM else range(BUGUN.year, BUGUN.year - 2, -1)):
        try:
            r = requests.get(B + "MaliTablo", params={"companyCode": kod, "exchange": "TRY", "financialGroup": "XI_29", "year1": y, "period1": 12,
                                                      "year2": y, "period2": 9, "year3": y, "period3": 6, "year4": y, "period4": 3}, headers=UA, timeout=60)
            z = next((x for x in r.json().get("value", []) if x.get("itemCode") == "3Z"), None)
        except Exception:
            z = None
        if z:
            for i, ay in enumerate((12, 9, 6, 3), 1):
                v = z.get(f"value{i}")
                if v not in (None, ""): yeni.append({"kod": kod, "yil": y, "ay": ay, "birikimli": float(v)})
        time.sleep(0.3)
gun = str(BUGUN.date())
ilk = [dict(x, ilk_gorulme=gun) for x in yeni if (x["kod"], x["yil"], x["ay"]) not in eski]
degisen = [dict(x, gorulme=gun) for x in yeni if (x["kod"], x["yil"], x["ay"]) not in eski or abs(eski[(x["kod"], x["yil"], x["ay"])] - x["birikimli"]) > 0.5]
if ilk:
    ig = pd.concat([oku(IG, ["kod", "yil", "ay", "ilk_gorulme"]), pd.DataFrame(ilk)[["kod", "yil", "ay", "ilk_gorulme"]]]).drop_duplicates(["kod", "yil", "ay"], keep="first")
    ig.to_csv(IG, index=False)
if degisen:
    pd.DataFrame(degisen).to_csv(SURUM, mode="a", header=not os.path.exists(SURUM), index=False)
K = pd.concat([K, pd.DataFrame(yeni)]).drop_duplicates(["kod", "yil", "ay"], keep="last"); K.to_csv(KAR, index=False)
print("yeni ceyrek", len(ilk), "degisen", len(degisen))
if GOZLEM:
    sys.exit(0)

# ---------- 2) aynı ay için tekrar yazma ----------
AY = BUGUN.strftime("%Y-%m")
L_eski = oku(LISTE, ["ay", "tarih", "kod", "sue"])
if AY in set(L_eski.ay.astype(str)):
    print("bu ayın listesi zaten var:", AY); sys.exit(0)
karar = (BUGUN.replace(day=1) - pd.Timedelta(days=1))  # önceki ay sonu: tarihsel karar anı


# ---------- 3) SUE (çeyrek ardışıklığı denetimli) ----------
K = K.sort_values(["kod", "yil", "ay"]).copy()
K["onceki"] = K.groupby(["kod", "yil"]).birikimli.shift(1); K["onceki_ay"] = K.groupby(["kod", "yil"]).ay.shift(1)
K = K[(K.ay == 3) | (K.onceki_ay == K.ay - 3)].copy()  # eksik ara çeyrek varsa çeyrek hesaplanmaz
K["ceyrek"] = np.where(K.ay == 3, K.birikimli, K.birikimli - K.onceki); K = K.dropna(subset=["ceyrek"])
K["q"] = K.yil * 4 + K.ay // 3 - 1
sat = []
for kod, g in K.groupby("kod"):
    s = g.set_index("q").ceyrek; s = s.reindex(range(int(s.index.min()), int(s.index.max()) + 1))
    fark = s - s.shift(4); sue = fark / fark.shift(1).rolling(8, min_periods=4).std()
    for q, v in sue.dropna().items():
        y, c = divmod(q + 1, 4)
        if c == 0: y, c = y - 1, 4
        e = pd.Timestamp({1: f"{y}-05-20", 2: f"{y}-08-20", 3: f"{y}-11-20", 4: f"{y + 1}-04-15"}[c])
        if np.isfinite(v): sat.append({"kod": kod, "erisim": e, "sue": float(v)})
S = pd.DataFrame(sat)
son = S[S.erisim <= karar].sort_values("erisim").groupby("kod").tail(1)
son = son[son.erisim > karar - pd.Timedelta(days=200)].copy()


# ---------- 4) fiyatlar (tarih sıralı) ----------
def fiyat(kod, bas, bit):
    try:
        r = requests.get(B + "HisseTekil", params={"hisse": kod, "startdate": bas.strftime("%d-%m-%Y"), "enddate": bit.strftime("%d-%m-%Y")}, headers=UA, timeout=60)
        v = r.json().get("value", [])
        return pd.Series({pd.to_datetime(x["HGDG_TARIH"], dayfirst=True): x["HGDG_KAPANIS"] for x in v if x.get("HGDG_KAPANIS")}).sort_index()
    except Exception:
        return pd.Series(dtype=float)

# karar anında fiyatı olan hisseler evrendir (yalnız geçmiş bilgi)
fy = {}
for k in son.kod:
    fy[k] = fiyat(k, karar - pd.Timedelta(days=40), BUGUN); time.sleep(0.2)
son = son[[len(fy[k][fy[k].index <= karar]) > 0 for k in son.kod]].copy()
son["rk"] = son.sue.rank(pct=True); son["ust"] = son.rk > 2 / 3
ust = son[son.ust].sort_values("sue", ascending=False)
pd.DataFrame({"ay": AY, "tarih": gun, "karar": str(karar.date()), "kod": son.kod, "sue": son.sue.round(3), "ust": son.ust}).to_csv(
    EVREN, mode="a", header=not os.path.exists(EVREN), index=False)
pd.DataFrame({"ay": AY, "tarih": gun, "kod": ust.kod, "sue": ust.sue.round(2)}).to_csv(LISTE, mode="a", header=not os.path.exists(LISTE), index=False)


# ---------- 5) önceki listenin sonucu ----------
mesaj_ek = ""
E = pd.read_csv(EVREN)
onceki_aylar = sorted(set(E.ay.astype(str)) - {AY})
if onceki_aylar:
    a0 = onceki_aylar[-1]; E0 = E[E.ay.astype(str) == a0]
    k0 = pd.Timestamp(E0.karar.iloc[0]); t0 = pd.Timestamp(E0.tarih.iloc[0])
    def getiri(k, bas_t):
        s = fy.get(k)
        if s is None or len(s) == 0 or s.index.min() > bas_t:
            s = fiyat(k, k0 - pd.Timedelta(days=40), BUGUN); fy[k] = s; time.sleep(0.2)
        a = s[s.index <= bas_t]; b = s[s.index <= karar]
        if len(a) == 0 or len(b) == 0 or b.index[-1] < karar - pd.Timedelta(days=7):
            return np.nan  # başlangıçta ya da dönem sonunda fiyat yok → eksik olarak sayılır
        return b.iloc[-1] / a.iloc[-1] - 1
    r_ay = pd.Series({k: getiri(k, k0) for k in E0.kod})          # ay sonu → ay sonu (tarihsel ile aynı)
    r_gr = pd.Series({k: getiri(k, t0) for k in E0[E0.ust].kod})  # liste günü kapanışı → ay sonu
    ust0 = E0[E0.ust].kod.tolist(); eksik = int(r_ay.isna().sum()); eksik_ust = int(r_ay[ust0].isna().sum())
    # devir: önceki dönemin sürüklenmiş ağırlıkları → bu dönemin hedefi
    w_prev = pd.Series(json.load(open(AGIRLIK))) if os.path.exists(AGIRLIK) else pd.Series(dtype=float)
    hedef0 = pd.Series(1 / len(ust0), index=ust0)
    maliyet = hedef0.sub(w_prev, fill_value=0).abs().sum() * MAL if len(w_prev) else 1.0 * MAL  # ilk dönem: tam alım
    sonuc = {}
    for ad, dolgu in (("eksik0", 0.0), ("eksik-100", -1.0)):
        r = r_ay.fillna(dolgu)
        sonuc[ad] = r[ust0].mean() - maliyet - r.mean()
    r = r_ay.fillna(0.0); g = hedef0 * (1 + r[ust0]); w_now = g / g.sum()
    # bu dönemin hedefine geçiş maliyeti bir sonraki satıra yazılır; sürüklenmiş ağırlıkları sakla
    json.dump({k: float(v) for k, v in w_now.items()}, open(AGIRLIK, "w"))
    satir = {"donem": a0, "karar": str(k0.date()), "bitis": str(karar.date()), "ust_brut": r[ust0].mean(), "evren": r.mean(), "maliyet": maliyet,
             "fazla": sonuc["eksik0"], "fazla_eksik_eksi100": sonuc["eksik-100"], "gerceklesebilir_ust": r_gr.fillna(0).mean(),
             "n_evren": len(E0), "n_ust": len(ust0), "eksik_fiyat": eksik, "eksik_fiyat_ust": eksik_ust}
    D = pd.concat([oku(DEFTER, list(satir)), pd.DataFrame([satir])]); D.to_csv(DEFTER, index=False)
    mesaj_ek = (f"\n{a0} listesi (ay sonu → ay sonu, maliyet sonrası): üst üçte bir %{(r[ust0].mean() - maliyet) * 100:.1f}, sabit evren %{r.mean() * 100:.1f} → "
                f"fark {sonuc['eksik0'] * 100:+.1f} puan (eksik fiyat {eksik}). İleriye dönük {len(D)} ay, ortalama fark {D.fazla.mean() * 100:+.2f} puan.")

from ekotakip.bildirim import gonder
gonder(f"Kâr sürprizi listesi ({AY}, karar {karar.date()}): {len(son)} hisse arasında üst üçte bir {len(ust)} hisse.\n"
       f"En yüksek 15: {', '.join(ust.kod.head(15))}\n"
       f"Kural (F18): son açıklanan çeyrek kârı geçen yılın aynı çeyreğine göre olağan dışı yüksek olanlar. 2016–2026 testi (denetim sonrası): evreni ayda "
       f"%0,62 geçti, maliyet sonrası, t 4,6. Canlı defter bunu ileriye dönük doğrulamak amacıyla izliyor; henüz doğrulama sonucu yok."
       + mesaj_ek)
print(len(son), len(ust))

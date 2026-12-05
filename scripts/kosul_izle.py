"""E-KOŞUL-İZLE (betimsel izleme; K-KOŞUL-1'de aday çıkmadı, karar üretmez, gerçek emir yok).
Her çalışmada OKX herkese açık verisiyle 20 coinde istisnai koşulları denetler; koşul oluşunca o anki GERÇEKLEŞTİRİLEBİLİR fiyatları
(spot satış tarafı, perp alış tarafı; 1.000 $ yürüyüş) kaydeder ve Telegram'a bilgi verir. Sonuç, koşul kapanınca aynı fiyat tanımıyla işlenir.
Koşullar (K-KOŞUL-1 tanımları): E son fonlama ≥ %0,10 (spot al + perp sat); B perp/spot − 1 ≥ %0,5. Negatif uçlar yalnız kayıt."""
import json, os, time, numpy as np, pandas as pd, requests
try:
    from ekotakip import bildirim
except Exception:
    bildirim = None
KOK = os.environ.get("SANAL_DIZIN", "data/sanal_islem"); D = f"{KOK}/kosul"; os.makedirs(D, exist_ok=True)
DEF, LOG = f"{D}/olaylar.csv", f"{D}/denetim.csv"
COIN = ["BTC", "ETH", "BNB", "SOL", "XRP", "DOGE", "ADA", "AVAX", "LINK", "LTC", "DOT", "TRX", "BCH", "NEAR", "APT", "ARB", "OP", "SUI", "FIL", "ATOM"]
S = requests.Session(); SIMDI = time.time(); MAL = 0.0050


def get(u, **p):
    for _ in range(3):
        try:
            r = S.get(u, params=p, timeout=20)
            if r.status_code == 200 and r.json().get("code") in ("0", None): return r.json()
        except Exception:
            pass
        time.sleep(1)
    return None


def yuru(sev, nom=1000.0):
    kal = nom; m = a = 0.0
    for p, q in sev:
        x = min(q, kal / p); m += x * p; a += x; kal -= x * p
        if kal <= 1e-9: break
    return m / a if a else np.nan


ctv = {x["instId"]: float(x["ctVal"]) for x in (get("https://www.okx.com/api/v5/public/instruments", instType="SWAP") or {}).get("data", [])}
def kitap(inst, carpan=1.0):
    j = get("https://www.okx.com/api/v5/market/books", instId=inst, sz=100)
    if not j or not j.get("data"): return None
    d = j["data"][0]; return [(float(a[0]), float(a[1]) * carpan) for a in d["asks"]], [(float(b[0]), float(b[1]) * carpan) for b in d["bids"]]


O = pd.read_csv(DEF) if os.path.exists(DEF) and os.path.getsize(DEF) else pd.DataFrame(columns=["coin", "kosul", "durum"])
satir = []; mesaj = []
for c in COIN:
    sw = f"{c}-USDT-SWAP"
    f = get("https://www.okx.com/api/v5/public/funding-rate", instId=sw)
    fon = float(f["data"][0]["fundingRate"]) if f and f.get("data") else np.nan
    ks, kp = kitap(f"{c}-USDT"), kitap(sw, ctv.get(sw, 1.0))
    if not ks or not kp: satir.append(dict(ts=SIMDI, coin=c, fon=fon, baz=np.nan)); continue
    s_al, p_sat = yuru(ks[0]), yuru(kp[1])          # spot al (satış tarafı), perp sat (alış tarafı)
    s_sat, p_al = yuru(ks[1]), yuru(kp[0])          # çıkış fiyatları
    orta_baz = ((kp[0][0][0] + kp[1][0][0]) / (ks[0][0][0] + ks[1][0][0])) - 1
    satir.append(dict(ts=SIMDI, coin=c, fon=fon, baz=orta_baz))
    acik = O[(O.coin == c) & (O.durum == "acik")]
    for kosul, tetik, kapan in (("E_fonlama", fon >= 0.0010, fon < 0.0003), ("B_baz", orta_baz >= 0.005, orta_baz <= 0.001)):
        a = acik[acik.kosul == kosul]
        if len(a):
            i = a.index[0]
            if kapan or SIMDI - float(O.loc[i, "ts"]) > (30 if kosul == "E_fonlama" else 7) * 86400:
                net = (s_sat / float(O.loc[i, "spot_al"]) - 1) - (p_al / float(O.loc[i, "perp_sat"]) - 1) - MAL
                O.loc[i, ["durum", "cikis_ts", "spot_sat", "perp_al", "net_fiyat"]] = ["kapandi", SIMDI, s_sat, p_al, net]
                mesaj.append(f"• {c} {kosul} kapandı: fiyat net %{net*100:+.2f} (fonlama ayrıca eklenecek)")
        elif tetik:
            O = pd.concat([O, pd.DataFrame([dict(coin=c, kosul=kosul, durum="acik", ts=SIMDI, fon=fon, baz=orta_baz, spot_al=s_al, perp_sat=p_sat)])], ignore_index=True)
            mesaj.append(f"• {c}: {'fonlama %' + format(fon*100, '.3f') if kosul == 'E_fonlama' else 'baz %' + format(orta_baz*100, '.2f')} — koşul oluştu; "
                         f"gerçekleştirilebilir giriş spot {s_al:.6g} / perp {p_sat:.6g}")
O.to_csv(DEF, index=False)
pd.concat([pd.read_csv(LOG) if os.path.exists(LOG) and os.path.getsize(LOG) else pd.DataFrame(), pd.DataFrame(satir)]).to_csv(LOG, index=False)
if mesaj and bildirim:
    bildirim.gonder("⚡ İSTİSNAİ KOŞUL (izleme; gerçek emir yok)\n" + "\n".join(mesaj) +
                    "\nGeçmiş (K-KOŞUL-1, 2022–24): fonlama ≥ %0,10 iken spot al + perp sat ort. +%0,30 net (n 26, %69 pozitif); doğrulanmış değil.")
X = pd.DataFrame(satir)
print(f"koşul izleme: coin {len(X)}, en yüksek fonlama {X.fon.max()*100:.3f}%, en yüksek baz {X.baz.max()*100:.2f}%, yeni/kapanan {len(mesaj)}")

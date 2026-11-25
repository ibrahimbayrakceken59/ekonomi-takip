"""EVDS seri kodu keşfi. Kodu bilinmeyen ya da artık güncellenmeyen EVDS değişkenleri için
güncel metaveride ada göre arama yapar, en iyi adayı config/evds_kodlar.csv'ye yazar.
Tüm adaylar data/evds_adaylar.csv'de insan kontrolü için tutulur."""
import re, csv, pandas as pd
from datetime import datetime
from . import CONFIG, DATA
from .connectors.evds import metaveri_indir

ARAMA = {  # no: (zorunlu regex, dışla regex)
 161: (r"a[gğ][ıi]rl[ıi]kl[ıi] ortalama fonlama maliyeti|t[uü]rkiye.*politika faiz|tcmb.*politika faiz|bir hafta vadeli repo|1 hafta vadeli repo", r"beklenti|miktar|tutar|hacim"),
 174: (r"kur korumal|kkm", r""),
 189: (r"12 ay sonras.*t[uü]fe beklenti", r"standart|en b[uü]y|en k[uü][cç]|mod|g[oö]zlem"),
 241: (r"toplam kredi", r"beklenti"),
 245: (r"(tl|türk liras).*mevduat.*(faiz|akım)|mevduat.*(faiz|akım).*(tl|türk liras)", r"beklenti|verilen faizler|bin tl|milyon"),
 281: (r"hisse", r"endeks|fiyat|beklenti|ar[sş]iv|i[sş]lem hacmi|piyasa de[gğ]eri"),
 301: (r"yurt ?i[cç]i yerle[sş]ik.*(d[oö]viz|yabanc[ıi] para).*(mevduat|tevdiat)|(d[oö]viz|yp) mevduat.*yurt ?i[cç]i yerle[sş]ik|parite etkisi", r"beklenti|kamu|bankalar[ıi]n"),
 167: (r"br[uü]t d[oö]viz rezerv", r"bin tl"),
 168: (r"net uluslararas[ıi] rezerv", r"ar[sş]iv"),
 181: (r"t[uü]ketici fiyat endeksi.*genel|t[uü]fe.*genel", r"beklenti|ar[sş]iv"),
 221: (r"^cari i[sş]lemler hesab", r""),
 251: (r"kartl[ıi] [oö]deme endeksi.*reel", r""),
 371: (r"t[uü]fe bazl[ıi] reel efektif", r"geli[sş]"),
 421: (r"konut fiyat endeksi", r"birim|il bazl"),
}
# Sabit kodu olan ama tanımı/birimi doğrulanacak seriler: adaylar listelenir, üretim kodu DEĞİŞTİRİLMEZ
DOGRULA = {
 167: r"rezerv",
 168: r"rezerv|swap",
 301: r"parite etkisi|yurt ?i[cç]i yerle[sş]ik.*(d[oö]viz|yabanc[ıi] para)",
}
FREK_ONCELIK = {"GÜNLÜK": 0, "İŞ GÜNÜ": 0, "HAFTALIK(CUMA)": 1, "HAFTALIK": 1, "AYLIK": 2, "ÜÇ AYLIK": 3}

def _guncel(end):
    try:
        return (datetime.now() - datetime.strptime(str(end), "%d-%m-%Y")).days < 200
    except ValueError:
        return False

def kesfet():
    DATA.mkdir(parents=True, exist_ok=True)
    yol = DATA / "evds_metaveri.csv"
    if yol.exists() and (datetime.now().timestamp() - yol.stat().st_mtime) < 30 * 86400:
        meta = pd.read_csv(yol)                    # 30 günden yeni liste varsa yeniden indirme
    else:
        meta = metaveri_indir()
        meta.to_csv(yol, index=False)
    from .ayarlar import degiskenler
    sabit = {v["no"]: v["anahtar"] for v in degiskenler() if v["konektor"] == "evds" and v["anahtar"] not in ("", "?")}
    secim, adaylar = [], []
    for no, (zor, dis) in ARAMA.items():
        k = sabit.get(no)
        if k:
            hit = meta[meta["SERIE_CODE"] == k]
            if len(hit) and _guncel(hit.iloc[0]["END_DATE"]):
                secim.append({"no": no, "kod": k, "ad": hit.iloc[0]["SERIE_NAME"]})
                continue
        ad = meta["SERIE_NAME"].fillna("").str.lower()
        m = meta[ad.str.contains(zor, regex=True) & meta["END_DATE"].map(_guncel)]
        if dis:
            m = m[~m["SERIE_NAME"].fillna("").str.lower().str.contains(dis, regex=True)]
        if no == 281:                                  # seri adı kısa ("Hisse Senedi"); haftalık olanlar, grup koduyla
            m = m[m["FREQUENCY_STR"].astype(str).str.startswith("HAFTALIK")]
        m = m.assign(_f=m["FREQUENCY_STR"].map(lambda f: FREK_ONCELIK.get(str(f), 9)))
        m = m.sort_values(["_f", "SERIE_CODE"])
        for _, r in m.head(30 if no == 281 else 5).iterrows():
            adaylar.append({"no": no, "kod": r["SERIE_CODE"], "ad": r["SERIE_NAME"], "siklik": r["FREQUENCY_STR"], "son": r["END_DATE"],
                            "grup": r.get("DATAGROUP_CODE", "")})
        if len(m):
            secim.append({"no": no, "kod": m.iloc[0]["SERIE_CODE"], "ad": m.iloc[0]["SERIE_NAME"]})
    ad = meta["SERIE_NAME"].fillna("").str.lower()
    for no, desen in DOGRULA.items():
        m = meta[ad.str.contains(desen, regex=True) & meta["END_DATE"].map(_guncel)
                 & meta["FREQUENCY_STR"].astype(str).str.startswith("HAFTALIK")]
        for _, r in m.sort_values("SERIE_CODE").head(40).iterrows():
            adaylar.append({"no": no, "kod": r["SERIE_CODE"], "ad": r["SERIE_NAME"], "siklik": r["FREQUENCY_STR"],
                            "son": r["END_DATE"], "grup": r.get("DATAGROUP_CODE", ""), "amac": "dogrulama"})
    with open(CONFIG / "evds_kodlar.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["no", "kod", "ad"]); w.writeheader(); w.writerows(secim)
    pd.DataFrame(adaylar).to_csv(DATA / "evds_adaylar.csv", index=False)
    return secim

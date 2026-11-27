"""D5 / D5.1: yalnızca alış yönlü 12 aylık momentum (ön kayıt: docs/deney_kaydi.md → D5).

D5.1 düzeltmeleri (GPT G12, strateji değişmedi, yalnızca uygulama):
- Ay sonu kapanışında sinyal → ertesi işlem günü KAPANIŞINDA işlem → varlık getirisi bir sonraki günden itibaren
  (D5'te işlem günü kapanıştan kapanışa getirinin tamamı yazılıyordu).
- Maksimum düşüşte başlangıç sermayesi (1) zirve hesabına dahil.
- Test içi eksik gün sayısı ve en uzun boşluk raporlanır; eksik gün silinmez, sayılır.
- Maliyet etkisi: maliyetli ve maliyetsiz sermaye eğrisi farkı (bileşik). Aritmetik toplam ayrı ve adıyla.
- Mevduat: günlük bileşik TEORİK mevduat endeksi (gerçek vadeli hesap değil).

Kullanım:  PYTHONPATH=src python arastirma/d5_momentum.py <ekotakip.db yolu>
Üretim verisi salt okunur kullanılır; sonuç arastirma/d5_sonuc.csv dosyasına yazılır.
"""
import sys

import numpy as np
import pandas as pd

from ekotakip.ayarlar import ayarlar
from ekotakip.analiz import analiz_et
from ekotakip.depo import Depo

SON = pd.Timestamp("2021-12-31")              # geliştirme dönemi sonu (saklı döneme dokunulmaz)
VARLIK = {"usdtry": "a_usdtry", "xu100": "a_xu100", "xbank": "a_xbank", "gramaltin": "a_gramaltin"}


def gunluk_mevduat(P, idx, stopaj):
    faiz = P.get(245)
    if faiz is None or faiz.notna().sum() < 100:
        faiz = P.get(161)
    return (faiz.reindex(idx).ffill() * (1 - stopaj) / 100 / 252)          # günlük net oran (kesir)


def simule(f, m, maliyet_yuzde):
    """f: fiyat (iş günü), m: günlük net mevduat oranı. Ay sonu sinyal, ertesi gün uygulama."""
    r_v = f.pct_change().fillna(0.0)
    mom_v = f / f.shift(252) - 1
    mom_m = (1 + m).rolling(252).apply(np.prod, raw=True) - 1
    ay_sonu = f.groupby([f.index.year, f.index.month]).tail(1).index
    sinyal = pd.Series(np.nan, index=f.index)
    sinyal.loc[ay_sonu] = (mom_v.loc[ay_sonu] > mom_m.loc[ay_sonu]).astype(float)
    sinyal[mom_v.isna() | mom_m.isna()] = np.nan
    poz = sinyal.ffill().shift(2)                       # ertesi gün kapanışında işlem; getiri ondan sonraki günden
    bas = poz.first_valid_index()
    f, m, r_v, poz = f.loc[bas:SON], m.loc[bas:SON], r_v.loc[bas:SON], poz.loc[bas:SON]
    degisim = poz.diff().abs().fillna(poz.iloc[0])      # ilk gün varlıktaysa giriş maliyeti
    c = maliyet_yuzde / 100
    r_d5 = poz * r_v + (1 - poz) * m - degisim * c
    r_alt = r_v.copy(); r_alt.iloc[0] -= c                # al-tut: tek giriş maliyeti
    r_d5_maliyetsiz = poz * r_v + (1 - poz) * m
    return pd.DataFrame({"d5": r_d5, "d5_maliyetsiz": r_d5_maliyetsiz, "altut": r_alt, "mevduat": m,
                         "poz": poz, "degisim": degisim}), c


def metrik(r, mev=None):
    e = (1 + r).cumprod()
    yil = (r.index[-1] - r.index[0]).days / 365.25
    cagr = e.iloc[-1] ** (1 / yil) - 1
    zirve = e.cummax().clip(lower=1.0)                     # başlangıç sermayesi 1 dahil
    dd_seri = e / zirve - 1
    dd = dd_seri.min()
    dip = dd_seri.idxmin()
    z_tarih = e.loc[:dip].idxmax() if e.loc[:dip].max() >= 1.0 else r.index[0]
    yillik = (1 + r).groupby(r.index.year).prod() - 1
    out = {"cagr": cagr, "toplam": e.iloc[-1] - 1, "maks_dusus": dd, "zirve": z_tarih, "dip": dip,
           "en_kotu_yil": yillik.min(),
           "en_kotu_yil_ad": int(yillik.idxmin())}
    if mev is not None:
        em = (1 + mev).cumprod()
        out["mevduata_gore_bilesik_fazla"] = e.iloc[-1] / em.iloc[-1] - 1
    return out


def main(db, cikti="arastirma/d5_1_sonuc.csv"):
    a = ayarlar()
    sonuc = analiz_et(Depo(db))
    satir = []
    for v, k in VARLIK.items():
        if k not in sonuc["fiyat"]:
            print("yok:", v); continue
        f = sonuc["fiyat"][k]
        f = f[f.index <= SON + pd.Timedelta(days=40)]
        ilk = f.first_valid_index()
        f = f.loc[ilk:]
        eksik_fiyat = int(f.isna().sum())
        bosluk = int(f.isna().astype(int).groupby(f.notna().cumsum()).sum().max()) if eksik_fiyat else 0
        f = f.ffill()                                     # eksik gün: fiyat değişmedi varsayımı (sayısı raporlanır)
        m = gunluk_mevduat(sonuc["P"], f.index, a.get("mevduat_stopaj", 0.0))
        eksik_mev = int(m.loc[f.index[252]:SON].isna().sum())
        D, c = simule(f, m, a["maliyet_yuzde"].get(v, 0.2))
        bas = D[["d5", "altut", "mevduat"]].dropna().index[0]
        D = D.loc[bas:]
        D["mevduat"] = D["mevduat"].fillna(0.0)
        md5, malt, mmev = metrik(D["d5"].fillna(0), D["mevduat"]), metrik(D["altut"].fillna(0), D["mevduat"]), metrik(D["mevduat"])
        msiz = metrik(D["d5_maliyetsiz"].fillna(0))
        donem = D.loc[md5["zirve"]:md5["dip"], "poz"]
        a_ = md5["cagr"] > malt["cagr"] and md5["cagr"] > mmev["cagr"]
        b_ = (md5["cagr"] >= malt["cagr"] - 0.01 and md5["maks_dusus"] >= 0.7 * malt["maks_dusus"]
              and md5["cagr"] > mmev["cagr"])
        satir.append({
            "varlik": v, "baslangic": D.index[0].date(), "bitis": D.index[-1].date(),
            "eksik_fiyat_gun": eksik_fiyat, "en_uzun_fiyat_boslugu": bosluk, "eksik_mevduat_gun": eksik_mev,
            "cagr_d5": md5["cagr"], "cagr_altut": malt["cagr"], "cagr_mevduat_teorik": mmev["cagr"],
            "maks_dusus_d5": md5["maks_dusus"], "d5_zirve": md5["zirve"].date(), "d5_dip": md5["dip"].date(),
            "d5_zirve_dip_varlikta": float(donem.mean()), "d5_zirve_dip_degisim": int(donem.diff().abs().sum()),
            "maks_dusus_altut": malt["maks_dusus"], "altut_zirve": malt["zirve"].date(), "altut_dip": malt["dip"].date(),
            "en_kotu_yil_d5": f'{md5["en_kotu_yil"]:.1%} ({md5["en_kotu_yil_ad"]})',
            "en_kotu_yil_altut": f'{malt["en_kotu_yil"]:.1%} ({malt["en_kotu_yil_ad"]})',
            "mev_fazla_d5": md5["mevduata_gore_bilesik_fazla"], "mev_fazla_altut": malt["mevduata_gore_bilesik_fazla"],
            "pozisyon_degisimi": int(D["degisim"].sum()), "varlikta_sure": float(D["poz"].mean()),
            "maliyet_etkisi_bilesik_cagr_puan": msiz["cagr"] - md5["cagr"],
            "birikimli_maliyet_orani_aritmetik": float(D["degisim"].sum() * c),
            "olcut_a": a_, "olcut_b": b_, "deger_katar": a_ or b_})
    T = pd.DataFrame(satir)
    T.to_csv(cikti, index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 40, "display.float_format", "{:.4f}".format):
        print(T.T)


if __name__ == "__main__":
    main(sys.argv[1])

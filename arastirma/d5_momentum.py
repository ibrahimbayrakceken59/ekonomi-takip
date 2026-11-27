"""D5: yalnızca alış yönlü 12 aylık momentum (ön kayıt: docs/deney_kaydi.md → D5).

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
    poz = sinyal.ffill().shift(1)                       # ertesi işlem günü uygulanır
    bas = poz.first_valid_index()
    f, m, r_v, poz = f.loc[bas:SON], m.loc[bas:SON], r_v.loc[bas:SON], poz.loc[bas:SON]
    degisim = poz.diff().abs().fillna(poz.iloc[0])      # ilk gün varlıktaysa giriş maliyeti
    c = maliyet_yuzde / 100
    r_d5 = poz * r_v + (1 - poz) * m - degisim * c
    r_alt = r_v.copy(); r_alt.iloc[0] -= c                # al-tut: tek giriş maliyeti
    return pd.DataFrame({"d5": r_d5, "altut": r_alt, "mevduat": m, "poz": poz, "degisim": degisim}), c


def metrik(r, mev=None):
    e = (1 + r).cumprod()
    yil = (r.index[-1] - r.index[0]).days / 365.25
    cagr = e.iloc[-1] ** (1 / yil) - 1
    dd = (e / e.cummax() - 1).min()
    yillik = (1 + r).groupby(r.index.year).prod() - 1
    out = {"cagr": cagr, "toplam": e.iloc[-1] - 1, "maks_dusus": dd, "en_kotu_yil": yillik.min(),
           "en_kotu_yil_ad": int(yillik.idxmin())}
    if mev is not None:
        em = (1 + mev).cumprod()
        out["mevduata_gore_bilesik_fazla"] = e.iloc[-1] / em.iloc[-1] - 1
    return out


def main(db):
    a = ayarlar()
    sonuc = analiz_et(Depo(db))
    satir = []
    for v, k in VARLIK.items():
        if k not in sonuc["fiyat"]:
            print("yok:", v); continue
        f = sonuc["fiyat"][k].dropna()
        f = f[f.index <= SON + pd.Timedelta(days=40)]
        m = gunluk_mevduat(sonuc["P"], f.index, a.get("mevduat_stopaj", 0.0))
        D, c = simule(f, m, a["maliyet_yuzde"].get(v, 0.2))
        D = D.dropna()
        md5, malt, mmev = metrik(D["d5"], D["mevduat"]), metrik(D["altut"], D["mevduat"]), metrik(D["mevduat"])
        a_ = md5["cagr"] > malt["cagr"] and md5["cagr"] > mmev["cagr"]
        b_ = (md5["cagr"] >= malt["cagr"] - 0.01 and md5["maks_dusus"] >= 0.7 * malt["maks_dusus"]
              and md5["cagr"] > mmev["cagr"])                  # düşüşler negatif: ≥ 0,7×(negatif) = daha küçük düşüş
        satir.append({
            "varlik": v, "baslangic": D.index[0].date(), "bitis": D.index[-1].date(),
            "cagr_d5": md5["cagr"], "cagr_altut": malt["cagr"], "cagr_mevduat": mmev["cagr"],
            "maks_dusus_d5": md5["maks_dusus"], "maks_dusus_altut": malt["maks_dusus"],
            "en_kotu_yil_d5": f'{md5["en_kotu_yil"]:.1%} ({md5["en_kotu_yil_ad"]})',
            "en_kotu_yil_altut": f'{malt["en_kotu_yil"]:.1%} ({malt["en_kotu_yil_ad"]})',
            "mev_fazla_d5": md5["mevduata_gore_bilesik_fazla"], "mev_fazla_altut": malt["mevduata_gore_bilesik_fazla"],
            "pozisyon_degisimi": int(D["degisim"].sum()), "varlikta_sure": float(D["poz"].mean()),
            "maliyet_etkisi_toplam": float(D["degisim"].sum() * c),
            "olcut_a": a_, "olcut_b": b_, "deger_katar": a_ or b_})
    T = pd.DataFrame(satir)
    T.to_csv("arastirma/d5_sonuc.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.float_format", "{:.3f}".format):
        print(T.T)


if __name__ == "__main__":
    main(sys.argv[1])

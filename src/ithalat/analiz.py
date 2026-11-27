"""Kategori taraması: Türkiye'nin ödediği ortalama ithalat fiyatı ile kaynakların dünyaya satış fiyatının karşılaştırılması.

Tanımlar ($/kg, 6 haneli gümrük kodu bazında):
  tr_bf        Türkiye'nin tüm dünyadan ortalama ithalat fiyatı (CIF, vergiler hariç)
  kaynak_bf    kaynak ülkenin tüm dünyaya ortalama ihracat fiyatı (FOB)
  inis         kaynak_bf x (1 + sigorta) + navlun: vergiler hariç Türkiye kapısı maliyeti
  vergi_payi   tr_bf / inis - 1: bu yoldan getirilen malın, Türkiye ortalamasına eşitlenmeden önce
               kaldırabileceği toplam gümrük + ilave vergi oranı. Gerçek vergi oranı bunun altındaysa fark kalır.
  araci_orani  Türkiye'nin Çin'e ödediği fiyat / Çin'in dünyaya ortalama satış fiyatı
Uyarı: kilo başı fiyat, aynı kod içindeki kalite farkını da içerir. Liste ancak aday üretir.
"""
import numpy as np
import pandas as pd

from . import adlar

DAMPING_RISKI = {"40", "54", "55", "64", "69", "72", "73"}  # Türkiye'nin Çin mallarına sık damping uyguladığı fasıllar


def _birim(df, ad):
    if df is None or df.empty:
        return pd.DataFrame(columns=[f"{ad}_deger", f"{ad}_kg"])
    d = df.copy()
    d["cmdCode"] = d["cmdCode"].astype(str).str.zfill(6)
    d["primaryValue"] = pd.to_numeric(d["primaryValue"], errors="coerce")
    d["netWgt"] = pd.to_numeric(d["netWgt"], errors="coerce")
    g = d.groupby("cmdCode").agg(deger=("primaryValue", "sum"), kg=("netWgt", "sum"))
    return g.rename(columns={"deger": f"{ad}_deger", "kg": f"{ad}_kg"})


def tablo(tr_dunya, tr_ortak, kaynak_ihr, cfg):
    f = cfg["filtre"]
    T = _birim(tr_dunya, "tr")
    if T.empty:
        return pd.DataFrame()
    aciklama = (tr_dunya.assign(cmdCode=tr_dunya["cmdCode"].astype(str).str.zfill(6))
                .drop_duplicates("cmdCode").set_index("cmdCode")["cmdDesc"])
    T["aciklama"] = aciklama.reindex(T.index)
    T = T[(T["tr_deger"] >= f["tr_ithalat_min_usd"]) & (T["tr_kg"] >= f["min_kg"])]
    T["tr_bf"] = T["tr_deger"] / T["tr_kg"]

    # Türkiye'nin ülke bazında ithalatı
    if tr_ortak is not None and not tr_ortak.empty:
        o = tr_ortak.copy()
        o["cmdCode"] = o["cmdCode"].astype(str).str.zfill(6)
        for kod in cfg["ithalat_ortaklari"]:
            b = _birim(o[o["partnerCode"].astype(int) == int(kod)], f"tr{kod}")
            T = T.join(b, how="left")

    # Kaynakların dünyaya satış fiyatı ve iniş maliyeti
    adaylar = []
    for kod, ad in cfg["kaynaklar"].items():
        b = _birim(kaynak_ihr.get(int(kod)), f"k{kod}")
        T = T.join(b, how="left")
        bf = T[f"k{kod}_deger"] / T[f"k{kod}_kg"]
        bf = bf.where((T[f"k{kod}_deger"] >= f["kaynak_ihracat_min_usd"]) & (T[f"k{kod}_kg"] > 0))
        T[f"k{kod}_bf"] = bf
        T[f"k{kod}_inis"] = bf * (1 + cfg.get("sigorta_orani", 0.005)) + cfg["navlun_usd_kg"].get(kod, 0.3)
        adaylar.append(kod)

    inis = T[[f"k{k}_inis" for k in adaylar]]
    var = inis.notna().any(axis=1)
    en = pd.Series(np.nan, index=T.index, dtype=object)
    if var.any():
        en[var] = inis[var].idxmin(axis=1).str.replace("_inis", "").str[1:]
    T["en_ucuz_kaynak"] = en
    T["inis"] = inis.min(axis=1, skipna=True)
    T["kaynak_bf"] = [T.at[i, f"k{k}_bf"] if isinstance(k, str) else np.nan for i, k in zip(T.index, T["en_ucuz_kaynak"])]
    T["vergi_payi"] = T["tr_bf"] / T["inis"] - 1
    T["potansiyel_fark_usd"] = T["tr_deger"] * (1 - T["inis"] / T["tr_bf"])

    if "tr156_deger" in T:
        T["tr_cinden_bf"] = T["tr156_deger"] / T["tr156_kg"]
        T["araci_orani"] = T["tr_cinden_bf"] / T.get("k156_bf")
        T["cin_payi"] = T["tr156_deger"] / T["tr_deger"]
    if "tr368_deger" in T:
        T["irak_payi"] = T["tr368_deger"] / T["tr_deger"]

    # en ucuz kaynaktan Türkiye'nin halihazırda aldığı pay (Türkiye o kaynaktan neredeyse almıyorsa fark kalite/teknik özellik farkı olabilir)
    T["kaynak_payi"] = [T.at[i, f"tr{k}_deger"] / T.at[i, "tr_deger"] if isinstance(k, str) and f"tr{k}_deger" in T and pd.notna(T.at[i, f"tr{k}_deger"])
                        else np.nan for i, k in zip(T.index, T["en_ucuz_kaynak"])]
    T["ad"] = [adlar.ad(i, a) for i, a in zip(T.index, T["aciklama"])]
    T["sepet"] = [adlar.sepet(a) for a in T["aciklama"]]
    T["insaat"] = [adlar.insaat(i) for i in T.index]
    T["damping_riski"] = [i[:2] in DAMPING_RISKI for i in T.index]
    fasil = cfg.get("duzenlemeye_tabi_fasillar", {})
    kodlar = cfg.get("duzenlemeye_tabi_kodlar", {})
    T["duzenleme"] = [kodlar.get(i) or fasil.get(i[:2]) for i in T.index]
    return T.replace([np.inf, -np.inf], np.nan)


def kisa_liste(T, cfg, en_az_vergi_payi=0.30, en_az_kaynak_payi=0.05):
    """Vergi ve navlundan önce en az %30 pay bırakan, düzenlemeye tabi olmayan, sepet olmayan ve Türkiye'nin
    o kaynaktan zaten en az %5 aldığı (yani kaynağın malı kabul görmüş) kategoriler; fark büyüklüğüne göre."""
    if T.empty:
        return T
    K = T[(T["vergi_payi"] >= en_az_vergi_payi) & T["duzenleme"].isna() & T["inis"].notna() & ~T["sepet"]
          & (T["kaynak_payi"].fillna(0) >= en_az_kaynak_payi)]
    return K.sort_values("potansiyel_fark_usd", ascending=False).head(cfg["filtre"]["kisa_liste"])


def araci_listesi(T, n=15):
    """Türkiye'nin Çin'den, Çin'in dünyaya ortalama fiyatından belirgin pahalı aldığı kategoriler."""
    if T.empty or "araci_orani" not in T:
        return T.iloc[0:0]
    A = T[(T["araci_orani"] >= 1.5) & (T.get("tr156_deger", 0) >= 1_000_000) & T["duzenleme"].isna() & ~T["sepet"]]
    return A.assign(fazla_odeme_usd=A["tr156_deger"] * (1 - 1 / A["araci_orani"])) \
            .sort_values("fazla_odeme_usd", ascending=False).head(n)

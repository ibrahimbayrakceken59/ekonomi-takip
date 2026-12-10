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
        return pd.DataFrame(columns=[f"{ad}_deger", f"{ad}_kg", f"{ad}_adet"])
    d = df.copy()
    d["cmdCode"] = d["cmdCode"].astype(str).str.zfill(6)
    d["primaryValue"] = pd.to_numeric(d["primaryValue"], errors="coerce")
    d["netWgt"] = pd.to_numeric(d["netWgt"], errors="coerce")
    d["adet"] = pd.to_numeric(d.get("qty"), errors="coerce").where(d.get("qtyUnitAbbr", pd.Series(index=d.index, dtype=object)).astype(str).str.lower().isin(["u", "pcs", "items", "n"]))
    g = d.groupby("cmdCode").agg(deger=("primaryValue", "sum"), kg=("netWgt", "sum"), adet=("adet", "sum"))
    g["adet"] = g["adet"].replace(0, np.nan)
    return g.rename(columns={"deger": f"{ad}_deger", "kg": f"{ad}_kg", "adet": f"{ad}_adet"})


def tablo(tr_dunya, tr_ortak, kaynak_ihr, cfg, cin_ortak=None, tr_ihr=None):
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

    # Aynı kaynak karşılaştırması: Türkiye'nin Çin'e ödediği (CIF) ile Avrupalı alıcıların Çin'e ödediği (Çin'in bildirdiği FOB).
    # Kaynak ve kalite seviyesi daha benzer olduğu için kategori karışımı etkisi azalır. Adet verisi varsa adet başı kullanılır.
    if cin_ortak is not None and not cin_ortak.empty and "tr156_deger" in T:
        c = cin_ortak.copy()
        c["cmdCode"] = c["cmdCode"].astype(str).str.zfill(6)
        avr = _birim(c[c["partnerCode"].astype(int).isin([276, 380])], "cin_avr")
        T = T.join(avr, how="left")
        kg_farki = (T["tr156_deger"] / T["tr156_kg"]) / (T["cin_avr_deger"] / T["cin_avr_kg"])
        adet_farki = (T["tr156_deger"] / T["tr156_adet"]) / (T["cin_avr_deger"] / T["cin_avr_adet"])
        # Adet başı fiyat yalnız iki tarafın adet başı ağırlığı benzerse (≤ 1,5 kat) kullanılır. Aksi hâlde aynı HS kodu içinde farklı
        # boyutta ürün alınıyordur (10 Ara 2026: Türkiye Çin'den ort. 16 t ekskavatör, Avrupa 1,9 t mini ekskavatör alıyordu; adet farkı 9,8×,
        # kilo farkı 1,14× idi) ve kilo başı fiyat karşılaştırılır.
        agirlik_orani = (T["tr156_kg"] / T["tr156_adet"]) / (T["cin_avr_kg"] / T["cin_avr_adet"])
        T["adet_agirlik_orani"] = agirlik_orani
        adet_gecerli = adet_farki.notna() & agirlik_orani.between(1 / 1.5, 1.5)
        T["avrupa_farki"] = adet_farki.where(adet_gecerli, kg_farki)
        T["avrupa_birim"] = np.where(adet_gecerli, "adet", "kg")
        T["tr_cinden_adet_fiyat"] = T["tr156_deger"] / T["tr156_adet"]
        T["avrupa_cinden_adet_fiyat"] = T["cin_avr_deger"] / T["cin_avr_adet"]
        T["tr_cinden_kg_fiyat"] = T["tr156_deger"] / T["tr156_kg"]
        T["avrupa_cinden_kg_fiyat"] = T["cin_avr_deger"] / T["cin_avr_kg"]
        T = T.replace([np.inf, -np.inf], np.nan)
    # Yerli üretim gücü: Türkiye bu kodda ithal ettiğinin en az %80'i kadar ihraç ediyorsa yurt içinde güçlü üretici vardır;
    # ucuz ithal mal yerli fiyatlarla yarışmakta zorlanır (ör. priz: kilo farkı ürün düzeyinde kayboluyor).
    if tr_ihr is not None and not tr_ihr.empty:
        T = T.join(_birim(tr_ihr, "trx")[["trx_deger"]], how="left")
        T["ihracat_orani"] = T["trx_deger"].fillna(0) / T["tr_deger"]
    else:
        T["ihracat_orani"] = np.nan
    T["yerli_guclu"] = T["ihracat_orani"] >= 0.8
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
          & (T["kaynak_payi"].fillna(0) >= en_az_kaynak_payi) & ~T["yerli_guclu"]]
    return K.sort_values("potansiyel_fark_usd", ascending=False).head(cfg["filtre"]["kisa_liste"])


def avrupa_listesi(T, n=15, esik=1.3):
    """Türkiye'nin aynı Çin malına, Almanya ve İtalya'daki alıcılardan belirgin fazla ödediği kategoriler.
    CIF-FOB farkı (navlun, sigorta) yaklaşık %5-10 olduğundan eşik 1,3 seçildi."""
    if T.empty or "avrupa_farki" not in T:
        return T.iloc[0:0]
    A = T[(T["avrupa_farki"] >= esik) & (T["tr156_deger"] >= 1_000_000) & (T["cin_avr_deger"] >= 5_000_000)
          & T["duzenleme"].isna() & ~T["sepet"]]
    return A.assign(fazla_odeme_usd=A["tr156_deger"] * (1 - 1 / A["avrupa_farki"])) \
            .sort_values("fazla_odeme_usd", ascending=False).head(n)


def araci_listesi(T, n=15):
    """Türkiye'nin Çin'den, Çin'in dünyaya ortalama fiyatından belirgin pahalı aldığı kategoriler."""
    if T.empty or "araci_orani" not in T:
        return T.iloc[0:0]
    A = T[(T["araci_orani"] >= 1.5) & (T.get("tr156_deger", 0) >= 1_000_000) & T["duzenleme"].isna() & ~T["sepet"]]
    return A.assign(fazla_odeme_usd=A["tr156_deger"] * (1 - 1 / A["araci_orani"])) \
            .sort_values("fazla_odeme_usd", ascending=False).head(n)

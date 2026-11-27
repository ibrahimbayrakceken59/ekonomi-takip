"""BM dünya ticaret veritabanı (UN Comtrade) bağlantısı. Anahtar yalnızca ortam değişkeninden okunur (COMTRADE_KEY)."""
import os
import time

import pandas as pd
import requests

URL = "https://comtradeapi.un.org/data/v1/get/C/A/HS"
SUTUNLAR = ["reporterCode", "partnerCode", "flowCode", "cmdCode", "cmdDesc", "primaryValue", "netWgt",
            "qty", "qtyUnitAbbr", "period"]


class AnahtarYok(RuntimeError):
    pass


def cek(reporter, partners, flow, yil, anahtar=None, oturum=None):
    """Yıllık, 6 haneli kod düzeyinde ticaret verisi. Dönüş: DataFrame (boş olabilir)."""
    anahtar = anahtar or os.environ.get("COMTRADE_KEY", "").strip()
    if not anahtar:
        raise AnahtarYok("COMTRADE_KEY tanımlı değil")
    p = {"reporterCode": str(reporter), "partnerCode": ",".join(str(x) for x in partners), "flowCode": flow,
         "period": str(yil), "cmdCode": "AG6", "includeDesc": "true", "partner2Code": "0",
         "customsCode": "C00", "motCode": "0"}
    s = oturum or requests
    for deneme in range(4):
        try:
            r = s.get(URL, params=p, headers={"Ocp-Apim-Subscription-Key": anahtar}, timeout=120)
            if r.status_code == 200:
                veri = r.json().get("data") or []
                df = pd.DataFrame(veri)
                if df.empty:
                    return pd.DataFrame(columns=SUTUNLAR)
                for c in SUTUNLAR:
                    if c not in df:
                        df[c] = None
                # toplam satırlar dışındakileri at (gümrük rejimi / taşıma şekli kırılımları çift sayım yaratır)
                for c, v in (("customsCode", "C00"), ("motCode", 0), ("partner2Code", 0)):
                    if c in df:
                        df = df[df[c].astype(str) == str(v)]
                return df[SUTUNLAR].copy()
            if r.status_code in (401, 403):
                raise AnahtarYok(f"anahtar reddedildi (HTTP {r.status_code})")
            print(f"UYARI: Comtrade HTTP {r.status_code}, yeniden denenecek")
        except requests.RequestException as e:
            print(f"UYARI: Comtrade bağlantı hatası: {type(e).__name__}")
        time.sleep(10 * (deneme + 1))
    return pd.DataFrame(columns=SUTUNLAR)


def son_yil(reporter, anahtar=None, adaylar=None, cek_fn=cek):
    """Verisi yayımlanmış en son yıl (önce geçen yıl, yoksa bir önceki)."""
    yil_simdi = pd.Timestamp.today().year
    for y in (adaylar or [yil_simdi - 1, yil_simdi - 2]):
        df = cek_fn(reporter, [0], "M", y, anahtar)
        if len(df) > 1000:
            return y, df
    return None, pd.DataFrame(columns=SUTUNLAR)

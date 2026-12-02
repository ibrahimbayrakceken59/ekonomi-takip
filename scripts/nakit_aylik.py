"""Aylık nakit karşılaştırması: 1 aylık vadeli mevduat (her ay yenilenen) vs para piyasası fonu (TLREF vekili, kalibre).
Kaynak: EVDS (TP.TRY.MT01 mevduat, TP.BISTTLREF.ORAN). Fon vekili = TLREF yıllık bileşik − KALIBRASYON.
Kalibrasyon 2 Aralık 2026'da TEFAS'ın herkese açık sayfasından okunan 52 fonun 1 yıllık medyanıyla yapıldı (%44,9 brüt;
aynı dönemde TLREF bileşik ≈ %46,9 → ≈2,0 puan). Kalibrasyon ara ara tarayıcıyla yeniden doğrulanmalı.
Stopaj tablosu scripts/kazanc/nakit_stopaj.py'deki MEV/PPF'den okunur; Resmî Gazete dedektörü değişiklik bildirirse oraya işlenir.
Sistem işlem yapmaz; bildirim bilgi amaçlıdır."""
import os, sys, datetime as dt
import pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "kazanc"))
from nakit_stopaj import MEV, PPF, seri
from ekotakip.connectors.evds import evds_cek
from ekotakip.bildirim import gonder

KALIBRASYON = 0.020
KLASOR = "data/nakit"; DEFTER = f"{KLASOR}/defter.csv"; os.makedirs(KLASOR, exist_ok=True)
bas = (dt.date.today() - dt.timedelta(days=60)).isoformat()
mv = evds_cek("TP.TRY.MT01", bas).dropna(); tl = evds_cek("TP.BISTTLREF.ORAN", bas).dropna()
r_m, r_t = mv.iloc[-1] / 100, tl.iloc[-1] / 100
bugun = pd.DatetimeIndex([pd.Timestamp(dt.date.today())])
st_m, st_f = float(seri(MEV, bugun).iloc[0]), float(seri(PPF, bugun).iloc[0])
mev_net = ((1 + r_m / 12) ** 12 - 1) * (1 - st_m)          # aylık yenileme, her ay stopaj (yaklaşık: yıllık bileşik × (1−stopaj))
fon_net = ((1 + r_t / 365) ** 365 - 1 - KALIBRASYON) * (1 - st_f)
fark = mev_net - fon_net
satir = {"tarih": dt.date.today().isoformat(), "mevduat_1ay_%": round(r_m * 100, 2), "mevduat_tarih": str(mv.index[-1].date()),
         "tlref_%": round(r_t * 100, 2), "stopaj_mev": st_m, "stopaj_fon": st_f, "mevduat_net_%": round(mev_net * 100, 2),
         "fon_net_%": round(fon_net * 100, 2), "fark_puan": round(fark * 100, 2)}
D = pd.read_csv(DEFTER) if os.path.exists(DEFTER) else pd.DataFrame()
D = pd.concat([D, pd.DataFrame([satir])], ignore_index=True); D.to_csv(DEFTER, index=False)
ust = "1 aylık mevduat" if fark > 0 else "para piyasası fonu"
metin = (f"Nakit karşılaştırması ({satir['tarih']})\n"
         f"• 1 aylık mevduat (EVDS ortalaması, {satir['mevduat_tarih']}): %{satir['mevduat_1ay_%']} → yıllık net ≈ %{satir['mevduat_net_%']} (stopaj %{st_m * 100:.1f})\n"
         f"• Para piyasası fonu (TLREF %{satir['tlref_%']}, kalibre vekil): yıllık net ≈ %{satir['fon_net_%']} (stopaj %{st_f * 100:.1f})\n"
         f"Daha yüksek net getiri: {ust}, fark ≈ {abs(fark) * 100:.1f} puan → 1 milyon TL için yılda ≈ {abs(fark) * 1e6:,.0f} TL.\n"
         f"Not: EVDS oranı yeni mevduatların ortalamasıdır; kendi bankanızın 32 günlük teklifini bu eşikle karşılaştırın. Fon günlük çıkış sağlar.")
print(metin); gonder(metin)

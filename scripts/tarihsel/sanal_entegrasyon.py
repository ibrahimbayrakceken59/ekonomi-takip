"""E-SANAL-1 uçtan uca entegrasyon testi (geçici klasör; kalıcı sanal defter ve v3'e dokunmaz). Çıktı: sonuc/sanal_test/
1) yapay v3 defteri: son tamamlanmış 4 s mumda BTC D20 long + ETH PB short (model seçti) → giriş yolu (OKX defter, ATR, boyut, Binance filtreleri)
2) 2 gün önce açılmış, stopu dar yapay pozisyonlar → 1 dk tarama, iz süren güncelleme, çıkış dolumu, OKX fonlaması
3) zorunlu değerlendirme → Binance perp arşivi eşliği, maliyet, sonsal karar yolu."""
import os, sys, json, time, subprocess, shutil, pandas as pd, numpy as np
O = "sonuc/sanal_test"; T = "/tmp/sanal_test"; shutil.rmtree(T, ignore_errors=True); os.makedirs(T); os.makedirs(O, exist_ok=True)
env = dict(os.environ, SANAL_BAYAT_SN="20000", SANAL_DIZIN=T, V3_DEFTER=f"{T}/v3.csv", PYTHONPATH="src", TELEGRAM_BOT_TOKEN="", BINANCE_TESTNET_KEY="")
now = time.time(); t4 = int(now // 14400 * 14400)
pd.DataFrame([dict(surum="v3.2", sinyal_ts=t4, sembol="BTC", aday="D20-4s-A-TR", yon=1, skor=0.1, secildi=True, fiyat_tespit=np.nan, atr_giris=np.nan),
              dict(surum="v3.2", sinyal_ts=t4, sembol="ETH", aday="PB-4s-A-TR", yon=-1, skor=0.1, secildi=True, fiyat_tespit=np.nan, atr_giris=np.nan)]).to_csv(f"{T}/v3.csv", index=False)
for dd_ in (T, f"{T}/oyn30"):
    os.makedirs(dd_, exist_ok=True)
    json.dump({"baslangic_ts": now - 3 * 86400, "cuzdan": 1000.0, "tepe_mtm": 1000.0, "durduruldu": False, "son_sinyal_ts": 0, "raporlanan": [], "son_mtm": 1000.0}, open(f"{dd_}/durum.json", "w"))
log = []
def calis(betik, **ek):
    r = subprocess.run([sys.executable, betik], env={**env, **ek}, capture_output=True, text=True, timeout=600)
    log.append(f"$ {betik}\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}"); return r.returncode
# gecikme sınırını aşmamak için sinyal son mumdan; bayat ise (mum > 1 s önce kapandıysa) yine de giriş yolunu test etmek için 2 s sonraki mumu bekleme yok:
calis("scripts/sanal_islem.py")
D = pd.read_csv(f"{T}/defter.csv"); log.append("GİRİŞ SONUCU:\n" + D[[c for c in ("sembol", "durum", "neden", "giris", "giris_orta", "giris_etki_bp", "stop", "stop_pct", "nominal", "miktar", "atr_okx") if c in D]].to_string())
log.append("P2 GİRİŞ:\n" + pd.read_csv(f"{T}/oyn30/defter.csv")[["sembol", "durum", "neden", "k", "sigma", "sigma_kaynak", "nominal", "risk"]].to_string())
# 2) geçmiş tarihli, dar stoplu yapay açık pozisyonlar (BTC long, SOL short) — 2 gün önce
geri = t4 - 12 * 14400; sat = []
for s, y in (("BTC", 1), ("SOL", -1)):
    import requests
    j = requests.get("https://www.okx.com/api/v5/market/history-candles", params=dict(instId=f"{s}-USDT-SWAP", bar="4H", after=str((geri + 14400) * 1000), limit=1), timeout=20).json()
    o = float(j["data"][0][1]); st = o * (1 - y * 0.01)
    sat.append(dict(surum="test", deney="TEST", sinyal_ts=geri, sembol=s, aday="D20-4s-A-TR", yon=y, durum="acik", neden="alindi", giris_ts=geri + 600, giris=o,
                    stop=st, stop_pct=0.01, uc=o, nominal=200.0, miktar=0.0, risk=2.0, son_mum4=geri, son_kontrol_ts=geri + 600, giris_mumu_bitis=geri + 14400,
                    giris_etki_bp=1.0, cuzdan_karar=1000.0, risk_usd=2.0))
D = pd.concat([D, pd.DataFrame(sat)], ignore_index=True); D.to_csv(f"{T}/defter.csv", index=False)
calis("scripts/sanal_islem.py")
D = pd.read_csv(f"{T}/defter.csv")
log.append("YÖNETİM/ÇIKIŞ SONUCU:\n" + D[[c for c in ("sembol", "durum", "giris", "stop", "uc", "cikis_temel", "cikis", "cikis_tip", "cikis_etki_bp", "cikis_maliyet_kaynak", "R", "R_kotumser", "fon_durum", "pnl", "cuzdan_sonra", "maliyet_usd", "stop_son", "veri") if c in D]].to_string())
calis("scripts/sanal_degerlendir.py", SANAL_DEGERLENDIR_ZORLA="1")
for f in os.listdir(T):
    if os.path.isfile(f"{T}/{f}"): shutil.copy(f"{T}/{f}", O)
open(f"{O}/log.txt", "w").write("\n\n".join(log)); print("\n\n".join(log)[-6000:])

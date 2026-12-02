"""Sistem sağlık bekçisi (1 Aralık 2026).
Her gün: (1) her otomatik işin son çalışması başarısız mı, (2) son başarılı çalışma beklenenden eski mi,
(3) veri dosyaları taze mi ve modül içi hata var mı. Sorun varsa Telegram'a TEK mesaj; yoksa yalnız pazartesi kısa özet.
GitHub'ın zamanlanmış işleri 5-6 saate kadar gecikebildiği için günlük işlerde eşik 36 saat."""
import os, io, csv, json, datetime as dt, requests

REPO = os.environ.get("GITHUB_REPOSITORY", "ibrahimbayrakceken59/ekonomi-takip")
GH = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}
SIMDI = dt.datetime.now(dt.timezone.utc)

# dosya, görünen ad, en fazla kaç saat önce başarılı çalışmış olmalı
ISLER = [("gunluk.yml", "Günlük rapor (makro)", 36), ("firsat.yml", "Fırsat radarı / raf", 36),
         ("kuresel.yml", "Küresel gözlem", 36), ("reverb.yml", "Reverb kalibrasyon", 36),
         ("golge.yml", "Gölge defter", 36), ("pencere.yml", "Akaryakıt penceresi", 8 * 24 + 12), ("halkarz_golge.yml", "Halka arz gölge kaydı", 36), ("nakit.yml", "Nakit aylık karşılaştırma", 33 * 24), ("sue.yml", "Kâr sürprizi aylık liste", 33 * 24),
         ("ithalat.yml", "İthalat taraması", 35 * 24)]

def gh(yol, **p):
    r = requests.get(f"https://api.github.com/repos/{REPO}/{yol}", headers=GH, params=p, timeout=60); r.raise_for_status(); return r.json()

def dosya(dal, yol):
    r = requests.get(f"https://api.github.com/repos/{REPO}/contents/{yol}", headers={**GH, "Accept": "application/vnd.github.raw"},
                     params={"ref": dal}, timeout=60)
    return r.text if r.ok else None

sorun, iyi = [], []
for f, ad, esik in ISLER:
    try:
        runs = gh(f"actions/workflows/{f}/runs", per_page=10, status="completed")["workflow_runs"]
    except Exception as e:
        sorun.append(f"{ad}: iş listesi okunamadı ({type(e).__name__})"); continue
    if not runs:
        sorun.append(f"{ad}: hiç tamamlanmış çalışma yok"); continue
    son = runs[0]
    basarili = [r for r in runs if r["conclusion"] == "success"]
    if son["conclusion"] not in ("success", "skipped", "cancelled"):
        sorun.append(f"{ad}: son çalışma BAŞARISIZ ({son['conclusion']}) — {son['html_url']}")
    if basarili:
        yas = (SIMDI - dt.datetime.fromisoformat(basarili[0]["updated_at"].replace("Z", "+00:00"))).total_seconds() / 3600
        if yas > esik: sorun.append(f"{ad}: son başarılı çalışma {yas:.0f} saat önce (eşik {esik} saat)")
        else: iyi.append(ad)
    else:
        sorun.append(f"{ad}: son 10 çalışmada hiç başarılı yok")

# Veri içeriği denetimleri
def son_tarih_kontrol(ad, dal, yol, kolon, gun_esik):
    t = dosya(dal, yol)
    if t is None: sorun.append(f"{ad}: {dal}/{yol} okunamadı"); return
    tarihler = [r[kolon] for r in csv.DictReader(io.StringIO(t)) if r.get(kolon)]
    if not tarihler: sorun.append(f"{ad}: {yol} boş"); return
    son = max(tarihler)[:10]; fark = (SIMDI.date() - dt.date.fromisoformat(son)).days
    if fark > gun_esik: sorun.append(f"{ad}: son kayıt {son} ({fark} gün önce)")

son_tarih_kontrol("Raf sepeti", "firsat-veri", "data/firsat/sepet.csv", "tarih", 2)
son_tarih_kontrol("Reverb", "reverb-veri", "data/reverb/toplamlar.csv", "tarih", 2)
son_tarih_kontrol("Gölge defter", "golge-veri", "data/golge/defter.csv", "tarih", 4)
sd = dosya("kuresel-veri", "data/kuresel/son_durum.txt")
if sd is None: sorun.append("Küresel gözlem: son_durum.txt okunamadı")
else:
    for satir in sd.splitlines():
        if "HATA" in satir: sorun.append(f"Küresel modül hatası: {satir.strip()[:160]}")

ozet = {"zaman": SIMDI.isoformat(timespec="minutes"), "sorunlar": sorun, "saglikli_isler": iyi}
print(json.dumps(ozet, ensure_ascii=False, indent=1))
tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
metin = None
if sorun:
    metin = "🩺 Sistem bekçisi: dikkat gereken durum\n" + "\n".join(f"• {s}" for s in sorun)
elif SIMDI.astimezone(dt.timezone(dt.timedelta(hours=3))).weekday() == 0:
    metin = f"✅ Sistem bekçisi: {len(iyi)} otomatik işin hepsi sağlıklı, veriler taze."
if metin and tok and chat:
    requests.post(f"https://api.telegram.org/bot{tok}/sendMessage", data={"chat_id": chat, "text": metin}, timeout=30)

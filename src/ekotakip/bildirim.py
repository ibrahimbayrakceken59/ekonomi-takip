"""Telegram bildirimi. TELEGRAM_BOT_TOKEN ve TELEGRAM_CHAT_ID tanımlı değilse mesajlar sadece rapor klasörüne yazılır.
Gönderim hatası sistemi durdurmaz: 3 kez denenir, olmazsa hata kaydedilip devam edilir."""
import os, time, requests
from . import RAPOR


def _env():
    return os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT_ID", "").strip()


def _kaydet(metin):
    RAPOR.mkdir(exist_ok=True)
    with open(RAPOR / "son_mesajlar.txt", "a", encoding="utf-8") as f:
        f.write(metin + "\n\n" + "=" * 40 + "\n")


def _dene(fn, ad):
    son = None
    for deneme in range(3):
        try:
            r = fn()
            if r.status_code == 200:
                return True
            son = f"HTTP {r.status_code}: {r.text[:200]}"
            if r.status_code in (400, 401, 403, 404):
                break                                   # yanlış token/chat id: tekrar denemenin anlamı yok
        except requests.RequestException as e:
            son = f"{type(e).__name__}: {e}"
        time.sleep(5 * (deneme + 1))
    print(f"UYARI: Telegram {ad} gönderilemedi ({son}). Sistem çalışmaya devam ediyor.")
    _kaydet(f"[GÖNDERİLEMEDİ: {ad}] {son}")
    return False


def gonder(metin):
    _kaydet(metin)
    tok, chat = _env()
    if not tok or not chat:
        return False
    ok = True
    for parca in [metin[i:i + 3900] for i in range(0, len(metin), 3900)]:
        ok &= _dene(lambda: requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                                          data={"chat_id": chat, "text": parca, "disable_web_page_preview": True},
                                          timeout=30), "mesaj")
    return ok


def dosya_gonder(yol, aciklama=""):
    tok, chat = _env()
    if not tok or not chat:
        return False

    def gonderim():
        with open(yol, "rb") as f:
            return requests.post(f"https://api.telegram.org/bot{tok}/sendDocument",
                                 data={"chat_id": chat, "caption": aciklama[:1000]},
                                 files={"document": ("panel.html", f, "text/html")}, timeout=120)
    return _dene(gonderim, "panel dosyası")

"""Telegram bildirimi. TELEGRAM_BOT_TOKEN ve TELEGRAM_CHAT_ID tanımlı değilse mesajlar sadece rapor klasörüne yazılır."""
import os, requests
from . import RAPOR

def _env():
    return os.environ.get("TELEGRAM_BOT_TOKEN", ""), os.environ.get("TELEGRAM_CHAT_ID", "")

def gonder(metin):
    RAPOR.mkdir(exist_ok=True)
    with open(RAPOR / "son_mesajlar.txt", "a", encoding="utf-8") as f:
        f.write(metin + "\n\n" + "=" * 40 + "\n")
    tok, chat = _env()
    if not tok or not chat:
        return False
    for parca in [metin[i:i + 3900] for i in range(0, len(metin), 3900)]:
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                          data={"chat_id": chat, "text": parca, "disable_web_page_preview": True}, timeout=30)
        r.raise_for_status()
    return True

def dosya_gonder(yol, aciklama=""):
    tok, chat = _env()
    if not tok or not chat:
        return False
    with open(yol, "rb") as f:
        r = requests.post(f"https://api.telegram.org/bot{tok}/sendDocument",
                          data={"chat_id": chat, "caption": aciklama[:1000]}, files={"document": f}, timeout=60)
    r.raise_for_status()
    return True

"""Telegram gönderimi. Token yoksa mesaj sadece rapor klasörüne yazılır; hata sistemi durdurmaz."""
import os
import time

import requests

from . import RAPOR


def gonder(metin):
    RAPOR.mkdir(parents=True, exist_ok=True)
    with open(RAPOR / "son_mesajlar.txt", "a", encoding="utf-8") as f:
        f.write(metin + "\n\n" + "=" * 40 + "\n")
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not tok or not chat:
        return False
    for parca in [metin[i:i + 3900] for i in range(0, len(metin), 3900)]:
        for deneme in range(3):
            try:
                r = requests.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                                  data={"chat_id": chat, "text": parca, "disable_web_page_preview": "true"}, timeout=20)
                if r.status_code == 200:
                    break
                if r.status_code in (400, 401, 403, 404):
                    print(f"UYARI: Telegram HTTP {r.status_code}")
                    return False
            except requests.RequestException:
                pass
            time.sleep(5 * (deneme + 1))
    return True

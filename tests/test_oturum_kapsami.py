"""Eleştiri 2026-12-06 önemli 2: her sicil kaydı, bir oturum dosyasının `sicil_kayitlari` listesinde olmalı.
Kapsam: kayıt zamanı 2026-12-06T00:00Z ve sonrası (eskiler geriye dönük dosyalarla kapatıldı, istisna). Korunmayan test."""
import glob, json, os, re

KOK = os.path.join(os.path.dirname(__file__), "..")
BASLANGIC = "2026-12-06T00:00"


def _oturum_kimlikleri():
    k = set()
    for p in glob.glob(os.path.join(KOK, "docs", "oturumlar", "*.md")):
        m = re.search(r"^sicil_kayitlari:\s*(\[.*?\])\s*$", open(p, encoding="utf-8").read(), re.M)
        if m: k |= set(json.loads(m.group(1)))
    return k


def test_yeni_sicil_kayitlari_oturum_dosyasinda():
    kim = _oturum_kimlikleri()
    eksik = []
    for satir in open(os.path.join(KOK, "data", "kazanc", "sicil.jsonl"), encoding="utf-8"):
        r = json.loads(satir)
        if r.get("kayit_zamani", "") >= BASLANGIC and r["id"] not in kim:
            eksik.append(r["id"])
    assert not eksik, f"oturum dosyasında olmayan sicil kayıtları: {eksik}"


def test_push_oncesi_satiri():
    """Eleştiri 2026-12-11 küçük 3: 2026-12-12 ve sonrası oturum dosyaları push_oncesi.sh çıktısını yazar."""
    eksik = []
    for p in glob.glob(os.path.join(KOK, "docs", "oturumlar", "*.md")):
        ad = os.path.basename(p)
        if ad[:10] >= "2026-12-12" and "push_oncesi.sh" not in open(p, encoding="utf-8").read():
            eksik.append(ad)
    assert not eksik, f"push_oncesi.sh satırı olmayan oturum dosyaları: {eksik}"

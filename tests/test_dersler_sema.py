"""Eleştiri 2026-12-11 küçük 1: her ders kaydında zorunlu alanlar dolu (korunmayan test)."""
import json, os

ZORUNLU = ["id", "aile", "kanit", "mekanizma_inanci", "gerceklestirme_inanci", "ders", "kural", "acik_soru"]


def test_ders_alanlari():
    yol = os.path.join(os.path.dirname(__file__), "..", "data", "kazanc", "dersler.jsonl")
    eksik, kimlik = [], []
    for satir in open(yol, encoding="utf-8"):
        if not satir.strip():
            continue
        d = json.loads(satir); kimlik.append(d.get("id"))
        for a in ZORUNLU:
            if a not in d or (a in ("id", "aile", "ders", "kural") and not str(d[a]).strip()):
                eksik.append((d.get("id"), a))
    assert not eksik, f"eksik ders alanları: {eksik}"
    assert len(kimlik) == len(set(kimlik)), "yinelenen ders kimliği"

"""Araştırma sicili ve test kuralları için teknik koruma (protokol metnine ek).
1) LORD++/hakem kodu config/sicil_kilit.json'daki parmak iziyle aynı olmalı; değişiklik ancak gerekçeli yeni kayıtla.
2) ONCEKI_SICIL ortam değişkeni verilirse (CI: bir önceki commit'teki sicil): hiçbir kayıt silinemez; sonuçlanmış kayıt değişemez;
   'kayitli' kayıtta mevcut alanlar değişemez (yalnız sonuçlandırma alanları eklenebilir)."""
import hashlib, json, os
from pathlib import Path
KOK = Path(__file__).resolve().parents[1]
def test_test_kurallari_muhurlu():
    k = json.loads((KOK / "config/sicil_kilit.json").read_text(encoding="utf-8"))
    son = k["gecmis"][-1]
    assert son["parmak_izi"] == k["parmak_izi"] and len(son.get("gerekce", "")) >= 20
    for f, h in k["parmak_izi"].items():
        assert hashlib.sha256((KOK / f).read_bytes()).hexdigest() == h, f"{f} değişti: test kuralları ancak sicil_kilit.json'a gerekçeli kayıtla değiştirilebilir"
def _oku(yol):
    return {x["id"]: x for x in (json.loads(l) for l in Path(yol).read_text(encoding="utf-8").splitlines() if l.strip())}
def test_sicil_yalniz_ileri_yazilir():
    onceki_yol = os.environ.get("ONCEKI_SICIL")
    if not onceki_yol or not Path(onceki_yol).exists():
        return
    once, simdi = _oku(onceki_yol), _oku(KOK / "data/kazanc/sicil.jsonl")
    for i, a in once.items():
        assert i in simdi, f"sicilden kayıt silinmiş: {i}"
        b = simdi[i]
        if a.get("durum") != "kayitli":
            assert a == b, f"sonuçlanmış kayıt değiştirilmiş: {i}"
        else:
            for alan, deger in a.items():
                if alan == "durum": continue
                assert b.get(alan) == deger, f"kayıtlı testin ön kayıt alanı değiştirilmiş: {i}.{alan}"

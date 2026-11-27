"""SAKLI TEST KİLİDİ: Ocak 2027 saklı testinden önce model parametreleri dondurulmuştur.
Bu test, dondurulmuş parametreler değişirse başarısız olur. Bilinçli bir değişiklik gerekiyorsa
config/kilit.json güncellenir ve 'gecmis' listesine gerekçe yazılır (sessiz değişiklik imkânsız olsun diye)."""
import hashlib
import json
from pathlib import Path

import yaml

KOK = Path(__file__).resolve().parents[1]
KAYNAKLAR = ["src/ekotakip/sinyal.py", "src/ekotakip/test_motoru.py", "src/ekotakip/analiz.py",
             "src/ekotakip/teknik.py", "src/firsat/skor.py", "src/firsat/raf.py", "docs/on_kayit_2027_01.md"]


def parmak_izi():
    S = yaml.safe_load((KOK / "config/settings.yaml").read_text(encoding="utf-8"))
    from ekotakip.sinyal import W
    F = yaml.safe_load((KOK / "config/firsat_temalar.yaml").read_text(encoding="utf-8"))
    dondurulan = {
        "settings": {k: S.get(k) for k in ("sinyal", "teknik", "ufuklar", "yayin_gecikmesi_gun",
                                           "maliyet_yuzde", "mevduat_stopaj", "islem_gecikmesi_gun")},
        "agirliklar": W,
        "firsat_esik": {k: v for k, v in F["esik"].items() if k in ("pencere_gun", "gecmis_gun", "olusuyor",
                                                                    "guclu", "genislik", "raf_acik", "raf_fiyatlandi")},
    }
    # karar ve ölçüm mantığını taşıyan kaynak dosyalar: içerikleri de parmak izine girer
    for f in KAYNAKLAR:
        dondurulan["kaynak:" + f] = hashlib.sha256((KOK / f).read_bytes()).hexdigest()
    return hashlib.sha256(json.dumps(dondurulan, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


def test_dondurulmus_parametreler_degismedi():
    kilit = json.loads((KOK / "config/kilit.json").read_text(encoding="utf-8"))
    son = kilit["gecmis"][-1]
    assert son.get("parmak_izi") == kilit["parmak_izi"], "kilit.json: son geçmiş kaydı güncel parmak izine ait olmalı"
    assert len(son.get("gerekce", "").strip()) >= 20, "kilit.json: değişiklik gerekçesi yazılmalı"
    assert parmak_izi() == kilit["parmak_izi"], (
        "Dondurulmuş model parametreleri değişti. Saklı test disiplini gereği bu değişiklik ancak "
        "config/kilit.json güncellenip gerekçesi yazılarak yapılabilir.")

"""K-KISA-1 P1-H bekletme verisi, yarı b (ön kayıt: docs/on_kayit_kisa_2026_12.md §P1-H; sicil K-KISA-1-P1H).
Gün kuralı önceden sabit: 2026 Temmuz–Kasım, her ayın 1,5,9,13,17,21,25,29'u (40 gün); a = tek sıralılar, b = çift sıralılar."""
import os, runpy
os.environ["PM_GUNLER"] = "2026-07-05,2026-07-13,2026-07-21,2026-07-29,2026-08-05,2026-08-13,2026-08-21,2026-08-29,2026-09-05,2026-09-13,2026-09-21,2026-09-29,2026-10-05,2026-10-13,2026-10-21,2026-10-29,2026-11-05,2026-11-13,2026-11-21,2026-11-29"
os.environ["PM_CIKTI"] = "sonuc/pmh"
runpy.run_path(os.path.join(os.path.dirname(__file__), "pm_kesif.py"), run_name="__main__")

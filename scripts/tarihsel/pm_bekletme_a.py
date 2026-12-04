"""K-KISA-1 P1-H bekletme verisi, yarı a (ön kayıt: docs/on_kayit_kisa_2026_12.md §P1-H; sicil K-KISA-1-P1H).
Gün kuralı önceden sabit: 2026 Temmuz–Kasım, her ayın 1,5,9,13,17,21,25,29'u (40 gün); a = tek sıralılar, b = çift sıralılar."""
import os, runpy
os.environ["PM_GUNLER"] = "2026-07-01,2026-07-09,2026-07-17,2026-07-25,2026-08-01,2026-08-09,2026-08-17,2026-08-25,2026-09-01,2026-09-09,2026-09-17,2026-09-25,2026-10-01,2026-10-09,2026-10-17,2026-10-25,2026-11-01,2026-11-09,2026-11-17,2026-11-25"
os.environ["PM_CIKTI"] = "sonuc/pmh"
runpy.run_path(os.path.join(os.path.dirname(__file__), "pm_kesif.py"), run_name="__main__")

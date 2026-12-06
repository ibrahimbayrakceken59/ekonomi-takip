"""E-HIZ-3 duman testi: deney öncesi bir pencerede (5 Ara 16–20 UTC) betiğin uçtan uca çalıştığını doğrular.
Yalnız işletim sayıları yazılır (çağrı, coin, satır); getiri hesaplanır ama gösterilmez/kaydedilmez. Çıktı: sonuc/hiz3_duman/log.txt"""
import os, sys, io, contextlib
os.environ.update(HIZ3_T0="2026-12-05T16:00Z", HIZ3_NPEN="1", HIZ3_DUMAN="1", HIZ3_DIZIN="/tmp/hiz3_duman")
sys.path.insert(0, "scripts"); import hiz3
O = "sonuc/hiz3_duman"; os.makedirs(O, exist_ok=True)
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    try: hiz3.main()
    except Exception as e:
        import traceback; traceback.print_exc(file=buf)
satirlar = [l for l in buf.getvalue().splitlines() if not l.startswith("E-HIZ-3 ")]
open(f"{O}/log.txt", "w").write("\n".join(satirlar)); print("\n".join(satirlar))

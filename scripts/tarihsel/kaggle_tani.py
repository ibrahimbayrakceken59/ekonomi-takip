"""Kaggle indirme tanısı (sonuç üretmez)."""
import subprocess, pathlib
S = pathlib.Path("sonuc"); S.mkdir(exist_ok=True); o = []
for ad, cmd in [("olist_indir", ["kaggle", "datasets", "download", "olistbr/brazilian-ecommerce", "-f", "olist_orders_dataset.csv", "-p", "/tmp/k"]),
                ("m5_tek_dosya", ["kaggle", "competitions", "download", "-c", "m5-forecasting-accuracy", "-f", "calendar.csv", "-p", "/tmp/k"]),
                ("m5_liste", ["kaggle", "competitions", "list", "-s", "m5-forecasting"]),
                ("surum", ["kaggle", "--version"])]:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    o.append(f"{ad}: çıkış {r.returncode} | {r.stdout.strip()[-300:]} | {r.stderr.strip()[-300:]}")
(S / "kaggle_tani.txt").write_text("\n".join(o) + "\n"); print("\n".join(o))

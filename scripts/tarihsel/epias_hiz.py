"""EPİAŞ yanıt süresi tanısı (sonuç üretmez)."""
import os, time, requests, pathlib
S = pathlib.Path("sonuc"); S.mkdir(exist_ok=True); o = []
t = requests.post("https://giris.epias.com.tr/cas/v1/tickets", data={"username": os.environ["EPIAS_KULLANICI"], "password": os.environ["EPIAS_SIFRE"]}, headers={"Accept": "text/plain"}, timeout=60).text.strip()
U = "https://seffaflik.epias.com.tr/electricity-service/v1/consumption/data/realtime-consumption"
for bas, bit in [("2016-01-01", "2016-01-01"), ("2016-01-01", "2016-01-07"), ("2021-03-01", "2021-03-07"), ("2025-06-01", "2025-06-30"), ("2024-01-01", "2024-12-31")]:
    t0 = time.time()
    try:
        r = requests.post(U, json={"startDate": f"{bas}T00:00:00+03:00", "endDate": f"{bit}T00:00:00+03:00"}, headers={"TGT": t}, timeout=200)
        o.append(f"{bas}..{bit}: {r.status_code} {time.time()-t0:.1f}s satır={len(r.json().get('items', [])) if r.ok else r.text[:150]}")
    except Exception as e:
        o.append(f"{bas}..{bit}: HATA {type(e).__name__} {time.time()-t0:.1f}s")
(S / "epias_hiz.txt").write_text("\n".join(o) + "\n"); print("\n".join(o))

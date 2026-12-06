"""E-HIZ-3 duman testi: deney öncesi bir pencerede (5 Ara 16–20 UTC) betiğin uçtan uca çalıştığını ve süresini doğrular.
Yalnız işletim sayıları yazılır (çağrı, coin, satır, süre); getiri gösterilmez. 20 dk bütçe: aşılırsa o ana kadarki ilerleme yazılır.
Çıktı: sonuc/hiz3_duman/log.txt"""
import os, sys, io, signal, time, traceback
os.environ.update(HIZ3_T0="2026-12-05T16:00Z", HIZ3_NPEN="1", HIZ3_DUMAN="1", HIZ3_DIZIN="/tmp/hiz3_duman")
sys.path.insert(0, "scripts"); import hiz3
O = "sonuc/hiz3_duman"; os.makedirs(O, exist_ok=True)
t0 = time.time(); satir = []
def log(x):
    x = str(x)
    if not x.startswith("E-HIZ-3 ") and "Birincil" not in x and "%" not in x: satir.append(f"[{time.time()-t0:5.0f}s] {x}")
    open(f"{O}/log.txt", "w").write("\n".join(satir)); sys.__stdout__.write(x + "\n"); sys.__stdout__.flush()
import builtins; builtins.print = lambda *a, **k: log(" ".join(map(str, a)))
def butce(*_): log(f"BÜTÇE AŞILDI (20 dk): çağrı {hiz3.CAGRI}"); os._exit(0)
signal.signal(signal.SIGALRM, butce); signal.alarm(20 * 60)
# ilerleme: aday işleme sırasında her 200 çağrıda bir
_al = hiz3.al
def al(y, p):
    r = _al(y, p)
    if hiz3.CAGRI["n"] % 500 == 0: log(f"ilerleme: çağrı {hiz3.CAGRI['n']} ({y.split('/')[-1]})")
    return r
hiz3.al = al
try: hiz3.main()
except Exception: log(traceback.format_exc())
log(f"bitti, toplam çağrı {hiz3.CAGRI}")

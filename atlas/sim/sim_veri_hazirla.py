"""ATLAS simülasyon verisi: K-REJİM-1b aday sinyalleri (ileriye yürüyen model tahminiyle) + saatlik vadeli kapanışlar → tarayıcı motoru için ikili dosyalar.
Girdi (yerel, K-REJİM-1b çıktısı): /tmp/rejim1b/sinyaller.parquet, /tmp/tk/kripto/perp_1h.parquet, /tmp/ek/perp_1h.parquet.
Çıktı: atlas/web/public/sim/{sinyal.bin, kapanis.bin, meta.json} + atlas/web/src/sim/referans_sonuclar.json (Python referans motorunun sonuçları; TS testi bunlarla karşılaştırır).
Kapanış serisi K-REJİM'deki SER ile aynı yolla kurulur (saatlik ızgara, ileri doldurma)."""
import hashlib, json, os, sys, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
import motor_referans as M

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(KOK, "atlas", "web", "public", "sim"); os.makedirs(OUT, exist_ok=True)
SIN = os.environ.get("SIM_SINYAL", "/tmp/rejim1b/sinyaller.parquet")
PERP = ["/tmp/tk/kripto/perp_1h.parquet", "/tmp/ek/perp_1h.parquet"]
MOTOR_SURUM = "1b-portfoy v1 (K-REJİM-1b portfoy(), MTM saatlik; atlas/sim/motor_referans.py)"

S = pd.read_parquet(SIN)
S = S[S.tahmin.notna()].reset_index(drop=True)          # 1b'deki W: özgün satır sırası korunur
STRAT = sorted(S.strat.unique()); SEM = sorted(S.sembol.unique())
p = pd.concat([pd.read_parquet(x, columns=["acilis_zamani", "kapanis", "sembol"]) for x in PERP])
t = p.acilis_zamani.astype("int64").to_numpy(); p["t"] = np.where(t > 1e14, t // 10**6, t // 1000) // 3600 * 3600
CL = {}
for s, g in p.groupby("sembol"):
    if s not in SEM: continue
    g = g.drop_duplicates("t").set_index("t").sort_index()
    g = g.reindex(np.arange(g.index[0], g.index[-1] + 3600, 3600)).ffill()
    CL[s] = (g.index.to_numpy().astype(np.int64), g.kapanis.astype(float).to_numpy())

# --- sinyal ikili dosyası (sütun sütun, küçük-endian) ---
n = len(S)
kol = [("t_giris", "u4", S.t_giris.astype(np.uint32)), ("t_cikis", "u4", S.t_cikis.astype(np.uint32)),
       ("strat", "u1", S.strat.map({v: i for i, v in enumerate(STRAT)}).astype(np.uint8)),
       ("sembol", "u1", S.sembol.map({v: i for i, v in enumerate(SEM)}).astype(np.uint8)),
       ("yon", "i1", S.yon.astype(np.int8)), ("stop_pct", "f8", S.stop_pct.astype(np.float64)), ("E", "f8", S.E.astype(np.float64)),
       ("brut", "f8", S.brut.astype(np.float64)), ("fon", "f8", S.fon.astype(np.float64)), ("mal", "f8", S.mal.astype(np.float64)),
       ("tahmin", "f8", S.tahmin.astype(np.float64)), ("R", "f8", S.R.astype(np.float64))]
# hizalama: f8 sütunları 8'in katı ofsette başlasın
bayt, yerlesim, ofs = bytearray(), [], 0
for ad, tip, v in kol:
    a = np.ascontiguousarray(v.to_numpy(), dtype=np.dtype(tip).newbyteorder("<"))
    hiz = np.dtype(tip).itemsize
    if ofs % 8 and hiz == 8: pad = 8 - ofs % 8; bayt += b"\0" * pad; ofs += pad
    yerlesim.append({"ad": ad, "tip": tip, "ofset": ofs}); bayt += a.tobytes(); ofs += a.nbytes
open(f"{OUT}/sinyal.bin", "wb").write(bayt)
# --- kapanış ikili dosyası: tek ortak saat ızgarası, eksik = NaN ---
t0 = min(v[0][0] for v in CL.values()); t1 = max(v[0][-1] for v in CL.values())
SAAT0 = int(pd.Timestamp("2023-07-01").value // 10**9); ARALIK = int(pd.Timestamp("2026-12-01").value // 10**9)
t0 = max(t0, SAAT0 - 86400 * 2)
saat = np.arange(t0, t1 + 3600, 3600)
mat = np.full((len(SEM), len(saat)), np.nan)
for i, s in enumerate(SEM):
    ti, cc = CL[s]; m = (ti >= t0)
    mat[i, ((ti[m] - t0) // 3600).astype(int)] = cc[m]
open(f"{OUT}/kapanis.bin", "wb").write(mat.astype("<f8").tobytes())
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
meta = {"motor_surum": MOTOR_SURUM, "veri_surum": sha(f"{OUT}/sinyal.bin")[:12] + "-" + sha(f"{OUT}/kapanis.bin")[:12],
        "kaynak": {"sinyaller": SIN, "sinyaller_sha256_16": sha(SIN)[:16], "perp": PERP, "perp_sha256_16": [sha(x)[:16] for x in PERP]},
        "n": n, "stratlar": STRAT, "semboller": SEM, "kolonlar": yerlesim, "saat0": int(t0), "saat_n": int(len(saat)),
        "mtm_saat0": SAAT0, "mtm_saat1": ARALIK + 86400 * 30, "aralik_t0": int(S.t_giris.min()), "aralik_t1": ARALIK,
        "tur": "tarihsel", "uyari": ("Tarihsel geriye dönük simülasyon. Model tahmini ileriye yürüyen (aylık yeniden eğitim) ama aday kümesi ve model tasarımı "
                                     "2025–26 sonuçları görüldükten sonra seçildi (eleştiri 2026-12-06-2 önemli 1): 2025–26 kısmı gerçek OOS kanıtı değildir."),
        "desteklenmeyen": {"gecikme": "Giriş gecikmesi motor tarafından desteklenmiyor (sinyaller mum açılışında giriş varsayar).",
                           "likidasyon": "Likidasyon modellenmiyor; nominal tavanı (varsayılan 3×) dışında kaldıraç kısıtı yok."}}
json.dump(meta, open(f"{OUT}/meta.json", "w"), ensure_ascii=False, indent=1)

# --- referans sonuçlar (TS testi için) ---
SENARYO = {"1b_secilen": {}, "1b_filtresiz": {"secim": False}, "1b_maliyet_1_5": {"mal_kat": 1.5}, "1b_maliyet_2": {"mal_kat": 2.0},
           "fonsuz": {"fon": False}, "trend4_10k": {"stratlar": ["D20-4s-A-TR", "D55-4s-A-TR", "EMAX-4s-A-TR", "PB-4s-A-TR"], "bas": 10000.0},
           "risk05_top10": {"risk": 0.005, "top": 0.10, "yon": 0.06}, "tau01_6coin": {"tau": 0.1, "semboller": ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT"]},
           "2025_sonrasi": {"t0": int(pd.Timestamp("2025-01-01").value // 10**9)}}
ref = {}
for ad, pr in SENARYO.items():
    r, A, e = M.portfoy(S, CL, pr, SAAT0, ARALIK + 86400 * 30)
    saat_ = np.arange(SAAT0, ARALIK + 86400 * 30, 3600)
    r["mtm_aralik_sonu"] = float(e[saat_ < ARALIK][-1])     # 1b raporunun "1.000 $ → X $" tanımı: 1 Ara 2026 öncesi son saatin MTM'i
    ref[ad] = {"parametre": pr, **r, "ilk_islem": A.head(3)[["tg", "sembol", "nom", "net"]].to_dict("records")}
    print(f"{ad}: son {r['son']:.4f} mtm_aralik {r['mtm_aralik_sonu']:.2f} n {r['n']} dd {r['dd']:.5f} neden {r['neden']}")
json.dump({"motor_surum": MOTOR_SURUM, "veri_surum": meta["veri_surum"], "senaryolar": ref}, open(os.path.join(KOK, "atlas", "web", "src", "sim", "referans_sonuclar.json"), "w"),
          indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print("boyut", os.path.getsize(f"{OUT}/sinyal.bin") // 1024, "KB", os.path.getsize(f"{OUT}/kapanis.bin") // 1024, "KB")

"""E-SANAL-1 günlük Telegram özeti (21:00 TSİ) ve telefon paneli. YALNIZ OKUR; strateji ve deney kurallarına dokunmaz.
Kullanım: python scripts/sanal_ozet.py gunluk   → Telegram'a günlük özet
          python scripts/sanal_ozet.py panel    → data/sanal_islem/README.md + panel/sermaye.png (GitHub'da, özel depo erişimiyle görüntülenir)"""
import json, os, sys, time, datetime as dt, numpy as np, pandas as pd, requests
from sanal import metin as T
try:
    from ekotakip import bildirim
except Exception:
    bildirim = None
KOK = os.environ.get("SANAL_DIZIN", "data/sanal_islem")
PORT = [("P1", KOK, "sabit k=1, karar portföyü"), ("P2-OYN30", f"{KOK}/oyn30", "oynaklık hedefi %30, üst 1,4×, izleme")]
TSI = dt.timezone(dt.timedelta(hours=3)); S = requests.Session()


def ok_csv(y): return pd.read_csv(y) if os.path.exists(y) and os.path.getsize(y) > 0 else pd.DataFrame()


def yukle(d):
    return ok_csv(f"{d}/defter.csv"), (json.load(open(f"{d}/durum.json")) if os.path.exists(f"{d}/durum.json") else {}), ok_csv(f"{d}/anlik.csv")


def fiyatlar(semboller):
    out = {}
    for s in semboller:
        for _ in range(3):
            try:
                j = S.get("https://www.okx.com/api/v5/public/mark-price", params=dict(instType="SWAP", instId=f"{s}-USDT-SWAP"), timeout=15).json()
                out[s] = float(j["data"][0]["markPx"]); break
            except Exception:
                time.sleep(1)
    return out


def ozetler(simdi):
    V = [(a, yukle(d), acik) for a, d, acik in PORT]
    sem = set()
    for _, (D, _, _), _ in V:
        if len(D) and "durum" in D: sem |= set(D[D.durum == "acik"].sembol)
    fy = fiyatlar(sorted(sem))
    return [T.portfoy_ozet(a, ac, D, du, A, fy, simdi) for a, (D, du, A), ac in V], V


def gunluk():
    hedef = dt.datetime.now(dt.timezone.utc).replace(hour=18, minute=0, second=0, microsecond=0)
    bekle = (hedef - dt.datetime.now(dt.timezone.utc)).total_seconds()
    if 0 < bekle <= 600: time.sleep(bekle)  # zamanlayıcı birkaç dakika erken çalışırsa 21:00'ı bekle
    simdi = time.time(); oz, _ = ozetler(simdi)
    m = T.gunluk_metin(oz, dt.datetime.fromtimestamp(simdi, TSI).strftime("%d.%m.%Y %H:%M") + " TSİ")
    print(m)
    if bildirim: bildirim.gonder(m)


def panel():
    simdi = time.time(); oz, V = ozetler(simdi)
    os.makedirs(f"{KOK}/panel", exist_ok=True)
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 3.4), dpi=140)
        for (a, (D, du, A), _), renk in zip(V, ("#1f4e79", "#c07a00")):
            if len(A) and "mtm" in A and A.mtm.notna().any():
                x = A.dropna(subset=["mtm"]); ax.plot(pd.to_datetime(x.ts, unit="s"), x.mtm, label=a, color=renk, lw=1.6)
        ax.axhline(1000, color="#999", lw=0.8, ls="--"); ax.set_ylabel("Sermaye ($)"); ax.legend(frameon=False, fontsize=8)
        ax.spines[["top", "right"]].set_visible(False); ax.tick_params(labelsize=7); fig.autofmt_xdate(); fig.tight_layout()
        fig.savefig(f"{KOK}/panel/sermaye.png"); plt.close(fig); grafik = True
    except Exception as e:
        print("grafik üretilemedi:", e); grafik = False
    zaman = dt.datetime.fromtimestamp(simdi, TSI).strftime("%d.%m.%Y %H:%M")
    s = [f"# Sanal işlem paneli (E-SANAL-1)", f"Son güncelleme: **{zaman} TSİ** · ⚠️ Sanal portföy — gerçek emir verilmez.", ""]
    s += ["| | Sermaye | Bugün | Toplam | Açık | Kapanan | İsabet | Ort. R | En derin düşüş |", "|---|---|---|---|---|---|---|---|---|"]
    for o in oz:
        s.append(f"| **{o['ad']}**{' ⛔' if o['durduruldu'] else ''} | {T.para(o['mtm'])} | {T.para(o['gunluk'], True)} | {T.para(o['toplam'], True)} ({T.yuzde(o['toplam_yuzde'])}) | "
                 f"{len(o['acik'])} | {o['kapanan']} | {T.yuzde(o['isabet'], False)} | {T.rr(o['ort_R'])} | {T.yuzde(o['dd'])} |")
    s += ["", "P1: " + oz[0]["aciklama"] + " · P2: " + oz[1]["aciklama"], ""]
    if grafik: s += ["![Sermaye](panel/sermaye.png)", ""]
    for o in oz:
        s += [f"## {o['ad']} — açık pozisyonlar ({len(o['acik'])})"]
        if o["acik"]:
            s += ["| Coin | Yön | Giriş | Güncel | Stop | Büyüklük | K/Z | Süre |", "|---|---|---|---|---|---|---|---|"]
            for x in o["acik"]:
                s.append(f"| {x['sembol']} | {'LONG' if x['yon'] > 0 else 'SHORT'} | {T.fiyat(x['giris'])} | {T.fiyat(x['fiyat'])} | {T.fiyat(x['stop'])} | "
                         f"{T.para(x['nominal'])} | {T.para(x['u'], True)} ({T.yuzde(x['u_yuzde'])}) | {x['saat']:.0f} s |")
        else: s.append("Yok.")
        s.append("")
    D1 = V[0][1][0]
    s += ["## P1 — son 20 kapanan işlem"]
    if len(D1) and "durum" in D1 and (D1.durum == "kapandi").any():
        K = D1[D1.durum == "kapandi"].sort_values("cikis_ts", ascending=False).head(20)
        s += ["| Kapanış (TSİ) | Coin | Yön | Giriş → Çıkış | Net | R | Not |", "|---|---|---|---|---|---|---|"]
        for r in K.itertuples():
            notlar = [x for x in (("fonlama bekliyor" if getattr(r, "fon_durum", "") == "bekliyor" else ""), ("boşluk" if r.cikis_tip == "bosluk" else ""),
                                  (r.veri if getattr(r, "veri", "1dk") not in ("1dk", None) and isinstance(getattr(r, "veri", None), str) else "")) if x]
            s.append(f"| {dt.datetime.fromtimestamp(r.cikis_ts, TSI):%d.%m %H:%M} | {r.sembol} | {'L' if r.yon > 0 else 'S'} | {T.fiyat(r.giris)} → {T.fiyat(r.cikis)} | "
                     f"{T.para(r.pnl, True)} | {T.rr(r.R)} | {', '.join(notlar)} |")
    else: s.append("Henüz yok.")
    p1 = oz[0]; hedef = next((e for e in (30, 100, 300) if p1["kapanan"] < e), None)
    s += ["", "## Değerlendirme durumu",
          f"P1 kapanan işlem: **{p1['kapanan']}**" + (f" · sonraki eşik: **{hedef}**" if hedef else "") +
          (f" · veri bekleyen eşik: {p1['bekleyen']}" if p1["bekleyen"] else "") + (f" · raporlanan: {p1['raporlanan']}" if p1["raporlanan"] else ""),
          "", "Karar kuralları: `docs/on_kayit_sanal_2026_12.md` (ana dalda). 30 işlem: işleyiş denetimi; 100/300 işlem: pilot kararı (kullanıcı onayı şart)."]
    for e in sorted(p1["raporlanan"], reverse=True)[:1]:
        f = f"{KOK}/raporlar/degerlendirme_{e}.txt"
        if os.path.exists(f): s += ["", f"### Son değerlendirme ({e} işlem)", "```", open(f).read()[:4000], "```"]
    open(f"{KOK}/README.md", "w").write("\n".join(s)); print("panel yazıldı")


if __name__ == "__main__":
    {"gunluk": gunluk, "panel": panel}[sys.argv[1]]()

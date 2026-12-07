"""ATLAS veri dışa aktarıcısı — SALT OKUNUR.
Mevcut ekonomi-takip deposunu ve veri dallarını okur, ATLAS arayüzü için kaynaklı/zaman damgalı JSON üretir.
Hiçbir mevcut dosyaya, dala ya da deneye yazmaz. Çıktı: --cikti (varsayılan atlas/web/public/veri).

Kullanım: python atlas/veri/atlas_veri.py [--cikti DIR] [--github]   (--github: iş akışı geçmişini GitHub API'den çeker; GH_TOKEN/GITHUB_TOKEN gerekir)
Veri türleri: gercek (dış dünyada gözlenen), sanal (kâğıt işlem), tarihsel (geriye dönük test), deneysel (izleme/deney), referans (coğrafi)."""
import argparse, csv, datetime as dt, glob, io, json, os, re, subprocess, sys

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SURUM = "atlas-veri 0.1"
DALLAR = ["main", "sanal-islem-veri", "hiz3-veri", "kripto-uyari-veri", "kuresel-veri", "veri", "ithalat-veri", "firsat-veri"]


def git(*a, ikili=False):
    r = subprocess.run(["git", "-C", KOK, *a], capture_output=True)
    if r.returncode != 0: return None
    return r.stdout if ikili else r.stdout.decode("utf-8", "replace")


def ref(dal): return "HEAD" if dal == "main" else f"origin/{dal}"


def dal_bilgi(dal):
    s = git("log", "-1", "--format=%H|%cI", ref(dal))
    if not s: return None
    h, t = s.strip().split("|"); return {"dal": dal, "commit": h[:10], "zaman": t}


def oku(dal, yol):
    return git("show", f"{ref(dal)}:{yol}")


def dosya_zamani(dal, yol):
    s = git("log", "-1", "--format=%cI", ref(dal), "--", yol)
    return s.strip() if s else None


def csv_oku(metin):
    return list(csv.DictReader(io.StringIO(metin))) if metin else []


def sayi(x):
    try:
        v = float(x); return None if v != v else v
    except (TypeError, ValueError):
        return None


def kaynak(dal, yol, tur, aciklama="", gozlem=None, gozlem_turu="son gözlem"):
    """Üç ayrı zaman: gozlem (verinin dünyadaki ölçüm/yayın zamanı), dosya_zamani (veri dalına yazıldığı an),
    ve meta.uretim (ATLAS dışa aktarımı). Bunlar karıştırılmaz."""
    b = dal_bilgi(dal)
    return {"dal": dal, "yol": yol, "commit": b["commit"] if b else None, "dal_zamani": b["zaman"] if b else None,
            "dosya_zamani": dosya_zamani(dal, yol), "tur": tur, "aciklama": aciklama, "gozlem": gozlem, "gozlem_turu": gozlem_turu}


def son_tarih(satirlar, alan="tarih"):
    t = [r.get(alan) for r in satirlar if r.get(alan)]
    return max(t) if t else None


def ts_iso(t):
    try: return dt.datetime.fromtimestamp(float(t), dt.timezone.utc).isoformat(timespec="seconds")
    except (TypeError, ValueError): return None


# ---------------------------------------------------------------- portföyler (P1/P2)
def portfoyler():
    out = {}
    for ad, alt, aciklama in (("P1", "data/sanal_islem", "Karar portföyü: k=1, cüzdan bakiyesine göre boyut"),
                              ("P2", "data/sanal_islem/oyn30", "İzleme portföyü: oynaklık hedefi %30, tavan 1,4×, MTM özkaynağa göre boyut")):
        dur = oku("sanal-islem-veri", f"{alt}/durum.json")
        defter = csv_oku(oku("sanal-islem-veri", f"{alt}/defter.csv"))
        anlik = csv_oku(oku("sanal-islem-veri", f"{alt}/anlik.csv"))
        d = json.loads(dur) if dur else None
        islem = []
        for r in defter:
            q = {k: (v if v != "" else None) for k, v in r.items()}
            for k in ("sinyal_ts", "giris_ts", "cikis_ts"):
                if q.get(k): q[k + "_iso"] = ts_iso(q[k])
            islem.append(q)
        seri = [{"ts": ts_iso(r["ts"]), "cuzdan": sayi(r.get("cuzdan")), "mtm": sayi(r.get("mtm")), "mtm_uc": sayi(r.get("mtm_uc")),
                 "dd": sayi(r.get("dd")), "acik": sayi(r.get("acik")), "fiyat_eksik": sayi(r.get("fiyat_eksik")), "veri_sorun": sayi(r.get("veri_sorun"))}
                for r in anlik]
        durumlar = {}
        for q in islem: durumlar[q.get("durum") or "?"] = durumlar.get(q.get("durum") or "?", 0) + 1
        out[ad] = {"ad": ad, "aciklama": aciklama, "tur": "sanal", "durum": d,
                   "baslangic_iso": ts_iso(d["baslangic_ts"]) if d else None, "son_calisma_iso": ts_iso(d.get("son_calisma")) if d else None,
                   "islemler": islem, "durum_sayilari": durumlar, "seri": seri,
                   "kaynak": [kaynak("sanal-islem-veri", f"{alt}/durum.json", "sanal", gozlem=ts_iso(d.get("son_calisma")) if d else None, gozlem_turu="son motor çalışması"),
                              kaynak("sanal-islem-veri", f"{alt}/defter.csv", "sanal", gozlem=max((q.get("sinyal_ts_iso") or "" for q in islem), default=None) or None, gozlem_turu="son sinyal"),
                              kaynak("sanal-islem-veri", f"{alt}/anlik.csv", "sanal", gozlem=seri[-1]["ts"] if seri else None, gozlem_turu="son özkaynak kaydı")],
                   "uyari": "Sanal (kâğıt) işlem. Gerçek emir yok. P1 ve P2 ayrı deneylerdir; toplamları gerçek bir bakiye değildir."}
    # v3 canlı uyarı defteri (sinyal kaynağı)
    v3 = csv_oku(oku("kripto-uyari-veri", "data/kripto_uyari/v3_defter.csv"))
    out["v3_sinyal"] = {"tur": "deneysel", "satir": len(v3), "son": v3[-30:],
                        "kaynak": [kaynak("kripto-uyari-veri", "data/kripto_uyari/v3_defter.csv", "deneysel", "v3 canlı uyarı defteri (P1/P2'nin sinyal kaynağı)",
                                               gozlem=ts_iso(max((float(r["sinyal_ts"]) for r in v3 if r.get("sinyal_ts")), default=0)) if v3 else None, gozlem_turu="son sinyal mumu")]}
    return out


def hiz3_calismalar():
    """E-HIZ-3 başarılı çalışmalarının bitiş zamanları (GitHub Actions API). Deney dosyasına dokunulmaz.
    hiz3-veri dalı her çalışmada baştan yazıldığından git geçmişi işlenme zamanını vermez; çalışma geçmişi kullanılır."""
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not tok: return None
    import requests
    repo = os.environ.get("GITHUB_REPOSITORY", "ibrahimbayrakceken59/ekonomi-takip"); l = []
    try:
        for sayfa in (1, 2, 3):
            r = requests.get(f"https://api.github.com/repos/{repo}/actions/workflows/hiz3.yml/runs", params={"per_page": 100, "page": sayfa, "status": "success"},
                             headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"}, timeout=20)
            if r.status_code != 200: return None
            w = r.json().get("workflow_runs", []); l += [dt.datetime.fromisoformat(x["updated_at"].replace("Z", "+00:00")).timestamp() for x in w]
            if len(w) < 100: break
    except Exception:
        return None
    return sorted(l)


HIZ3_PLAN_SN = 8 * 3600 + 5 * 60     # ön kayıt: pencere (4 sa) bitişi + 4 sa 5 dk sonra işlenir
HIZ3_TELAFI_ESIK_SN = 3600           # planlanan işlenmeden 1 saatten geç = sonraki çalışmada telafi edildi


# ---------------------------------------------------------------- deneyler / araştırma hafızası
def sicil_oku(metin):
    return [json.loads(l) for l in (metin or "").splitlines() if l.strip()]


def hiz3_islenme(k, cal):
    if not cal: return None
    plan = int(k) / 1000 + HIZ3_PLAN_SN - 15 * 60          # cron dakikası (:17) ve küçük saat farkı payı
    return next((t for t in cal if t >= plan), None)


def hiz3_gecikme(k, cal):
    t = hiz3_islenme(k, cal)
    return None if t is None else t - (int(k) / 1000 + HIZ3_PLAN_SN)


def hiz3_pencere(k, v, cal):
    g = hiz3_gecikme(k, cal); t = hiz3_islenme(k, cal)
    return {"baslangic": ts_iso(int(k) / 1000), **{x: v.get(x) for x in ("durum", "neden", "verili", "aday_dk", "sure_sn", "cagri", "cagri_hata")},
            "islenme": None if t is None else ts_iso(t), "planlanan": ts_iso(int(k) / 1000 + HIZ3_PLAN_SN), "gecikme_saat": None if g is None else round(g / 3600, 2),
            "zamanlama": None if g is None else ("telafi (gecikmeli işlendi)" if g > HIZ3_TELAFI_ESIK_SN else "zamanında")}


def deneyler():
    sicil = sicil_oku(open(f"{KOK}/data/kazanc/sicil.jsonl", encoding="utf-8").read())
    alan = {r["id"]: r for r in csv.DictReader(open(f"{KOK}/data/kazanc/sicil_alan.csv", encoding="utf-8"))}
    for r in sicil:
        a = alan.get(r["id"])
        if a: r["_alan"] = a
    # E-HIZ-3: yalnız işletim durumu; sonuç 72 s dolmadan gösterilmez (ön kayıt)
    hz = oku("hiz3-veri", "data/hiz3/durum.json"); oz = oku("hiz3-veri", "data/hiz3/ozet.json")
    hiz3 = None
    if hz:
        h = json.loads(hz); p = h.get("pencereler", {})
        cal = hiz3_calismalar()
        tamam = bool(oz and json.loads(oz).get("tamam"))
        hiz3 = {"islenen": sum(1 for v in p.values() if v.get("durum") == "islendi"), "eksik": sum(1 for v in p.values() if v.get("durum") == "eksik"),
                "toplam": 18, "pencereler": [hiz3_pencere(k, v, cal) for k, v in sorted(p.items())],
                "telafi": sum(1 for k in p if (hiz3_gecikme(k, cal) or 0) > HIZ3_TELAFI_ESIK_SN),
                "zaman_notu": "E-HIZ-3 canlı emir değildir: her 4 saatlik pencere kapandıktan sonra 1 dk mumlardan, tutucu dolum kurallarıyla işlenir. "
                              "İşlenme zamanı çıkarımdır: planlanan işlenme anından (pencere bitişi + 4 sa 5 dk) sonraki ilk başarılı E-HIZ-3 çalışmasının bitişi (GitHub Actions geçmişi). "
                              "Planlanandan 1 saatten geç işlenenler 'telafi' diye işaretlidir; "
                              "telafi edilen pencere, zamanında canlı izlenmiş gibi gösterilmez.",
                "sonuc": (json.loads(oz) if tamam else None),
                "sonuc_notu": None if tamam else "Ön kayıt gereği getiri 72 saat dolmadan (9 Ara) gösterilmez; yalnız işletim durumu.",
                "kaynak": [kaynak("hiz3-veri", "data/hiz3/durum.json", "deneysel")]}
    kosul = csv_oku(oku("sanal-islem-veri", "data/sanal_islem/kosul/olaylar.csv"))
    return {"sicil": sicil, "hiz3": hiz3, "kosul_olaylari": kosul[-50:],
            "kaynak": [kaynak("main", "data/kazanc/sicil.jsonl", "deneysel"), kaynak("main", "data/kazanc/sicil_alan.csv", "deneysel"),
                       kaynak("sanal-islem-veri", "data/sanal_islem/kosul/olaylar.csv", "deneysel")]}


def on_madde(metin):
    m = re.match(r"^---\n(.*?)\n---\n", metin, re.S)
    if not m: return {}
    o = {}
    for l in m.group(1).splitlines():
        if ":" in l:
            k, v = l.split(":", 1); v = v.strip()
            try: o[k.strip()] = json.loads(v)
            except Exception: o[k.strip()] = v.strip('"')
    return o


def hafiza():
    dersler = [json.loads(l) for l in open(f"{KOK}/data/kazanc/dersler.jsonl", encoding="utf-8") if l.strip()]
    oturum = []
    for p in sorted(glob.glob(f"{KOK}/docs/oturumlar/*.md")):
        t = open(p, encoding="utf-8").read(); fm = on_madde(t)
        bas = re.search(r"^# (.+)$", t, re.M)
        oturum.append({"dosya": os.path.relpath(p, KOK), "baslik": bas.group(1) if bas else os.path.basename(p), **fm,
                       "commit_zamani": (git("log", "-1", "--format=%cI", "--", os.path.relpath(p, KOK)) or "").strip() or None})
    elestiri = []
    for p in sorted(glob.glob(f"{KOK}/docs/elestiri/*.md")):
        t = open(p, encoding="utf-8").read()
        ks = re.search(r"kritik_sayisi:\s*(\d+)", t)
        bas = re.search(r"^# (.+)$", t, re.M)
        bolum = lambda ad: len(re.findall(r"^\d+\. \*\*", (re.split(rf"^## {ad}\s*$", t, flags=re.M) + [""])[1].split("\n## ")[0], re.M)) if re.search(rf"^## {ad}\s*$", t, re.M) else 0
        elestiri.append({"dosya": os.path.relpath(p, KOK), "baslik": bas.group(1) if bas else "", "kritik": int(ks.group(1)) if ks else None,
                         "onemli": bolum("Önemli"), "kucuk": bolum("Küçük"), "commit_zamani": (git("log", "-1", "--format=%cI", "--", os.path.relpath(p, KOK)) or "").strip() or None})
    hz = open(f"{KOK}/docs/hazirlik_olcutu.md", encoding="utf-8").read()
    durumlar = re.split(r"\n(?=Durum \()", hz)
    on_kayit = [{"dosya": os.path.relpath(p, KOK), "baslik": (re.search(r"^# (.+)$", open(p, encoding="utf-8").read(), re.M) or [None, ""])[1],
                 "commit_zamani": (git("log", "--diff-filter=A", "--format=%cI", "--", os.path.relpath(p, KOK)) or "").strip().split("\n")[-1] or None}
                for p in sorted(glob.glob(f"{KOK}/docs/on_kayit_*.md"))]
    return {"dersler": dersler, "oturumlar": oturum, "elestiriler": elestiri, "hazirlik_olcutu": durumlar[0][:2500],
            "hazirlik_son_durum": durumlar[-1][:4000] if len(durumlar) > 1 else None, "on_kayitlar": on_kayit,
            "kaynak": [kaynak("main", "data/kazanc/dersler.jsonl", "deneysel"), kaynak("main", "docs/hazirlik_olcutu.md", "deneysel")]}


# ---------------------------------------------------------------- arşiv: tarih itibarıyla bilinen (git geçmişinden)
def arsiv(gun_sayisi=21):
    """Her gün sonu (UTC) itibarıyla main'deki sicil/ders/hazırlık durumunun sayıları ve sicil kimlik-durum çiftleri.
    Sonradan öğrenilen bilgi o güne taşınmaz: o günün sonundaki commit okunur."""
    bugun = dt.datetime.now(dt.timezone.utc).date()
    gunler = []
    for i in range(gun_sayisi, -1, -1):
        g = bugun - dt.timedelta(days=i); son = f"{g}T23:59:59+00:00"
        c = git("rev-list", "-1", f"--before={son}", "HEAD")
        if not c or not c.strip(): continue
        c = c.strip()
        s = sicil_oku(git("show", f"{c}:data/kazanc/sicil.jsonl"))
        d = git("show", f"{c}:data/kazanc/dersler.jsonl")
        gunler.append({"gun": str(g), "commit": c[:10], "commit_zamani": git("log", "-1", "--format=%cI", c).strip(),
                       "sicil": [{"id": r["id"], "durum": r.get("durum"), "tur": r.get("tur"), "ad": r.get("ad"), "hukum": r.get("hukum")} for r in s],
                       "ders_sayisi": len([l for l in (d or "").splitlines() if l.strip()]),
                       "oturum_dosyalari": len([x for x in (git("ls-tree", "--name-only", c, "docs/oturumlar/") or "").splitlines() if x.endswith(".md")]),
                       "elestiri_dosyalari": len([x for x in (git("ls-tree", "--name-only", c, "docs/elestiri/") or "").splitlines() if x.endswith(".md")])})
    # P1/P2 defteri: veri dalının tarihçesi
    p_gun = []
    for g in gunler:
        c = git("rev-list", "-1", f"--before={g['gun']}T23:59:59+00:00", ref("sanal-islem-veri"))
        if not c or not c.strip(): continue
        c = c.strip()
        dd = {}
        for ad, alt in (("P1", "data/sanal_islem"), ("P2", "data/sanal_islem/oyn30")):
            x = git("show", f"{c}:{alt}/durum.json")
            dd[ad] = json.loads(x) if x else None
        p_gun.append({"gun": g["gun"], "commit": c[:10], "portfoy": dd})
    return {"gunler": gunler, "portfoy_gunleri": p_gun, "not": "Her gün için o günün sonundaki commit okunur; sonraki bilgi geçmişe taşınmaz."}


# ---------------------------------------------------------------- dünya verisi (gerçek gözlem)
def kuresel():
    weo = csv_oku(oku("kuresel-veri", "data/kuresel/imf_weo.csv"))
    son_anlik = max((r["anlik"] for r in weo), default=None)
    ulke, anlik = {}, {}
    for r in sorted(weo, key=lambda r: r["anlik"]):     # her (ülke, gösterge, yıl) için en son anlık görüntü
        ulke.setdefault(r["ulke"], {}).setdefault(r["gosterge"], {})[r["yil"]] = sayi(r["deger"])
        anlik[r["ulke"]] = r["anlik"]
    liman = csv_oku(oku("kuresel-veri", "data/kuresel/pw_liman.csv"))
    lson = {}
    for r in liman:
        if r["id"] not in lson or r["tarih"] > lson[r["id"]]["tarih"]: lson[r["id"]] = r
    bog = csv_oku(oku("kuresel-veri", "data/kuresel/pw_bogaz.csv"))
    bseri = {}
    for r in bog: bseri.setdefault(r["ad"], []).append({k: (sayi(v) if k not in ("tarih", "id", "ad") else v) for k, v in r.items()})
    for v in bseri.values(): v.sort(key=lambda x: x["tarih"])
    bolge = csv_oku(oku("kuresel-veri", "data/kuresel/pw_bolge.csv"))
    bolgeler = {}
    for r in bolge: bolgeler.setdefault(r["bolge"], []).append({k: (sayi(v) if k not in ("tarih", "bolge") else v) for k, v in r.items()})
    for v in bolgeler.values(): v.sort(key=lambda x: x["tarih"])
    indeed = csv_oku(oku("kuresel-veri", "data/kuresel/indeed.csv"))
    iseri = {}
    for r in indeed: iseri.setdefault(r["ulke"], []).append([r["tarih"], sayi(r["endeks_sa"])])
    makro = csv_oku(oku("kuresel-veri", "data/kuresel/makro.csv"))
    kr = csv_oku(oku("kuresel-veri", "data/kuresel/kripto_kuresel.csv"))
    pw_son = max((v[-1]["tarih"] for v in bolgeler.values() if v), default=None)
    return {"weo": {"anlik": son_anlik, "ulke": ulke, "ulke_anlik": anlik, "gostergeler": {"NGDP_RPCH": "Reel GSYH büyümesi (%)", "PCPIPCH": "Enflasyon, ortalama TÜFE (%)"},
                    "bu_yil": dt.date.today().year,
                    "kaynak": kaynak("kuresel-veri", "data/kuresel/imf_weo.csv", "tahmini",
                                     "IMF World Economic Outlook (DataMapper API). İçinde bulunulan ve sonraki yıllar IMF TAHMİNİDİR; geçmiş yıllar IMF'nin derlediği gerçekleşmedir (sonradan revize edilebilir).",
                                     gozlem=son_anlik, gozlem_turu="API çekim günü (IMF WEO yayını Nisan/Ekim; bu tarih yayın tarihi değildir)")},
            "liman": {"son": list(lson.values()), "kaynak": kaynak("kuresel-veri", "data/kuresel/pw_liman.csv", "gercek", "IMF PortWatch liman günlük çağrıları (seri IMF tarafından durduruldu)",
                                                                   gozlem=max((r["tarih"] for r in lson.values()), default=None))},
            "bogaz": {"seri": {k: v[-120:] for k, v in bseri.items()}, "kaynak": kaynak("kuresel-veri", "data/kuresel/pw_bogaz.csv", "gercek", "IMF PortWatch boğaz/kanal geçişleri",
                                                                                     gozlem=max((v[-1]["tarih"] for v in bseri.values() if v), default=None))},
            "pw_bolge": {"seri": {k: v[-120:] for k, v in bolgeler.items()}, "kaynak": kaynak("kuresel-veri", "data/kuresel/pw_bolge.csv", "gercek", "IMF PortWatch bölge/ülke toplamları (ülkeye göre son gözlem farklıdır)",
                                                                                          gozlem=pw_son, gozlem_turu="en yeni gözlem (tüm seriler)")},
            "indeed": {"seri": {k: v[-180:] for k, v in iseri.items()}, "kaynak": kaynak("kuresel-veri", "data/kuresel/indeed.csv", "gercek", "Indeed Hiring Lab iş ilanı endeksi",
                                                                                      gozlem=max((v[-1][0] for v in iseri.values() if v), default=None))},
            "makro": {"satir": makro[-60:], "kaynak": kaynak("kuresel-veri", "data/kuresel/makro.csv", "gercek", "ECB ve diğer resmi seriler", gozlem=son_tarih(makro, "donem"), gozlem_turu="en yeni dönem")},
            "kripto_kuresel": {"satir": kr, "kaynak": kaynak("kuresel-veri", "data/kuresel/kripto_kuresel.csv", "gercek", "Küresel kripto piyasa toplamı (coğrafi konumu yok)", gozlem=son_tarih(kr))},
            "son_durum": oku("kuresel-veri", "data/kuresel/son_durum.txt")}


def turkiye():
    s = oku("veri", "rapor/son_rapor.json")
    if not s: return None
    d = json.loads(s)
    return {"zaman": d.get("zaman"), "mod": d.get("mod"), "rejim": d.get("rejim"), "rejim_olasilik": d.get("rejim_olasilik"),
            "son_degerler": d.get("son_degerler"), "sinyaller": d.get("sinyaller"), "uyarilar": d.get("uyarilar"), "saglik": d.get("saglik"),
            "kaynak": [kaynak("veri", "rapor/son_rapor.json", "gercek", "Son değerler: EVDS, FRED ve diğer resmi seriler (her serinin kendi son tarihi tabloda)",
                              gozlem=max((max(v.keys()) for v in (d.get("son_degerler") or {}).values() if isinstance(v, dict) and v), default=None), gozlem_turu="en yeni seri gözlemi"),
                       kaynak("veri", "rapor/son_rapor.json", "tahmini", "Rejim ve sinyaller: model çıktısı (gözlem değil)", gozlem=d.get("zaman"), gozlem_turu="rapor üretimi")]}


def ticaret():
    t = csv_oku(oku("ithalat-veri", "data/ithalat/2025_tr_ortak__202612.csv"))
    ortak = {}
    for r in t:
        k = (r["partnerCode"], r["flowCode"])
        ortak[k] = ortak.get(k, 0.0) + (sayi(r["primaryValue"]) or 0.0)
    rap = oku("ithalat-veri", "rapor/ithalat/ithalat_rapor.json")
    return {"bildiren": "TUR", "yil": 2025,
            "ortaklar": [{"m49": int(k[0]), "akis": "ithalat" if k[1] == "M" else "ihracat", "deger_usd": v} for k, v in sorted(ortak.items(), key=lambda x: -x[1])],
            "kapsam_notu": "Yalnız ithalat taramasındaki ürün kodları (kısmi); Türkiye toplam dış ticareti değildir.",
            "rapor": json.loads(rap) if rap else None,
            "kaynak": kaynak("ithalat-veri", "data/ithalat/2025_tr_ortak__202612.csv", "gercek", "UN Comtrade (ithalat ikamesi taraması örneklemi)", gozlem="2025 (yıllık dönem)", gozlem_turu="dönem")}


# ---------------------------------------------------------------- otomasyon sağlığı
def cron_listesi(yml):
    return re.findall(r'cron:\s*"([^"]+)"', yml)


def cron_aralik_saat(c):
    """Kaba beklenen aralık (saat): yalnız sağlık eşiği için."""
    dk, sa, gun, ay, hg = c.split()
    if sa.startswith("*/"): return int(sa[2:])
    if sa == "*": return 1
    if "," in sa: return 24 / len(sa.split(","))
    if hg not in ("*",) and gun == "*":
        n = len(hg.split(",")) if "," in hg else (int(hg.split("-")[1]) - int(hg.split("-")[0]) + 1 if "-" in hg else 1)
        return 24 * 7 / n
    return 24


def _alan(x, lo, hi):
    out = set()
    for parca in x.split(","):
        adim = 1
        if "/" in parca: parca, adim = parca.split("/"); adim = int(adim)
        if parca == "*": a, b = lo, hi
        elif "-" in parca: a, b = map(int, parca.split("-"))
        else: a = b = int(parca)
        out |= set(range(a, b + 1, adim))
    return out


def cron_son(c, simdi):
    """simdi'den önceki son tetik zamanı (UTC). Standart 5 alan; gün ve haftagünü ikisi de kısıtlıysa VEYA (cron kuralı)."""
    dk, sa, gun, ay, hg = c.split()
    D, S, G, A, H = _alan(dk, 0, 59), _alan(sa, 0, 23), _alan(gun, 1, 31), _alan(ay, 1, 12), {x % 7 for x in _alan(hg, 0, 7)}
    t = simdi.replace(second=0, microsecond=0)
    for _ in range(60 * 24 * 9):
        hgun = (t.weekday() + 1) % 7
        gun_ok = (t.day in G and hgun in H) if (gun == "*" or hg == "*") else (t.day in G or hgun in H)
        if t.minute in D and t.hour in S and t.month in A and gun_ok: return t
        t -= dt.timedelta(minutes=1)
    return None


def saglik(github=False):
    is_akislari = []
    for p in sorted(glob.glob(f"{KOK}/.github/workflows/*.yml")):
        t = open(p, encoding="utf-8").read()
        ad = (re.search(r"^name:\s*(.+)$", t, re.M) or [None, os.path.basename(p)])[1].strip()
        cr = cron_listesi(t)
        tetik = [k for k in ("schedule", "workflow_run", "workflow_dispatch", "push", "pull_request") if re.search(rf"^\s+{k}:", t, re.M)]
        is_akislari.append({"dosya": os.path.basename(p), "ad": ad, "cron": cr, "tetik": tetik,
                            "beklenen_aralik_saat": min([cron_aralik_saat(c) for c in cr]) if cr else None})
    gecmis_kaynak = None
    if github:
        tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        repo = os.environ.get("GITHUB_REPOSITORY", "ibrahimbayrakceken59/ekonomi-takip")
        import requests
        h = {"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"} if tok else {}
        for w in is_akislari:
            try:
                r = requests.get(f"https://api.github.com/repos/{repo}/actions/workflows/{w['dosya']}/runs", params={"per_page": 15}, headers=h, timeout=20)
                w["calismalar"] = [{"olay": x["event"], "durum": x["status"], "sonuc": x["conclusion"], "baslangic": x["created_at"], "guncelleme": x["updated_at"],
                                    "id": x["id"]} for x in r.json().get("workflow_runs", [])] if r.status_code == 200 else None
                if r.status_code != 200: w["hata"] = f"GitHub API {r.status_code}"
            except Exception as e:
                w["calismalar"] = None; w["hata"] = str(e)[:120]
        gecmis_kaynak = {"tur": "gercek", "aciklama": "GitHub Actions API (iş akışı çalışmaları)", "zaman": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    simdi = dt.datetime.now(dt.timezone.utc)
    for w in is_akislari:
        cal = w.get("calismalar")
        if cal is None:
            w["saglik"] = "bilinmiyor"; w["saglik_neden"] = "çalışma geçmişi alınamadı"; continue
        basarili = [c for c in cal if c["sonuc"] == "success"]
        son = cal[0] if cal else None
        son_b = basarili[0] if basarili else None
        w["son_calisma"] = son; w["son_basarili"] = son_b
        if son_b:
            yas = (simdi - dt.datetime.fromisoformat(son_b["guncelleme"].replace("Z", "+00:00"))).total_seconds() / 3600
            w["son_basari_yas_saat"] = round(yas, 2)
        if not w["cron"]:
            w["saglik"] = "olay_tetikli"; w["saglik_neden"] = "zamanlayıcı yok (elle/olay tetikli)"
            if son and son["sonuc"] not in ("success", None): w["saglik"] = "hata"; w["saglik_neden"] = f"son çalışma: {son['sonuc']}"
            if "workflow_run" in w["tetik"]: w["saglik_neden"] = "başka iş akışından sonra tetiklenir"
            continue
        PAY = dt.timedelta(minutes=75)   # GitHub zamanlayıcı gecikmesi payı (gözlenen gecikmeler 30–60 dk)
        beklenen = max([x for x in (cron_son(c, simdi - PAY) for c in w["cron"]) if x], default=None)
        w["son_beklenen"] = beklenen.isoformat(timespec="minutes") if beklenen else None
        sonra = [c for c in cal if beklenen and dt.datetime.fromisoformat(c["baslangic"].replace("Z", "+00:00")) >= beklenen - dt.timedelta(minutes=5)]
        if son and son["durum"] in ("in_progress", "queued"): w["calisiyor"] = True
        if not son_b:
            w["saglik"] = "hata"; w["saglik_neden"] = "son 15 çalışmada başarı yok"
        elif beklenen and not sonra:
            w["saglik"] = "gecikmis"; w["saglik_neden"] = f"{beklenen:%d.%m %H:%M} UTC'de beklenen çalışma başlamadı; son başarı {w['son_basari_yas_saat']:.1f} saat önce"
        elif sonra and all(c["sonuc"] in ("failure", "cancelled", "timed_out") for c in sonra):
            w["saglik"] = "hata"; w["saglik_neden"] = f"beklenen çalışmadan sonraki çalışmalar başarısız ({', '.join(c['sonuc'] for c in sonra)})"
        elif sonra and not any(c["sonuc"] == "success" for c in sonra):
            w["saglik"] = "calisiyor"; w["saglik_neden"] = "beklenen çalışma sürüyor"
        else:
            w["saglik"] = "saglikli"; w["saglik_neden"] = "son beklenen çalışma başarılı"
    dallar = [dal_bilgi(d) for d in DALLAR]
    return {"is_akislari": is_akislari, "dallar": [d for d in dallar if d], "gecmis_kaynak": gecmis_kaynak,
            "not": "Sağlık: cron ifadesinden son beklenen tetik zamanı (75 dk gecikme payıyla) hesaplanır; o zamandan sonra çalışma başlamadıysa 'gecikmiş', başlayıp başarısızsa 'hata'. GitHub zamanlayıcısı çalışmaları atlayabilir."}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cikti", default=os.path.join(KOK, "atlas", "web", "public", "veri")); ap.add_argument("--github", action="store_true")
    a = ap.parse_args(); os.makedirs(a.cikti, exist_ok=True)
    uret = {"portfoy": portfoyler, "deneyler": deneyler, "hafiza": hafiza, "arsiv": arsiv, "kuresel": kuresel, "turkiye": turkiye,
            "ticaret": ticaret, "saglik": lambda: saglik(a.github)}
    meta = {"surum": SURUM, "uretim": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "main": dal_bilgi("main"),
            "dallar": [d for d in (dal_bilgi(x) for x in DALLAR) if d], "dosyalar": {}, "hatalar": {}}
    for ad, f in uret.items():
        try:
            v = f()
            json.dump(v, open(os.path.join(a.cikti, f"{ad}.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"), default=str)
            meta["dosyalar"][ad] = os.path.getsize(os.path.join(a.cikti, f"{ad}.json"))
        except Exception as e:
            meta["hatalar"][ad] = f"{type(e).__name__}: {e}"[:300]
    json.dump(meta, open(os.path.join(a.cikti, "meta.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(meta, ensure_ascii=False, indent=1))
    if meta["hatalar"]: sys.exit(1)


if __name__ == "__main__":
    main()

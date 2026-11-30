"""Küresel gözlem katmanı (30 Kasım 2026). Salt okuma, anahtarsız kaynaklar.
Kilitli makro modeli (Ocak 2027 ön kayıt) ve raf modülü bu veriyi KULLANMAZ; ayrı dal: kuresel-veri.
Modüller (her biri bağımsız; biri hata verirse diğerleri çalışır):
  D4  pricecharting : küresel ikinci el piyasası (eBay tamamlanmış satışlar, aylık fiyat, günlük satış hızı)
  D4  tahmin_piyasasi: Polymarket 24 saatlik işlem hacmi (küresel risk iştahı / dikkat)
  D4  kripto        : CoinGecko küresel piyasa değeri ve 24s hacim
  D1  wikipedia     : 6 dilde enflasyon/resesyon/işsizlik ilgisi
  F   portwatch     : IMF PortWatch uydu tabanlı günlük boğaz geçişleri (28) ve liman trafiği (TR + küresel büyükler)
  İ   indeed        : 10 ülkede günlük iş ilanı endeksi
  M   makro         : ECB kurları, BIS politika faizleri, OECD öncü göstergeler, NY Fed tedarik zinciri baskısı,
                      IMF WEO tahmin anlık görüntüsü (pazartesi; tahmin revizyonu izlenir)"""
import requests, re, json, csv, time, pathlib, datetime as dt, io, traceback
D = pathlib.Path("data/kuresel"); D.mkdir(parents=True, exist_ok=True)
NOW = dt.datetime.utcnow(); BUGUN = NOW.strftime("%Y-%m-%d")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36", "Accept-Language": "en-US,en;q=0.9"}
BOT = {"User-Agent": "EkonomiTakip/1.0 (arastirma; github.com/ibrahimbayrakceken59)"}
log = []

def get(u, params=None, h=UA, tries=3):
    for k in range(tries):
        try:
            r = requests.get(u, headers=h, params=params, timeout=40)
            if r.status_code == 429: time.sleep(15 * (k + 1)); continue
            return r
        except requests.RequestException: time.sleep(5)
    return None

def ekle(ad, alanlar, satirlar):
    f = D / f"{ad}.csv"; yeni = not f.exists()
    with f.open("a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if yeni: w.writerow(alanlar)
        w.writerows(satirlar)

def modul(fn):
    try:
        n = fn(); log.append(f"{fn.__name__}: OK {n}")
    except Exception:
        log.append(f"{fn.__name__}: HATA {traceback.format_exc().splitlines()[-1]}")
    return fn

# ---------------- D4: PriceCharting ----------------
PC_SEPET = ["zelda breath of the wild switch", "mario kart 8 deluxe switch", "pokemon scarlet switch",
            "playstation 5 console", "nintendo switch oled console", "xbox series x console",
            "game boy color console", "super mario 64", "pokemon red game boy",
            "elden ring playstation 5", "gran turismo 7 playstation 5", "charizard 4 base set"]
@modul
def pricecharting():
    gorulen = set()
    sf = D / "pc_satislar.csv"
    if sf.exists():
        with sf.open(encoding="utf-8") as fh: gorulen = {r["satis_id"] for r in csv.DictReader(fh)}
    fiyat, satis = [], []
    for q in PC_SEPET:
        r = get("https://www.pricecharting.com/search-products", {"q": q, "type": "prices"}); time.sleep(4)
        if r is not None and r.ok and "VGPC.chart_data" not in r.text:
            m0 = re.search(r'href="((?:https://www\.pricecharting\.com)?/game/[^"#?]+)"', r.text)
            if m0:
                u0 = m0.group(1); u0 = u0 if u0.startswith("http") else "https://www.pricecharting.com" + u0
                r = get(u0); time.sleep(4)
        if r is None or not r.ok or "VGPC.chart_data" not in r.text: fiyat.append([BUGUN, q, "", "", "", "", "", "", "BULUNAMADI"]); continue
        t = r.text; url = r.url.split("?")[0]
        m = re.search(r"VGPC\.chart_data\s*=\s*(\{.*?\});", t, re.S)
        ch = json.loads(m.group(1)) if m else {}
        son = lambda k: (ch.get(k) or [[0, ""]])[-1][1]
        hiz = re.findall(r'completed-auctions-(\w+)">\s*<span[^>]*>volume:&nbsp;</span>\s*<a[^>]*>([^<]+)</a>', t)
        hizd = dict(hiz)
        fiyat.append([BUGUN, q, url, son("used"), son("cib"), son("new"), hizd.get("used", ""), hizd.get("cib", ""), "ok"])
        bolum = [(m.start(), m.group(1)) for m in re.finditer(r'<div class="completed-auctions-([\w-]+)', t)]
        for m in re.finditer(r'<tr id="([\w-]+)">\s*<td class="date">([\d-]+)</td>(.*?)</tr>', t, re.S):
            sid, tarih, govde = m.groups()
            if sid in gorulen: continue
            kosul = next((k for p0, k in reversed(bolum) if p0 < m.start()), "")
            fm = re.search(r'js-price"\s*>\$([\d,\.]+)<', govde); bm = re.search(r'class="title">\s*<a[^>]*>\s*(.*?)</a>', govde, re.S)
            if not fm: continue
            gorulen.add(sid)
            satis.append([sid, q, kosul, tarih, fm.group(1).replace(",", ""), re.sub(r"\s+", " ", bm.group(1) if bm else "")[:120], BUGUN])
    ekle("pc_fiyat", ["tarih", "sorgu", "url", "used_cent", "cib_cent", "new_cent", "hiz_used", "hiz_cib", "durum"], fiyat)
    ekle("pc_satislar", ["satis_id", "sorgu", "kosul", "satis_tarihi", "fiyat_usd", "baslik", "kayit"], satis)
    return f"{sum(1 for x in fiyat if x[-1]=='ok')}/{len(PC_SEPET)} ürün, {len(satis)} yeni satış"

# ---------------- D4: Tahmin piyasaları ----------------
@modul
def tahmin_piyasasi():
    pm = 0.0; n = 0
    for off in range(0, 500, 100):
        r = get("https://gamma-api.polymarket.com/markets", {"limit": "100", "offset": str(off), "order": "volume24hr",
                "ascending": "false", "closed": "false"}, BOT); time.sleep(1)
        L = r.json() if r is not None and r.ok else []
        for x in L: pm += float(x.get("volume24hr") or 0); n += 1
        if len(L) < 100: break
    ekle("tahmin_piyasasi", ["tarih", "polymarket_ilk500_24s_usd", "polymarket_n"], [[BUGUN, round(pm), n]])
    return f"Polymarket ilk {n} piyasa 24s hacim {pm:,.0f}$"

# ---------------- D4: Kripto küresel ----------------
@modul
def kripto():
    r = get("https://api.coingecko.com/api/v3/global", None, BOT); g = r.json()["data"]
    ekle("kripto_kuresel", ["tarih", "toplam_deger_usd", "hacim_24s_usd", "btc_pay", "aktif_coin"],
         [[BUGUN, round(g["total_market_cap"]["usd"]), round(g["total_volume"]["usd"]), round(g["market_cap_percentage"]["btc"], 2), g["active_cryptocurrencies"]]])
    return "ok"

# ---------------- D1: Wikipedia çok dilli ilgi ----------------
WIKI = {"en": ["Inflation", "Recession", "Unemployment", "Stagflation", "Layoff"],
        "de": ["Inflation", "Rezession", "Arbeitslosigkeit"],
        "es": ["Inflación", "Recesión", "Desempleo"],
        "fr": ["Inflation", "Récession", "Chômage"],
        "ja": ["インフレーション", "景気後退", "失業"],
        "tr": ["Enflasyon", "Resesyon", "İşsizlik"]}
@modul
def wikipedia():
    bas = (NOW - dt.timedelta(days=4)).strftime("%Y%m%d"); son = (NOW - dt.timedelta(days=1)).strftime("%Y%m%d")
    f = D / "wiki.csv"; var = set()
    if f.exists():
        with f.open(encoding="utf-8") as fh: var = {(r["dil"], r["madde"], r["gun"]) for r in csv.DictReader(fh)}
    satir = []; eksik = []
    for dil, maddeler in WIKI.items():
        for m in maddeler:
            u = f"https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/{dil}.wikipedia/all-access/user/{requests.utils.quote(m, safe='')}/daily/{bas}/{son}"
            r = get(u, None, BOT); time.sleep(0.5)
            if r is None or not r.ok: eksik.append(f"{dil}:{m}"); continue
            for it in r.json().get("items", []):
                g = it["timestamp"][:8]
                if (dil, m, g) not in var: satir.append([dil, m, g, it["views"]]); var.add((dil, m, g))
    ekle("wiki", ["dil", "madde", "gun", "goruntulenme"], satir)
    return f"{len(satir)} yeni gün-satır, eksik: {eksik}"

# ---------------- Küresel makro ----------------
@modul
def makro():
    sat = []
    # ECB referans kurları (EUR bazlı) — TRY, USD, CNY, JPY, GBP
    r = get("https://data-api.ecb.europa.eu/service/data/EXR/D.USD+TRY+CNY+JPY+GBP.EUR.SP00.A", {"format": "csvdata", "lastNObservations": "1"}, BOT)
    for row in csv.DictReader(io.StringIO(r.text)): sat.append([BUGUN, "ECB", f"EUR{row['CURRENCY']}", row["TIME_PERIOD"], row["OBS_VALUE"]])
    # BIS politika faizleri
    ulke = "TR+US+XM+GB+JP+CN+BR+IN+ZA+MX+RU+KR"
    r = get(f"https://stats.bis.org/api/v1/data/WS_CBPOL/M.{ulke}/all", {"lastNObservations": "1", "format": "csv"}, BOT)
    for row in csv.DictReader(io.StringIO(r.text)): sat.append([BUGUN, "BIS", f"politika_{row['REF_AREA']}", row["TIME_PERIOD"], row["OBS_VALUE"]])
    # OECD öncü göstergeler (CLI)
    r = get("https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_CLI,4.1/USA+TUR+CHN+DEU+JPN+GBR+IND+BRA.M.LI...AA...H",
            {"lastNObservations": "1", "format": "csvfile"}, BOT)
    for row in csv.DictReader(io.StringIO(r.text)): sat.append([BUGUN, "OECD", f"CLI_{row['REF_AREA']}", row["TIME_PERIOD"], row["OBS_VALUE"]])
    ekle("makro", ["kayit", "kaynak", "seri", "donem", "deger"], sat)
    n = len(sat)
    # NY Fed küresel tedarik zinciri baskı endeksi
    try:
        import pandas as pd
        r = get("https://www.newyorkfed.org/medialibrary/research/interactives/gscpi/downloads/gscpi_data.xlsx", None, BOT)
        xl = pd.read_excel(io.BytesIO(r.content), sheet_name=None, header=None)
        ad = next((k for k in xl if "Monthly" in k), list(xl)[-1]); df = xl[ad]
        df = df[pd.to_numeric(df.iloc[:, 1], errors="coerce").notna()]
        d0, v0 = df.iloc[-1, 0], float(df.iloc[-1, 1])
        ekle("makro", ["kayit", "kaynak", "seri", "donem", "deger"], [[BUGUN, "NYFED", "GSCPI", str(d0)[:11].strip(), round(v0, 3)]]); n += 1
    except Exception as e:
        log.append(f"  gscpi: {type(e).__name__} {e}")
    # IMF WEO tahmin anlık görüntüsü (pazartesi) — revizyonlar izlenir
    IMF_ULKE = {"TUR", "USA", "CHN", "DEU", "JPN", "GBR", "IND", "BRA", "RUS", "SAU"}
    if NOW.weekday() == 0 or not (D / "imf_weo.csv").exists():
        im = []
        for gost in ["NGDP_RPCH", "PCPIPCH"]:
            r = get(f"https://www.imf.org/external/datamapper/api/v1/{gost}/TUR/USA/CHN/DEU/JPN/GBR/IND/BRA/RUS/SAU", None, BOT)
            for c, seri in r.json().get("values", {}).get(gost, {}).items():
                if c not in IMF_ULKE: continue
                for yil in [str(NOW.year - 1), str(NOW.year), str(NOW.year + 1), str(NOW.year + 2)]:
                    if yil in seri: im.append([BUGUN, gost, c, yil, seri[yil]])
        ekle("imf_weo", ["anlik", "gosterge", "ulke", "yil", "deger"], im); n += len(im)
    return f"{n} değer"


# ---------------- Fiziksel ticaret: IMF PortWatch (uydu AIS) ----------------
AG = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services"
PW_LIMAN_ADLARI = ["Istanbul", "Ambarli", "Mersin", "Nemrut Bay", "Yarimca", "Diliskelesi",
                   "Shanghai", "Singapore", "Rotterdam", "Los Angeles-Long Beach", "Jebel Ali", "Piraeus"]
def _ag(servis, params):
    son = ""
    for k in range(3):
        r = get(f"{AG}/{servis}/FeatureServer/0/query", dict(params, f="json"), BOT); time.sleep(2 + 5 * k)
        try: j = r.json() if r is not None and r.ok else {}
        except ValueError: j = {}
        if "error" in j: son = j["error"].get("message"); continue
        if "features" in j: return [f["attributes"] for f in j["features"]]
    raise RuntimeError(f"{servis}: {son or 'yanıt yok'}")
@modul
def portwatch():
    f = D / "pw_bogaz.csv"; var = set()
    if f.exists():
        with f.open(encoding="utf-8") as fh: var = {(r["tarih"], r["id"]) for r in csv.DictReader(fh)}
    A = _ag("Daily_Chokepoints_Data", {"where": "1=1", "outFields": "date,portid,portname,n_total,n_tanker,n_cargo,n_container,capacity",
            "orderByFields": "date DESC", "resultRecordCount": "300"})
    s1 = [[a["date"], a["portid"], a["portname"], a.get("n_total"), a.get("n_tanker"), a.get("n_cargo"), a.get("n_container"), a.get("capacity")]
          for a in A if (a["date"], a["portid"]) not in var]
    ekle("pw_bogaz", ["tarih", "id", "ad", "gemi_toplam", "tanker", "kuru_yuk", "konteyner", "kapasite_dwt"], s1)
    # limanlar
    L = _ag("PortWatch_ports_database", {"where": "portname IN (" + ",".join(f"'{x}'" for x in PW_LIMAN_ADLARI) + ")",
            "outFields": "portid,portname,ISO3", "returnGeometry": "false"})
    ids = {a["portid"]: (a["portname"], a["ISO3"]) for a in L}
    f2 = D / "pw_liman.csv"; var2 = set()
    if f2.exists():
        with f2.open(encoding="utf-8") as fh: var2 = {(r["tarih"], r["id"]) for r in csv.DictReader(fh)}
    s2 = []; hata = ""
    for servis in ["Daily_Ports_Data", "Daily_Port_Activity_Data_and_Trade_Estimates", "Daily_Trade_Data"]:
        try:
            for pid, (ad, ulke) in ids.items():
                B = _ag(servis, {"where": f"portid='{pid}'", "outFields": "*", "orderByFields": "date DESC", "resultRecordCount": "21"})
                for a in B:
                    if (a.get("date"), pid) in var2: continue
                    s2.append([a.get("date"), pid, ad, ulke, a.get("portcalls"), a.get("portcalls_container"), a.get("portcalls_tanker"),
                               a.get("import"), a.get("export")])
            hata = ""; break
        except Exception as e:
            hata = f"{servis}: {e}"; s2 = []
    ekle("pw_liman", ["tarih", "id", "ad", "ulke", "gemi_gelis", "konteyner", "tanker", "ithalat_ton", "ihracat_ton"], s2)
    return f"boğaz {len(s1)} yeni satır, liman {len(ids)} bulundu {len(s2)} yeni satır {hata}"

# ---------------- İşgücü talebi: Indeed Hiring Lab (CC BY 4.0) ----------------
INDEED = ["US", "GB", "DE", "FR", "IT", "ES", "NL", "IE", "CA", "AU"]
@modul
def indeed():
    f = D / "indeed.csv"; var = set()
    if f.exists():
        with f.open(encoding="utf-8") as fh: var = {(r["tarih"], r["ulke"], r["tur"]) for r in csv.DictReader(fh)}
    s = []
    for c in INDEED:
        r = get(f"https://raw.githubusercontent.com/hiring-lab/job_postings_tracker/master/{c}/aggregate_job_postings_{c}.csv", None, BOT)
        if r is None or not r.ok: continue
        rows = list(csv.DictReader(io.StringIO(r.text)))
        for row in rows[-60:]:
            k = (row["date"], c, row.get("variable", ""))
            if k in var: continue
            s.append([row["date"], c, row.get("variable", ""), row.get("indeed_job_postings_index_SA") or row.get("indeed_job_postings_index")])
    ekle("indeed", ["tarih", "ulke", "tur", "endeks_sa"], s)
    return f"{len(s)} yeni satır"

(D / "son_durum.txt").write_text(f"{NOW:%Y-%m-%d %H:%M} UTC\n" + "\n".join(log) + "\n", encoding="utf-8")
print("\n".join(log))

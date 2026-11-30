"""Küresel sonda 2 (30 Kasım 2026): PortWatch, Indeed, OpenSky, EPİAŞ. Salt okuma."""
import requests, time, pathlib, json, datetime as dt
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
H = {"User-Agent": "EkonomiTakipSonda/1.0"}
AG = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services"
def j(ad, u, params=None, method="get", body=None):
    try:
        r = requests.request(method, u, params=params, json=body, headers=H, timeout=40)
        (p / f"{ad}.txt").write_text(r.text[:200000], encoding="utf-8")
        out.append(f"== {ad}: {r.status_code} {len(r.text)}B")
        return r
    except Exception as e:
        out.append(f"== {ad}: HATA {type(e).__name__}"); return None
# PortWatch: Türk limanları listesi
r = j("pw_limanlar", f"{AG}/PortWatch_ports_database/FeatureServer/0/query", {"where": "ISO3='TUR'", "outFields": "portid,portname,vessel_count_total,share_country_maritime_import", "f": "json", "returnGeometry": "false"})
try:
    F = [f["attributes"] for f in r.json()["features"]]; F.sort(key=lambda a: -(a.get("vessel_count_total") or 0))
    out.append(f"  TR liman sayısı {len(F)} | ilk 6: {[(a['portid'], a['portname']) for a in F[:6]]}")
    pid = F[0]["portid"]
except Exception as e: out.append(f"  ayrıştırılamadı {e}"); pid = None
time.sleep(2)
if pid:
    r = j("pw_gunluk", f"{AG}/Daily_Trade_Data/FeatureServer/0/query", {"where": f"portid='{pid}'", "outFields": "date,portname,portcalls,import,export", "orderByFields": "date DESC", "resultRecordCount": "3", "f": "json"})
    try: out.append(f"  son günler: {[f['attributes'] for f in r.json()['features']]}")
    except Exception as e: out.append(f"  {e}")
time.sleep(2)
r = j("pw_bogaz", f"{AG}/Daily_Chokepoints_Data/FeatureServer/0/query", {"where": "1=1", "outFields": "date,portid,portname,n_total,capacity", "orderByFields": "date DESC", "resultRecordCount": "30", "f": "json"})
try:
    A = [f["attributes"] for f in r.json()["features"]]
    out.append(f"  boğazlar son: {sorted({(a['portid'], a['portname']) for a in A})[:30]} | tarih {A[0]['date'] if A else ''}")
except Exception as e: out.append(f"  {e}")
# Indeed Hiring Lab GitHub
r = j("indeed_ls", "https://api.github.com/repos/hiring-lab/job_postings_tracker/contents")
try: out.append(f"  ülke klasörleri: {[x['name'] for x in r.json() if x['type']=='dir']}")
except Exception as e: out.append(f"  {e}")
r = j("indeed_us", "https://raw.githubusercontent.com/hiring-lab/job_postings_tracker/master/US/aggregate_job_postings_US.csv")
if r is not None and r.ok: out.append(f"  US son satır: {r.text.strip().splitlines()[-1]}")
# OpenSky: İstanbul Havalimanı (LTFM) dünkü varışlar, anonim
b = int((dt.datetime.utcnow() - dt.timedelta(days=2)).timestamp()); e = b + 86400
r = j("opensky", "https://opensky-network.org/api/flights/arrival", {"airport": "LTFM", "begin": b, "end": e})
if r is not None and r.ok:
    try: out.append(f"  LTFM varış: {len(r.json())}")
    except Exception: pass
# EPİAŞ şeffaflık: kimlik bilgisi olmadan gerçek zamanlı tüketim
d0 = (dt.datetime.utcnow() - dt.timedelta(days=2)).strftime("%Y-%m-%dT00:00:00+03:00")
r = j("epias", "https://seffaflik.epias.com.tr/electricity-service/v1/consumption/data/realtime-consumption", method="post", body={"startDate": d0, "endDate": d0})
if r is not None: out.append(f"  govde: {r.text[:160]}")
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

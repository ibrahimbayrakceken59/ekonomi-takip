"""Küresel sonda 3 (1 Aralık 2026): GPT'nin 21 kaynağı + çok dilli benzerleri. Yalnızca erişim testi; toplama yok."""
import requests, time, pathlib, json
p = pathlib.Path("sonda"); p.mkdir(exist_ok=True); out = []
H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) EkonomiTakipSonda/1.0", "Accept-Language": "en;q=0.9"}
def t(ad, u, params=None, method="get", body=None, head=False, n=300):
    try:
        if head:
            r = requests.get(u, headers=H, params=params, timeout=40, stream=True)
            out.append(f"== {ad}: {r.status_code} tür={r.headers.get('content-type','')[:40]} boy={r.headers.get('content-length')} {r.url[:110]}"); r.close(); return None
        r = requests.request(method, u, headers=H, params=params, json=body, timeout=45)
        (p / f"{ad}.txt").write_text(r.text[:150000], encoding="utf-8", errors="ignore")
        out.append(f"== {ad}: {r.status_code} {len(r.text)}B | {r.text[:n].replace(chr(10),' ')}")
        return r
    except Exception as e:
        out.append(f"== {ad}: HATA {type(e).__name__} {str(e)[:120]}"); return None
    finally:
        time.sleep(1.5)
# --- GPT listesi ---
t("tw_tarim", "https://data.moa.gov.tw/Service/OpenData/FromM/FarmTransData.aspx", {"$top": "2"})
t("twse_gelir", "https://openapi.twse.com.tw/v1/opendata/t187ap05_P", n=400)
t("tw_ihr_siparis_meta", "https://data.gov.tw/api/v2/rest/dataset/6845", n=600)
t("tw_gelir_meta", "https://data.gov.tw/api/v2/rest/dataset/18420", n=400)
t("kr_tradedata", "https://www.tradedata.go.kr/cts/index_eng.do", n=150)
t("kamis_ornek", "https://www.kamis.or.kr/service/price/xml.do", {"action": "dailySalesList", "p_cert_key": "111", "p_cert_id": "222", "p_returntype": "json"})
t("agmarknet", "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070",
  {"api-key": "579b464db66ec23bdd000001cdd3946e44ce4aad7209ff7b23ac571b", "format": "json", "limit": "3"}, n=600)
t("eping", "https://eping.wto.org/", n=120)
t("wto_api", "https://api.wto.org/timeseries/v1/indicators", {"lang": "1"}, n=200)
t("ocds", "https://data.open-contracting.org/en/search/", n=150)
t("pncp_br", "https://pncp.gov.br/api/consulta/v1/contratacoes/publicacao",
  {"dataInicial": "20261124", "dataFinal": "20261124", "codigoModalidadeContratacao": "6", "pagina": "1", "tamanhoPagina": "10"}, n=400)
t("chilecompra", "https://api.mercadopublico.cl/servicios/v1/publico/licitaciones.json", {"estado": "activas"}, n=250)
t("wb_ihale", "https://search.worldbank.org/api/v2/procnotices", {"format": "json", "rows": "2"}, n=300)
t("fbx", "https://fbx.freightos.com/api/lane/FBX", n=200)
t("atlas_dataverse", "https://dataverse.harvard.edu/api/dataverses/atlas/contents", n=300)
t("govauctions_gh", "https://govauctions.app/research/open-dataset", n=100)
t("m5_kaggle", "https://www.kaggle.com/api/v1/competitions/data/list/m5-forecasting-accuracy", n=200)
t("olist_kaggle", "https://www.kaggle.com/api/v1/datasets/view/olistbr/brazilian-ecommerce", n=200)
t("uci_retail", "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip", head=True)
t("sepa_guncel", "https://datos.produccion.gob.ar/dataset/sepa-precios", n=200)
t("fuelwatch_rss", "https://www.fuelwatch.wa.gov.au/fuelwatch/fuelWatchRSS", {"Product": "1"}, n=200)
t("fuelwatch_hist", "https://warsydprdstafuelwatch.blob.core.windows.net/historical-reports/FuelWatchRetail-01-2024.csv", head=True)
# --- çok dilli benzerler ---
t("de_tankerkoenig", "https://dev.azure.com/tankerkoenig/tankerkoenig-data/_apis/git/repositories", {"api-version": "6.0"}, n=300)
t("fr_carburant", "https://donnees.roulez-eco.fr/opendata/annee/2024", head=True)
t("br_anp", "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/serie-historica-de-precos-de-combustiveis", n=120)
t("mx_profeco_qqp", "https://datos.profeco.gob.mx/datos_abiertos/qqp.php", n=200)
t("co_sipsa", "https://www.dane.gov.co/index.php/estadisticas-por-tema/agropecuario/sistema-de-informacion-de-precios-sipsa", n=120)
t("tr_ibb_hal", "https://data.ibb.gov.tr/api/3/action/package_search", {"q": "hal", "rows": "5"}, n=500)
t("tr_izmir_hal", "https://acikveri.bizizmir.com/api/3/action/package_search", {"q": "hal", "rows": "5"}, n=500)
t("jp_tokyo_ichiba", "https://www.shijou-tokei.metro.tokyo.lg.jp/", n=120)
t("jp_estat", "https://api.e-stat.go.jp/rest/3.0/app/json/getStatsList", {"searchWord": "小売物価"}, n=200)
t("kr_ecos", "https://ecos.bok.or.kr/api/StatisticTableList/sample/json/kr/1/3/", n=300)
t("cn_agri", "http://pfsc.agri.cn/", n=120)
t("cn_mofcom", "https://cif.mofcom.gov.cn/cif/html/dataCenter/index.html", n=120)
(p / "sonuc.txt").write_text("\n".join(out) + "\n", encoding="utf-8"); print("\n".join(out))

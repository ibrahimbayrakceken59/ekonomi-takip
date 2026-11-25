"""SQLite veri deposu. Her gözlem: değişken anahtarı, ait olduğu tarih, değer, sisteme geliş anı, kaynak."""
import sqlite3, json
from datetime import datetime, timezone
import pandas as pd
from . import DATA

SEMA = """
CREATE TABLE IF NOT EXISTS gozlem(
  seri TEXT, tarih TEXT, deger REAL, gelis TEXT, kaynak TEXT,
  PRIMARY KEY(seri, tarih));
CREATE TABLE IF NOT EXISTS cekim_log(
  zaman TEXT, seri TEXT, kaynak TEXT, durum TEXT, satir INTEGER, mesaj TEXT);
CREATE TABLE IF NOT EXISTS sinyal(
  zaman TEXT, varlik TEXT, ufuk TEXT, sinif TEXT, skor REAL, yon TEXT, rejim TEXT, icerik TEXT);
CREATE TABLE IF NOT EXISTS durum(anahtar TEXT PRIMARY KEY, deger TEXT);
CREATE TABLE IF NOT EXISTS revizyon(
  seri TEXT, tarih TEXT, eski_deger REAL, yeni_deger REAL, eski_gelis TEXT, yeni_gelis TEXT);
"""

def simdi():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

class Depo:
    def __init__(self, yol=None):
        DATA.mkdir(exist_ok=True)
        self.yol = yol or DATA / "ekotakip.db"
        self.con = sqlite3.connect(self.yol)
        self.con.executescript(SEMA)

    def yaz(self, seri, df, kaynak):
        """df: index=tarih, tek sütun ya da Series. Var olan tarih değeri güncellenir (revizyon)."""
        if df is None or len(df) == 0:
            return 0
        s = df if isinstance(df, pd.Series) else df.iloc[:, 0]
        s = s.dropna()
        g = simdi()
        rows = [(seri, pd.Timestamp(t).strftime("%Y-%m-%d"), float(v), g, kaynak) for t, v in s.items()]
        # Revizyon: kaynak geçmiş bir değeri değiştirdiyse eski değer silinmeden kayda geçer
        eski = {t: (d, gl) for t, d, gl in self.con.execute(
            "SELECT tarih, deger, gelis FROM gozlem WHERE seri=? AND tarih>=?", (seri, min(r[1] for r in rows) if rows else "9999"))}
        rev = [(seri, t, eski[t][0], v, eski[t][1], g) for _, t, v, _, _ in rows
               if t in eski and abs(eski[t][0] - v) > 1e-9 * max(1.0, abs(v))]
        if rev:
            self.con.executemany("INSERT INTO revizyon VALUES(?,?,?,?,?,?)", rev)
        self.con.executemany(
            "INSERT INTO gozlem VALUES(?,?,?,?,?) ON CONFLICT(seri,tarih) DO UPDATE SET "
            "deger=excluded.deger, kaynak=excluded.kaynak, "
            "gelis=CASE WHEN gozlem.deger=excluded.deger THEN gozlem.gelis ELSE excluded.gelis END", rows)
        self.con.commit()
        return len(rows)

    def oku(self, seri):
        df = pd.read_sql("SELECT tarih, deger FROM gozlem WHERE seri=? ORDER BY tarih", self.con, params=(seri,))
        if df.empty:
            return pd.Series(dtype=float, name=seri)
        return pd.Series(df.deger.values, index=pd.to_datetime(df.tarih), name=seri)

    def ilk_tarih(self, seri):
        return self.con.execute("SELECT MIN(tarih) FROM gozlem WHERE seri=?", (seri,)).fetchone()[0]

    def revizyonlar(self, seri=None):
        q = "SELECT * FROM revizyon" + (" WHERE seri=?" if seri else "") + " ORDER BY yeni_gelis"
        return pd.read_sql(q, self.con, params=(seri,) if seri else ())

    def son_tarih(self, seri):
        r = self.con.execute("SELECT MAX(tarih), MAX(gelis) FROM gozlem WHERE seri=?", (seri,)).fetchone()
        return r

    def log(self, seri, kaynak, durum, satir=0, mesaj=""):
        self.con.execute("INSERT INTO cekim_log VALUES(?,?,?,?,?,?)", (simdi(), seri, kaynak, durum, satir, mesaj[:500]))
        self.con.commit()

    def son_loglar(self):
        return pd.read_sql("SELECT l.* FROM cekim_log l JOIN (SELECT seri, MAX(zaman) z FROM cekim_log GROUP BY seri) m "
                           "ON l.seri=m.seri AND l.zaman=m.z", self.con)

    def sinyal_kaydet(self, s):
        self.con.execute("INSERT INTO sinyal VALUES(?,?,?,?,?,?,?,?)",
                         (s["zaman"], s["varlik"], s["ufuk"], s["sinif"], s["skor"], s["yon"], s["rejim"],
                          json.dumps(s, ensure_ascii=False, default=str)))
        self.con.commit()

    def durum_al(self, k, varsayilan=None):
        r = self.con.execute("SELECT deger FROM durum WHERE anahtar=?", (k,)).fetchone()
        return json.loads(r[0]) if r else varsayilan

    def durum_yaz(self, k, v):
        self.con.execute("INSERT INTO durum VALUES(?,?) ON CONFLICT(anahtar) DO UPDATE SET deger=excluded.deger",
                         (k, json.dumps(v, ensure_ascii=False, default=str)))
        self.con.commit()

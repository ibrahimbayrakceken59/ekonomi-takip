-- ATLAS bekçisi durum tablosu (Cloudflare D1). Kod da IF NOT EXISTS ile oluşturur.
CREATE TABLE IF NOT EXISTS bekci (anahtar TEXT PRIMARY KEY, kesinti_bas TEXT, son_uyari TEXT, tetiklendi INTEGER);

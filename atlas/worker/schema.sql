-- ATLAS denetim izi (Cloudflare D1)
CREATE TABLE IF NOT EXISTS denetim (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  zaman TEXT NOT NULL,
  email TEXT NOT NULL,
  eylem TEXT NOT NULL,
  anahtar TEXT NOT NULL UNIQUE,     -- tek kullanımlık istek anahtarı: tekrar gönderim reddedilir
  sonuc TEXT NOT NULL,
  ayrinti TEXT
);
CREATE INDEX IF NOT EXISTS denetim_eylem ON denetim (eylem, id);

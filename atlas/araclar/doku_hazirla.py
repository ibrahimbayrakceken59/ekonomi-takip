"""ATLAS küre dokuları: NASA kamu malı görüntülerden Web Mercator raster karoları (z0–5) üretir.

Kaynaklar (NASA görüntüleri kamu malıdır; atıf yapılır):
  gunduz : NASA Blue Marble Next Generation, Aralık 2004, topografya + batimetri (gölgeli kabartma içerir)
  gece   : NASA Black Marble 2016 (VIIRS gece ışıkları) — gerçek uydu gözlemi; ekonomik veri DEĞİLDİR,
           yalnız yüzey dokusu olarak gösterilir.
Çıktı: <cikis>/{gunduz,gece}/{z}/{x}/{y}.webp ve <cikis>/KAYNAK.json
Bu betik yalnız GitHub Actions'ta çalışır (kaynak sunuculara oradan erişilir); sonuç atlas-doku dalına yazılır.
"""
import hashlib, io, json, math, os, sys, time, urllib.request
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
KAYNAKLAR = {
    "gunduz": [
        "https://eoimages.gsfc.nasa.gov/images/imagerecords/73000/73909/world.topo.bathy.200412.3x21600x10800.jpg",
        "https://eoimages.gsfc.nasa.gov/images/imagerecords/73000/73909/world.topo.bathy.200412.3x5400x2700.jpg",
        "https://raw.githubusercontent.com/vasturiano/three-globe/master/example/img/earth-blue-marble.jpg",
    ],
    "gece": [
        "https://eoimages.gsfc.nasa.gov/images/imagerecords/144000/144898/BlackMarble_2016_3km.jpg",
        "https://eoimages.gsfc.nasa.gov/images/imagerecords/144000/144898/BlackMarble_2016_01deg.jpg",
        "https://raw.githubusercontent.com/vasturiano/three-globe/master/example/img/earth-night.jpg",
    ],
}
ACIKLAMA = {
    "gunduz": "NASA Earth Observatory — Blue Marble: Next Generation, Aralık 2004 (topografya+batimetri). Kamu malı.",
    "gece": "NASA Earth Observatory — Black Marble 2016 (Suomi NPP VIIRS gece ışıkları). Kamu malı. Gözlem yılı 2016.",
}
ZMAX = 5


def indir(adlar):
    yerel = os.environ.get("DOKU_" + ("GUNDUZ" if "topo" in adlar[0] else "GECE"))
    if yerel and os.path.exists(yerel) and os.path.getsize(yerel) > 100_000:   # iş akışı curl -4 ile indirdiyse
        kay = open(yerel + ".url").read().strip() if os.path.exists(yerel + ".url") else adlar[0]
        return kay, open(yerel, "rb").read()
    for u in adlar:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "ATLAS-doku/1.0 (github.com/ibrahimbayrakceken59/ekonomi-takip)"})
            with urllib.request.urlopen(req, timeout=600) as r:
                b = r.read()
            if len(b) > 100_000:
                return u, b
            print("küçük yanıt", u, len(b))
        except Exception as e:  # sıradaki yedeğe geç
            print("indirilemedi", u, e)
    raise SystemExit("kaynak indirilemedi: " + adlar[0])


def gece_hazirla(rgb: np.ndarray) -> np.ndarray:
    """Işık = parlaklık; arka plan şeffaf. Renk: sodyum lamba tonuna yakın sıcak sarı."""
    f = rgb.astype(np.float32) / 255
    L = 0.2126 * f[..., 0] + 0.7152 * f[..., 1] + 0.0722 * f[..., 2]
    # eşik 0,22: Black Marble 2016 renkli haritadaki zayıf kara/ay ışığı zemini atılır, yalnız yapay ışıklar kalır
    a = np.clip((L - 0.22) / 0.5, 0, 1) ** 0.9
    sicak = np.array([1.0, 0.80, 0.50], np.float32)
    renk = np.clip(sicak * (0.55 + 0.6 * L[..., None]), 0, 1)
    out = np.empty(rgb.shape[:2] + (4,), np.uint8)
    out[..., :3] = (renk * 255).astype(np.uint8)
    out[..., 3] = (a * 255).astype(np.uint8)
    return out


def karola(im: Image.Image, kok: str, kalite: int):
    for z in range(ZMAX + 1):
        W = 256 * 2 ** z
        H = min(im.height, max(2 * W, 512))
        es = np.asarray(im.resize((W, H), Image.LANCZOS))
        y = np.arange(W) + 0.5
        lat = np.degrees(np.arctan(np.sinh(np.pi * (1 - 2 * y / W))))
        satir = np.clip(((90 - lat) / 180 * H).astype(np.int64), 0, H - 1)
        merc = es[satir]  # (W, W, C)
        n = 2 ** z
        for x in range(n):
            d = os.path.join(kok, str(z), str(x)); os.makedirs(d, exist_ok=True)
            for yy in range(n):
                t = merc[yy * 256:(yy + 1) * 256, x * 256:(x + 1) * 256]
                Image.fromarray(t).save(os.path.join(d, f"{yy}.webp"), "WEBP", quality=kalite, method=6)
        print(kok, "z", z, "tamam", flush=True)


def main(cikis):
    meta = {"uretim": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "zmax": ZMAX, "katman": {}}
    for ad in ("gunduz", "gece"):
        url, b = indir(KAYNAKLAR[ad])
        im = Image.open(io.BytesIO(b)); im.draft("RGB", (16384, 8192)); im = im.convert("RGB")
        if im.width > 16384: im = im.resize((16384, 8192), Image.LANCZOS)   # z5 için 8192 px yeterli; bellek ve süre sınırı
        print(ad, url, im.size, flush=True)
        if ad == "gece":
            im = Image.fromarray(gece_hazirla(np.asarray(im)), "RGBA")
        karola(im, os.path.join(cikis, ad), 72 if ad == "gunduz" else 80)
        meta["katman"][ad] = {"url": url, "sha256": hashlib.sha256(b).hexdigest(), "boyut": list(im.size), "aciklama": ACIKLAMA[ad] if "nasa.gov" in url else
            ("Wikimedia Commons'taki NASA kamu malı görüntüsünün kopyası; NASA sunucusuna Actions'tan erişilemedi. Asıl: " if "wikimedia" in url else
             "NASA kamu malı görüntüsünden türetilmiş kopya (three-globe örnek görseli, 4096 px); NASA sunucusuna Actions'tan erişilemedi. Asıl: ") + ACIKLAMA[ad]}
    json.dump(meta, open(os.path.join(cikis, "KAYNAK.json"), "w"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "doku")

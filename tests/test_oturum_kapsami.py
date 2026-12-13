"""Eleştiri 2026-12-06 önemli 2: her sicil kaydı, bir oturum dosyasının `sicil_kayitlari` listesinde olmalı.
Kapsam: kayıt zamanı 2026-12-06T00:00Z ve sonrası (eskiler geriye dönük dosyalarla kapatıldı, istisna). Korunmayan test."""
import glob, json, os, re

KOK = os.path.join(os.path.dirname(__file__), "..")
BASLANGIC = "2026-12-06T00:00"


def _oturum_kimlikleri():
    k = set()
    for p in glob.glob(os.path.join(KOK, "docs", "oturumlar", "*.md")):
        m = re.search(r"^sicil_kayitlari:\s*(\[.*?\])\s*$", open(p, encoding="utf-8").read(), re.M)
        if m: k |= set(json.loads(m.group(1)))
    return k


def test_yeni_sicil_kayitlari_oturum_dosyasinda():
    kim = _oturum_kimlikleri()
    eksik = []
    for satir in open(os.path.join(KOK, "data", "kazanc", "sicil.jsonl"), encoding="utf-8"):
        r = json.loads(satir)
        if r.get("kayit_zamani", "") >= BASLANGIC and r["id"] not in kim:
            eksik.append(r["id"])
    assert not eksik, f"oturum dosyasında olmayan sicil kayıtları: {eksik}"


def test_push_oncesi_satiri():
    """Eleştiri 2026-12-11 küçük 3: 2026-12-12 ve sonrası oturum dosyaları push_oncesi.sh çıktısını yazar."""
    eksik = []
    for p in glob.glob(os.path.join(KOK, "docs", "oturumlar", "*.md")):
        ad = os.path.basename(p)
        if ad[:10] >= "2026-12-12" and "push_oncesi.sh" not in open(p, encoding="utf-8").read():
            eksik.append(ad)
    assert not eksik, f"push_oncesi.sh satırı olmayan oturum dosyaları: {eksik}"


IT_SATIR = re.compile(r"^- it\.sh \S+: origin/main \(([0-9a-f]{40})\) denetimi yeşil: push serbest; yerel \d+ passed$", re.M)


def _git_var(sha):
    import subprocess
    try:
        sig = subprocess.run(["git", "-C", KOK, "rev-parse", "--is-shallow-repository"], capture_output=True, text=True)
        if sig.returncode != 0 or sig.stdout.strip() == "true":
            return None  # sığ klon / git yok: SHA denetimi atlanır, satır denetimi kalır
        return subprocess.run(["git", "-C", KOK, "cat-file", "-e", sha + "^{commit}"], capture_output=True).returncode == 0
    except FileNotFoundError:
        return None


def test_it_satiri():
    """Eleştiri 2026-12-12 önemli 1: 2026-12-13 ve sonrası oturum dosyaları (en yenisi hariç: onun satırı push anında yazılır)
    scripts/it.sh'nin gerçek çıktı satırını (40 haneli origin/main SHA + yerel test sayısı) taşır; SHA depoda bir commit olmalı."""
    dosyalar = sorted(os.path.basename(p) for p in glob.glob(os.path.join(KOK, "docs", "oturumlar", "*.md")))
    yeni = [d for d in dosyalar if d[:10] >= "2026-12-13" and d[:10] <= "2099"]
    hatali = []
    for ad in yeni[:-1]:
        metin = open(os.path.join(KOK, "docs", "oturumlar", ad), encoding="utf-8").read()
        m = IT_SATIR.findall(metin)
        if not m:
            hatali.append(ad + ": it.sh satırı yok")
            continue
        for sha in m:
            if _git_var(sha) is False:
                hatali.append(f"{ad}: {sha[:7]} depoda yok")
    assert not hatali, hatali


def test_it_satiri_bicimi():
    ok = "- it.sh 2026-12-13T12:00Z: origin/main (" + "a" * 40 + ") denetimi yeşil: push serbest; yerel 150 passed"
    assert IT_SATIR.search(ok)
    assert not IT_SATIR.search("## Push öncesi (`scripts/push_oncesi.sh`)")
    assert not IT_SATIR.search(ok.replace("yeşil: push serbest", "'in_progress ' — yeşil olmadan push yapma"))

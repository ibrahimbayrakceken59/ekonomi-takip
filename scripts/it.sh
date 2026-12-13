#!/usr/bin/env bash
# Tek push yolu (eleştiri 2026-12-12 önemli 1; 13 Ara 2026). Çıplak `git push` yasak; oturumlar yalnız bu betikle iter.
# Kullanım: bash scripts/it.sh docs/oturumlar/YYYY-MM-DD.md
# (1) push_oncesi.sh (tam test + origin/main denetimi yeşil) borusuz çalışır; DUR derse set -e push'u durdurur.
# (2) Betiğin gerçek çıktı satırı (origin/main SHA'sı ile) oturum dosyasına eklenir ve commit'lenir.
# (3) Ardından push. test_oturum_kapsami.test_it_satiri, önceki oturum dosyalarında bu satırı ve SHA'nın depoda varlığını denetler.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
DOSYA="${1:?oturum dosyası gerekli}"
test -f "$DOSYA"
CIKTI=$(bash scripts/push_oncesi.sh)
echo "$CIKTI" | tail -3
SATIR=$(echo "$CIKTI" | grep -E "^origin/main \([0-9a-f]{40}\) denetimi yeşil: push serbest$")
GECEN=$(echo "$CIKTI" | grep -Eo "[0-9]+ passed" | tail -1)
printf '\n- it.sh %s: %s; yerel %s\n' "$(date -u +%Y-%m-%dT%H:%MZ)" "$SATIR" "$GECEN" >> "$DOSYA"
git add "$DOSYA"
git commit -q -m "Push kaydı (it.sh): $(basename "$DOSYA")" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
git push origin HEAD:main

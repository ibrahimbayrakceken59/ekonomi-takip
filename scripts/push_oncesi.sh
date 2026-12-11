#!/usr/bin/env bash
# Push öncesi denetim (eleştiri 2026-12-10-2 önemli 1; 11 Ara 2026). Her oturum `git push`tan önce çalıştırır.
# (1) Tam test takımı yerelde geçmeli (test_oturum_kapsami dahil: sicile yazan commit oturum dosyasını aynı push'ta taşımalı).
# (2) origin/main'deki son commit'in "Denetim (kilit + sicil)" çalışması bitmiş ve başarılı olmalı (kırmızıyken yeni commit itilmez).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
PYTHONPATH=src python -m pytest -q
git fetch -q origin main
SHA=$(git rev-parse origin/main)
R=$(gh api "repos/ibrahimbayrakceken59/ekonomi-takip/actions/workflows/denetim.yml/runs?head_sha=$SHA&per_page=1" --jq '.workflow_runs[0] | "\(.status) \(.conclusion)"' 2>/dev/null || echo "okunamadi")
case "$R" in
  "completed success") echo "origin/main ($SHA) denetimi yeşil: push serbest";;
  *) echo "DUR: origin/main ($SHA) denetimi '$R' — yeşil olmadan push yapma (önce bekle ya da kırmızıyı düzelt)"; exit 1;;
esac

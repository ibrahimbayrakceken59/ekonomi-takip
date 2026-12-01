#!/usr/bin/env bash
# Veri dalı koruması (1 Aralık 2026).
# Sorun: her iş önceki veriyi kendi dalından çekip üstüne ekleyerek dalın üzerine zorla yazıyor. Çekme adımı
# sessizce başarısız olursa iş boş veriyle başlar ve birikmiş geçmişi siler.
# Kullanım:
#   scripts/veri_koruma.sh getir   <dal> <yol> [<yol> ...]   # dal varsa çek; çekilemezse ya da yol yoksa İŞİ DURDUR
#   scripts/veri_koruma.sh denetle <dal> <yol> [<yol> ...]   # yazmadan önce: veri öncekinin ESIK katından küçükse YAZMA
# Ortam: VERI_KORUMA_ESIK (varsayılan 0.9), KORUMA_ARSIV_HEDEF (verilirse dal kökü bu klasöre açılır; yollar bu klasöre göredir)
set -uo pipefail
islem="$1"; dal="$2"; shift 2
ESIK="${VERI_KORUMA_ESIK:-0.9}"
KAYIT="/tmp/koruma_${dal//\//_}.boyut"

boyut() {
  local t=0 b
  for y in "$@"; do
    [ -e "$y" ] || continue
    b=$(du -sb "$y" | cut -f1); t=$((t + b))
  done
  echo "$t"
}

if [ "$islem" = "getir" ]; then
  git ls-remote --exit-code --heads origin "$dal" >/dev/null 2>&1; rc=$?
  if [ $rc -eq 2 ]; then
    echo "Koruma: $dal dalı henüz yok (ilk çalışma)."; echo 0 > "$KAYIT"; exit 0
  elif [ $rc -ne 0 ]; then
    echo "::error::Koruma: $dal dalının varlığı kontrol edilemedi (ağ hatası?). Veri silinmesin diye iş durduruldu."; exit 1
  fi
  ok=0
  for k in 1 2 3; do
    if git fetch -q origin "$dal" --depth=1; then ok=1; break; fi
    sleep $((k * 15))
  done
  [ $ok -eq 1 ] || { echo "::error::Koruma: $dal çekilemedi. Veri silinmesin diye iş durduruldu."; exit 1; }
  if [ -n "${KORUMA_ARSIV_HEDEF:-}" ]; then
    mkdir -p "$KORUMA_ARSIV_HEDEF"
    git archive FETCH_HEAD | tar -x -C "$KORUMA_ARSIV_HEDEF" || { echo "::error::Koruma: $dal açılamadı."; exit 1; }
    ( cd "$KORUMA_ARSIV_HEDEF" && boyut "$@" ) > "$KAYIT"
  else
    for y in "$@"; do
      git checkout FETCH_HEAD -- "$y" || { echo "::error::Koruma: $dal dalında $y bulunamadı. İş durduruldu."; exit 1; }
    done
    git reset -q
    boyut "$@" > "$KAYIT"
  fi
  echo "Koruma: $dal alındı, $(cat "$KAYIT") bayt."
elif [ "$islem" = "denetle" ]; then
  [ -f "$KAYIT" ] || { echo "::error::Koruma: önceki boyut kaydı yok (getir adımı başarısız). Yazılmıyor."; exit 1; }
  once=$(cat "$KAYIT")
  if [ -n "${KORUMA_ARSIV_HEDEF:-}" ]; then simdi=$(cd "$KORUMA_ARSIV_HEDEF" && boyut "$@"); else simdi=$(boyut "$@"); fi
  if python3 -c "import sys; o,s,e=int('$once'),int('$simdi'),float('$ESIK'); sys.exit(0 if o==0 or s>=e*o else 1)"; then
    echo "Koruma: $dal denetimi geçti (önce $once, şimdi $simdi bayt)."
  else
    echo "::error::Koruma: $dal verisi beklenmedik ölçüde küçüldü (önce $once, şimdi $simdi bayt, eşik $ESIK). Yazılmıyor."; exit 1
  fi
else
  echo "Kullanım: veri_koruma.sh getir|denetle <dal> <yol>..."; exit 2
fi

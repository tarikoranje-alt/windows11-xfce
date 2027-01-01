#!/bin/bash
# Kurulum penceresini açar. paket.py bu dosyanın sonuna bütün kurulumu ekleyip tek dosya yapar.
# Gerçek bir AppImage değil: dosya yöneticileri .sh dosyalarını metin düzenleyicide açıyor, bu uzantıyı çalıştırıyor.
K=$(readlink -f "$0")
N=$(grep -anm1 '^__YUK__$' "$K" | cut -d: -f1)
if [ -n "$N" ]; then
  D=$(mktemp -d "${TMPDIR:-/tmp}/win11-kurulum.XXXXXX") || exit 1
  trap 'rm -rf "$D"' EXIT
  if ! tail -n +$((N + 1)) "$K" | tar -xz -C "$D"; then
    S="Dosya eksik inmiş, yeniden indir. / The download is incomplete, please download it again."
    echo "$S"; notify-send "Windows 11" "$S" 2>/dev/null
    exit 1
  fi
else
  D=$(dirname "$K")/..
fi
if [ -n "$DISPLAY$WAYLAND_DISPLAY" ] && python3 -c 'import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk' 2>/dev/null; then
  L=${XDG_CACHE_HOME:-$HOME/.cache}/win11-kurulum.log; mkdir -p "${L%/*}"
  python3 "$D/kurulum/kur.py" >"$L" 2>&1 </dev/null
  E=$?
  [ $E = 0 ] && rm -f "$L" && exit 0
  S="Kurulum penceresi açılamadı, ayrıntı: $L / The installer could not open, details: $L"
  echo "$S"; tail -3 "$L"; notify-send "Windows 11" "$S" 2>/dev/null
  exit $E
fi
# pencere kitaplığı yoksa penceresiz kur, sonucu bildirimle söyle
S=$(set -o pipefail; bash "$D/install.sh" 2>&1 </dev/null | tail -1)
E=$?
echo "$S"; notify-send "Windows 11" "$S" 2>/dev/null
exit $E

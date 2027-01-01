#!/bin/bash
# Windows 11 görünümünü (Xfce) kurar ya da günceller; oturum kapatmak gerekmez.
# Kullanım: ./install.sh          dil: WIN11_DIL=en ./install.sh
set -e
D=$(cd "$(dirname "$0")" && pwd)
V=${XDG_DATA_HOME:-$HOME/.local/share}
C=${XDG_CONFIG_HOME:-$HOME/.config}
E=$V/windows11-xfce
G=$(xfce4-panel --version 2>/dev/null | grep -oE '[0-9]+\.[0-9]+' | head -1)
[ "${G%%.*}" = 4 ] && [ "${G#*.}" -ge 16 ] || { echo "Bu görünüm Xfce 4.16 ve sonrasında çalışır. Kurulmadı."; exit 1; }
python3 -c 'import gi; gi.require_version("Gtk", "3.0"); from gi.repository import Gtk' 2>/dev/null || { echo "Python 3 ve GTK bulunamadı. Kurulmadı."; exit 1; }
[ "$XDG_SESSION_TYPE" != wayland ] || { echo "Bu görünüm Xfce'nin X11 oturumunda çalışır. Kurulmadı."; exit 1; }

echo "» Dosyalar kopyalanıyor"
mkdir -p "$E" "$V"/{themes,icons,sounds,fonts/selawik,dbus-1/services} "$C/autostart"
rm -rf "$E/simge" "$E/arka"
cp -r "$D/win11.py" "$D/ayar.py" "$D/dil.txt" "$D/simge" "$D/arka" "$D/kaldir.sh" "$E/"
echo "» Simgeler ve yazı tipi kuruluyor"
cp -a "$D/tema/." "$V/themes/"
cp -a "$D/ikon/." "$V/icons/"; touch "$V/icons/Windows11-Xfce"
cp -a "$D/ses/." "$V/sounds/"
cp "$D"/yazi/* "$V/fonts/selawik/"
fc-cache "$V/fonts/selawik" || true
case "$WIN11_DIL" in tr|en|de|nl|fr|es|pt) mkdir -p "$C/win11"; echo "$WIN11_DIL" > "$C/win11/dil" ;; esac
printf '[D-BUS Service]\nName=dev.win11.Xfce\nExec=/usr/bin/env python3 -I "%s/win11.py" --hizmet\n' "$E" > "$V/dbus-1/services/dev.win11.Xfce.service"
printf '[Desktop Entry]\nType=Application\nName=Windows 11\nExec=python3 -I "%s/win11.py" --hizmet\nOnlyShowIn=XFCE;\nNoDisplay=true\n' "$E" > "$C/autostart/win11-xfce.desktop"

echo "» Görünüm açılıyor"
K() { dbus-send --session --type=method_call --dest=dev.win11.Xfce /dev/win11/Xfce dev.win11.Xfce.Ac string:"$1" 2>/dev/null || true; }
dbus-send --session --print-reply --dest=org.freedesktop.DBus / org.freedesktop.DBus.ReloadConfig >/dev/null 2>&1 || true
dbus-send --session --print-reply --dest=org.freedesktop.DBus / org.freedesktop.DBus.NameHasOwner string:dev.win11.Xfce 2>/dev/null | grep -q true && { K cik; sleep 0.5; }
python3 -I "$E/ayar.py" kur
setsid python3 -I "$E/win11.py" --hizmet >/dev/null 2>&1 </dev/null &
echo "Kuruldu."

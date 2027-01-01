#!/bin/bash
# Windows 11 görünümünü (Xfce) kaldırır ve eski ayarları geri getirir.
V=${XDG_DATA_HOME:-$HOME/.local/share}
C=${XDG_CONFIG_HOME:-$HOME/.config}
E=$V/windows11-xfce
echo "» Eski ayarlar geri getiriliyor"
dbus-send --session --print-reply --dest=org.freedesktop.DBus / org.freedesktop.DBus.NameHasOwner string:dev.win11.Xfce 2>/dev/null | grep -q true && dbus-send --session --type=method_call --dest=dev.win11.Xfce /dev/win11/Xfce dev.win11.Xfce.Ac string:cik
if [ -f "$E/yedek.json" ]; then
  python3 -I "$E/ayar.py" kaldir || { echo "Eski ayarlar geri getirilemedi, bu yüzden hiçbir şey silinmedi. Masaüstünde oturum açıp yeniden dene."; exit 1; }
fi
sleep 0.5
rm -rf "${E:?}" "$V/icons/Windows11-Xfce" "$V/sounds/Windows11-Xfce" "$V"/themes/Windows11{,-Koyu}{,-xhdpi} "$V/dbus-1/services/dev.win11.Xfce.service" "$C/autostart/win11-xfce.desktop"
[ -e "$V/cinnamon/extensions/windows11@tarik" ] || [ -e "$V/gnome-shell/extensions/windows11@tarik" ] || rm -rf "$V/fonts/selawik"
fc-cache 2>/dev/null
echo "Kaldırıldı."

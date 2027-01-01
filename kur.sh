#!/bin/bash
# Tek satırla kurulum: son sürümü indirir, kurulum penceresini açar, indirdiğini siler.
# curl -fsSL https://raw.githubusercontent.com/tarikoranje-alt/windows11-xfce/main/kur.sh | bash
kur() {
  local t
  t=$(mktemp -d) || return 1
  trap "rm -rf '$t'" EXIT
  echo "Windows 11 indiriliyor / Downloading Windows 11"
  local a="${WIN11_ADRES:-https://github.com/tarikoranje-alt/windows11-xfce/releases/latest/download/Windows11-Xfce.AppImage}"
  { if command -v curl >/dev/null; then curl -fL --progress-bar -o "$t/kurulum" "$a"; else wget -q --show-progress -O "$t/kurulum" "$a"; fi; } ||
    { echo "İndirilemedi, internet bağlantını kontrol et. / Download failed, check your connection."; return 1; }
  echo "Kurulum penceresi açılıyor / Opening the installer"
  bash "$t/kurulum" </dev/null
}
kur

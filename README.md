# Windows 11 look for Xfce

*[Türkçe](README.tr.md)*

Makes the Xfce desktop look like Windows 11 and stays light.

![Start menu](ekran/baslat.jpg)

This is an unofficial fan project. It is not affiliated with, endorsed by or connected to Microsoft. The wallpaper, icons and cursors were drawn for this project; nothing is copied from Windows. The font is Selawik (© Microsoft, SIL Open Font License 1.1).

## What changes

- **Taskbar**: Start, search and apps in the middle; tray, network, sound and clock on the right
- **Start menu**: search, pinned apps, all apps, recent files, power button. Right-click an app to pin it
- **Quick settings**: Wi-Fi with a network list, Bluetooth, power mode, dark mode, do not disturb, brightness, volume, and a separate volume for each app
- **Calendar** with a focus session that silences notifications
- **Windows shortcuts** and the `Win + X` menu
- **Windows, icons, cursor, font, notifications and wallpaper**, in light and dark
- **Seven languages**: English, Türkçe, Deutsch, Nederlands, Français, Español, Português

| | |
|---|---|
| ![Quick settings](ekran/hizli.jpg) | ![Dark mode](ekran/koyu.jpg) |

## Install

**[Download Windows11-Xfce.zip](https://github.com/tarikoranje-alt/windows11-xfce/releases/latest/download/Windows11-Xfce.zip)**

1. Open the downloaded zip and extract **Windows11-Xfce.AppImage** from it.
2. Double-click that file, choose your language, then **Install now**.

There is no password and no logging out. Or paste this one line into a terminal, it opens the same window:

```
curl -fsSL https://raw.githubusercontent.com/tarikoranje-alt/windows11-xfce/main/kur.sh | bash
```

It is made for Xfce 4.16 and newer in the X11 session: Linux Mint Xfce, Xubuntu, MX Linux, Debian and Fedora Xfce.

Open the same file again to update or remove it. Removing brings your old settings back.

## Keyboard shortcuts

| Keys | |
|---|---|
| Win | Start |
| Win + S, Q | Search |
| Win + A, N | Quick settings, calendar |
| Win + X | Quick link menu |
| Win + E, I, R, L | Files, Settings, Run, lock |
| Win + P, U | Displays, Accessibility |
| Win + arrow keys | Snap left and right, maximise, minimise |
| Win + Shift + ← → | Move to the other screen |
| Win + D | Show desktop |
| Win + Ctrl + D, F4, ← → | New, close, switch desktop |
| Win + Shift + S, Win + PrtSc | Snip, whole screen |
| Win + V | Clipboard history (if Clipman is installed) |
| Ctrl + Shift + Esc | Task Manager |

## Good to know

- Tested with Xfce 4.18 and 4.20 in containers. 4.16 has not been tested.
- This is a lighter version than the GNOME, Cinnamon and KDE ones. It has no widgets board, task view or snap layouts.
- If the Docklike plugin is installed, pinned and open apps share one button as in Windows. Without it, pinned apps and open windows sit side by side.
- Your own panel is not deleted. It is put aside and comes back when you remove the look.

# Xfce için Windows 11 görünümü

*[English](README.md)*

Xfce masaüstünü Windows 11 gibi gösterir, hafif kalır.

![Başlat menüsü](ekran/baslat.jpg)

Resmi olmayan bir hayran projesidir, Microsoft ile bağı yoktur. Duvar kağıdı, simgeler ve imleçler bu proje için çizildi, Windows'tan hiçbir şey kopyalanmadı. Yazı tipi Selawik'tir (© Microsoft, SIL Open Font License 1.1).

## Neler değişir

- **Görev çubuğu**: ortada Başlat, arama ve uygulamalar; sağda tepsi, ağ, ses ve saat
- **Başlat menüsü**: arama, sabitlenen uygulamalar, tüm uygulamalar, son dosyalar, güç düğmesi. Sabitlemek için uygulamaya sağ tıkla
- **Hızlı ayarlar**: ağ listesiyle Wi-Fi, Bluetooth, güç modu, koyu tema, rahatsız etmeyin, parlaklık, ses ve her uygulamanın sesi ayrı ayrı
- **Takvim** ve bildirimleri susturan odak oturumu
- **Windows kısayolları** ve `Win + X` menüsü
- **Pencereler, simgeler, imleç, yazı tipi, bildirimler ve duvar kağıdı**, açık ve koyu
- **Yedi dil**: English, Türkçe, Deutsch, Nederlands, Français, Español, Português

| | |
|---|---|
| ![Hızlı ayarlar](ekran/hizli.jpg) | ![Koyu tema](ekran/koyu.jpg) |

## Kurulum

**[Windows11-Xfce.zip indir](https://github.com/tarikoranje-alt/windows11-xfce/releases/latest/download/Windows11-Xfce.zip)**

1. İnen zip'i aç, içindeki **Windows11-Xfce.AppImage** dosyasını çıkar.
2. O dosyaya çift tıkla, dilini seç, **Şimdi kur** de.

Parola istemez, oturumu kapatman gerekmez. İstersen şu satırı terminale yapıştır, aynı pencere açılır:

```
curl -fsSL https://raw.githubusercontent.com/tarikoranje-alt/windows11-xfce/main/kur.sh | bash
```

Xfce 4.16 ve sonrası için, X11 oturumuna yapıldı: Linux Mint Xfce, Xubuntu, MX Linux, Debian ve Fedora Xfce.

Güncellemek ya da kaldırmak için aynı dosyayı yeniden aç. Kaldırınca eski ayarların geri gelir.

## Klavye kısayolları

| Tuşlar | |
|---|---|
| Win | Başlat |
| Win + S, Q | Ara |
| Win + A, N | Hızlı ayarlar, takvim |
| Win + X | Hızlı bağlantı menüsü |
| Win + E, I, R, L | Dosyalar, Ayarlar, Çalıştır, kilitle |
| Win + P, U | Ekranlar, Erişilebilirlik |
| Win + ok tuşları | Sola ve sağa yasla, büyüt, küçült |
| Win + Shift + ← → | Öteki ekrana taşı |
| Win + D | Masaüstünü göster |
| Win + Ctrl + D, F4, ← → | Yeni masaüstü, kapat, geç |
| Win + Shift + S, Win + PrtSc | Ekran alıntısı, bütün ekran |
| Win + V | Pano geçmişi (Clipman kuruluysa) |
| Ctrl + Shift + Esc | Görev Yöneticisi |

## Bilmekte yarar var

- Xfce 4.18 ve 4.20 ile kutularda denendi. 4.16 denenmedi.
- GNOME, Cinnamon ve KDE sürümlerinden daha sadedir: widget panosu, görev görünümü ve yaslama düzenleri yoktur.
- Docklike eklentisi kuruluysa sabitlenen ve açık uygulamalar Windows'taki gibi tek düğmede olur. Yoksa yan yana durur.
- Kendi panelin silinmez, kenara alınır; görünümü kaldırınca geri gelir.

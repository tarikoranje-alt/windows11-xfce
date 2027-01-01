#!/usr/bin/env python3
"""Kurulum penceresi (GTK 3: Cinnamon ve Xfce'de her zaman hazır). install.sh ve kaldir.sh'yi düğmeyle çalıştırır;
yönetici izni istemez. Masaüstüne özgü bilgiler yanındaki ayar.json'da."""
import json, locale, os, re, subprocess, threading

import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk

D = os.path.join(os.path.dirname(os.path.realpath(__file__)), '..')
with open(os.path.join(D, 'kurulum/ayar.json'), encoding='utf-8') as f:
    A = json.load(f)
KURULU = os.path.expanduser(A['kurulu'].replace('$VERI', os.environ.get('XDG_DATA_HOME') or '~/.local/share'))
try:
    locale.setlocale(locale.LC_ALL, '')
except locale.Error:      # seçili dilin paketi bilgisayarda yok
    pass
SIRA = ('tr', 'en', 'de', 'nl', 'fr', 'es', 'pt')
DILLER = (('en', 'English'), ('tr', 'Türkçe'), ('de', 'Deutsch'), ('nl', 'Nederlands'), ('fr', 'Français'), ('es', 'Español'), ('pt', 'Português'))
AYAR = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'), 'win11/dil')      # görünüm de burayı okur
with open(os.path.join(D, 'kurulum/dil.txt'), encoding='utf-8') as f:
    SOZLUK = {p[0]: p for p in (x.rstrip('\n').split('|') for x in f if x[0] != '#') if len(p) == len(SIRA)}


def ilk_dil():
    """daha önce seçilen dil, yoksa bilgisayarınki, o da bizde yoksa İngilizce"""
    try:
        k = open(AYAR).read().strip()
    except OSError:
        k = ''
    ortam = (os.environ.get('LANGUAGE') or os.environ.get('LC_ALL') or os.environ.get('LC_MESSAGES') or os.environ.get('LANG') or '')
    return next((x for x in [k] + [o[:2] for o in ortam.split(':')] if x in SIRA), 'en')


dil = ilk_dil()
CSS = '''
.w11 { background: ZEMIN; color: YAZI; }
.w11 headerbar { background: ZEMIN; border: none; box-shadow: none; min-height: 40px; }
.w11 label { color: YAZI; font-size: 15px; }
.w11 label.baslik { font-size: 27px; font-weight: 600; }
.w11 label.soluk { font-size: 13px; color: SOLUK; }
.w11 label.uyari { background: UYARI; border-radius: 6px; padding: 10px 14px; }
.w11 label.hata { background: HATA; border-radius: 6px; padding: 10px 14px; }
.w11 button.dugme, .w11 combobox button { min-height: 34px; padding: 0 18px; border-radius: 5px; background: DUGME; border: 1px solid KENAR; box-shadow: none; text-shadow: none; }
.w11 button.dugme { min-width: 90px; }
.w11 button.dugme:hover, .w11 combobox button:hover { background: UZERI; }
.w11 button.mavi, .w11 button.mavi:hover { background: MAVI; border-color: MAVI; }
.w11 button.mavi label { color: MAVIYAZI; }
.w11 button:focus { outline: 2px solid YAZI; outline-offset: 2px; }
.w11 progressbar trough { min-height: 5px; border: none; border-radius: 3px; background: IZ; }
.w11 progressbar progress { min-height: 5px; border: none; border-radius: 3px; background: MAVI; }
'''
ACIK = dict(ZEMIN='#eef4fc', MAVIYAZI='#ffffff', SOLUK='#5c6370', UYARI='#fff4ce', HATA='#fde7e9', DUGME='#fdfdfd', KENAR='#d3d8e0', UZERI='#f3f6fa', MAVI='#0067c0', IZ='#cfd9e8', YAZI='#1b1b1b')
KOYU = dict(ZEMIN='#101a2e', MAVIYAZI='#00131f', SOLUK='#a9b3c4', UYARI='#433519', HATA='#442726', DUGME='#24304a', KENAR='#35435f', UZERI='#2c3a57', MAVI='#4cc2ff', IZ='#2b3957', YAZI='#f3f3f3')


def _(tr):
    return SOZLUK[tr][SIRA.index(dil)] if tr in SOZLUK else tr


def surum():
    try:
        m = re.search(r'(\d+)\.(\d+)', subprocess.run(A['surum'], capture_output=True, text=True, timeout=10).stdout)
    except (OSError, subprocess.TimeoutExpired):
        m = None
    return (int(m[1]), int(m[2])) if m else None


class Pencere(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_('Windows 11 Kurulumu'), default_width=860, default_height=500, resizable=False)
        self.get_style_context().add_class('w11')
        self.ust = Gtk.HeaderBar(show_close_button=True, title='')
        self.set_titlebar(self.ust)
        try:
            p = GdkPixbuf.Pixbuf.new_from_file_at_scale(os.path.join(D, A['resim']), -1, 420, True)
            p = p.new_subpixbuf(max(0, (p.get_width() - 330) // 2), 0, min(330, p.get_width()), 420)
            resim = Gtk.Image.new_from_pixbuf(p)
        except GLib.Error:
            resim = Gtk.Box()
        resim.set_size_request(330, 420)
        self.alan = Gtk.Box(hexpand=True, vexpand=True)
        kutu = Gtk.Box(spacing=36, margin_start=32, margin_end=40, margin_bottom=32, margin_top=8)
        kutu.pack_start(resim, False, False, 0)
        kutu.pack_start(self.alan, True, True, 0)
        self.add(kutu)
        self.mesgul = False
        self.connect('delete-event', lambda *_a: self.mesgul)       # kopyalama yarıda kalmasın
        self.dil_sec()

    def sayfa(self, baslik, *orta, dugmeler=()):
        """dugmeler: (yazı, işlev, mavi mi)"""
        for c in self.alan.get_children():
            c.destroy()
        k = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        k.pack_start(self.yazi(baslik, 'baslik'), False, False, 0)
        for x in orta:
            k.pack_start(x, False, False, 0)
        alt = Gtk.Box(spacing=10, halign=Gtk.Align.END)
        son = None
        for yazi, fn, mavi in dugmeler:
            b = Gtk.Button(label=yazi)
            b.get_style_context().add_class('dugme')
            b.connect('clicked', lambda _b, f=fn: f())
            alt.pack_start(b, False, False, 0)
            if mavi:
                b.get_style_context().add_class('mavi')
                son = b
        k.pack_end(alt, False, False, 0)
        self.alan.pack_start(k, True, True, 0)
        self.alan.show_all()
        if son:
            son.grab_focus()

    def yazi(self, s, *siniflar):
        y = Gtk.Label(label=s, wrap=True, xalign=0, width_chars=1, max_width_chars=44)
        for c in siniflar:
            y.get_style_context().add_class(c)
        return y

    def dil_sec(self):
        """ilk sayfa: Windows kurulumundaki gibi önce dil"""
        def degisti(l):
            global dil
            dil = l.get_active_id()
            GLib.idle_add(self.dil_sec)
        liste = Gtk.ComboBoxText(halign=Gtk.Align.START)
        for k, ad in DILLER:
            liste.append(k, ad)
        liste.set_active_id(dil)
        liste.set_size_request(240, -1)
        liste.connect('changed', degisti)
        self.set_title(_('Windows 11 Kurulumu'))
        self.sayfa(_('Dilini seç'), liste, self.yazi(_('Görev çubuğu, menüler ve masaüstü bu dilde olur.')),
                   self.yazi(_('Sonradan değiştirmek için görev çubuğunun boş yerine sağ tıkla.'), 'soluk') if A.get('dil_sonra', True) else Gtk.Box(),
                   dugmeler=[(_('Kapat'), self.close, False), (_('İleri'), self.ilk, True)])
        return GLib.SOURCE_REMOVE

    def ilk(self):
        s, en_az = surum(), tuple(A['en_az'])
        if not s or s < en_az:
            var_ = _('Bu bilgisayarda {0} {1} var.').format(A['ad'], '.'.join(map(str, s))) if s else _('Bu bilgisayarda {0} bulunamadı.').format(A['ad'])
            return self.sayfa(_('Bu bilgisayara kurulamıyor'),
                              self.yazi(_('Bu görünüm {0} {1} ve sonrasında çalışır.').format(A['ad'], '.'.join(map(str, en_az))) + ' ' + var_),
                              dugmeler=[(_('Kapat'), self.close, True)])
        if os.path.exists(KURULU):
            return self.sayfa(_('Windows 11 yüklü'), self.yazi(_('Bu sürüme güncelleyebilir ya da kaldırıp eski masaüstüne dönebilirsin.')),
                              dugmeler=[(_('Kaldır'), self.kaldir, False), (_('Güncelle'), self.kur, True)])
        self.sayfa(_("Windows 11'i yükle"), self.yazi(_('Görev çubuğu, Başlat menüsü, masaüstü ve uygulamalar Windows 11 gibi görünecek.')),
                   self.yazi(_('Dosyalarına dokunulmaz. İstediğin zaman bu pencereden kaldırabilirsin, eski ayarların geri gelir.')),
                   self.yazi(_('Resmi olmayan bir projedir, Microsoft ile bağı yoktur.'), 'soluk'),
                   dugmeler=[(_('Geri'), self.dil_sec, False), (_('Şimdi kur'), self.kur, True)])

    def calistir(self, betik, baslik, bitti):
        self.mesgul = True
        cubuk, durum = Gtk.ProgressBar(), self.yazi(_('Hazırlanıyor'), 'soluk')
        self.sayfa(baslik, cubuk, durum)
        adim = [0.05]
        cubuk.set_fraction(0.05)

        def satir(s):
            adim[0] = min(0.95, adim[0] + 0.24)
            cubuk.set_fraction(adim[0])
            durum.set_label(_(s))

        def is_():
            son, self.eksik = [], []
            try:
                p = subprocess.Popen(['bash', os.path.join(D, betik)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL, text=True, cwd='/', env={**os.environ, 'WIN11_DIL': dil})
                for s in p.stdout:
                    if s.startswith('» '):
                        GLib.idle_add(satir, s[2:].strip())
                    elif s.startswith('! '):
                        self.eksik.append(s[2:].strip())
                    elif s.strip():
                        son = son[-5:] + [s.strip()]        # hatanın nedeni çoğu zaman son satırda değil
                kod = p.wait()
            except OSError as e:
                kod, son = 1, [str(e)]
            GLib.idle_add(son_, kod, son)

        def son_(kod, son):
            self.mesgul = False
            if kod:
                self.sayfa(_('Tamamlanamadı'), self.yazi('\n'.join(_(s) for s in son), 'hata'),
                           dugmeler=[(_('Kapat'), self.close, False), (_('Yeniden dene'), self.ilk, True)])
            else:
                bitti()
        threading.Thread(target=is_, daemon=True).start()

    def kur(self):
        self.calistir('install.sh', _('Windows 11 kuruluyor'), lambda: self.sayfa(
            _('Windows 11 hazır'), self.yazi(_('Masaüstün şimdi Windows 11.')), *[self.yazi(_(e), 'uyari') for e in self.eksik],
            dugmeler=[(_('Kapat'), self.close, True)]))

    def kaldir(self):
        self.calistir('kaldir.sh', _('Windows 11 kaldırılıyor'), lambda: self.sayfa(
            _('Windows 11 kaldırıldı'), self.yazi(_('Eski masaüstün geri geldi.')), dugmeler=[(_('Kapat'), self.close, True)]))


class Uygulama(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='dev.windows11linux.Kurulum')

    def do_activate(self):
        if self.props.active_window:
            return self.props.active_window.present()
        g = Gtk.Settings.get_default()
        c = Gtk.CssProvider()
        renk = KOYU if g.props.gtk_application_prefer_dark_theme or 'dark' in (g.props.gtk_theme_name or '').lower() or 'koyu' in (g.props.gtk_theme_name or '').lower() else ACIK
        c.load_from_data(re.sub('|'.join(sorted(renk, key=len, reverse=True)), lambda m: renk[m[0]], CSS).encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), c, 900)
        Pencere(self).show_all()


Uygulama().run()

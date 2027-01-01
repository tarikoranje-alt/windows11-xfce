#!/usr/bin/env python3
"""Windows 11 görünümünün Xfce paneli: Başlat menüsü, hızlı ayarlar, takvim ve Win+X menüsü.
Oturumda bir kez açılır ve bekler; görev çubuğundaki düğmeler ve kısayollar D-Bus'tan çağırır (dev.win11.Xfce Ac)."""
import calendar, datetime, json, locale, os, subprocess, sys, threading, time, urllib.parse

os.environ['GDK_BACKEND'] = 'x11'
import gi
gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('GdkX11', '3.0')
from gi.repository import Gdk, GdkX11, Gio, GLib, GObject, Gtk, Pango

EV = os.path.dirname(os.path.realpath(__file__))
AYAR = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'), 'win11')
try:
    locale.setlocale(locale.LC_ALL, '')
except locale.Error:
    pass
SIRA = ('tr', 'en', 'de', 'nl', 'fr', 'es', 'pt')


def dil_bul():
    try:
        k = open(f'{AYAR}/dil').read().strip()
    except OSError:
        k = ''
    ortam = os.environ.get('LANGUAGE') or os.environ.get('LC_ALL') or os.environ.get('LC_MESSAGES') or os.environ.get('LANG') or ''
    return next((x for x in [k] + [o[:2] for o in ortam.split(':')] if x in SIRA), 'en')


DIL = dil_bul()
with open(f'{EV}/dil.txt', encoding='utf-8') as f:
    SOZLUK = {p[0]: p for p in (x.rstrip('\n').split('|') for x in f if x[0] != '#') if len(p) == len(SIRA)}
_ = lambda tr: SOZLUK[tr][SIRA.index(DIL)] if tr in SOZLUK else tr
YER = {'tr': 'tr_TR', 'en': 'en_US', 'de': 'de_DE', 'nl': 'nl_NL', 'fr': 'fr_FR', 'es': 'es_ES', 'pt': 'pt_PT'}[DIL]


def tarih(d, bicim):
    """ay ve gün adları seçilen dilde (o dil bilgisayarda kurulu değilse bilgisayarınki)"""
    return GLib.DateTime.new_local(d.year, d.month, d.day, 12, 0, 0).format(bicim)


def calis(*k, giris=None, sure=8):
    try:
        return subprocess.run(k, capture_output=True, text=True, timeout=sure, input=giris, env={**os.environ, 'LC_ALL': 'C.UTF-8'}).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ''


def ac(*k):
    try:
        subprocess.Popen(k, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=os.path.expanduser('~'))
        return True
    except OSError:
        return False


def ac_ilk(*l):
    """listedeki ilk kurulu programı açar"""
    return any(GLib.find_program_in_path(k[0]) and ac(*k) for k in (x if isinstance(x, tuple) else (x,) for x in l))


def xf(kanal, ad, v=None):
    """xfconf ayarı: okur ya da yazar"""
    C = Gio.bus_get_sync(Gio.BusType.SESSION)
    try:
        r = C.call_sync('org.xfce.Xfconf', '/org/xfce/Xfconf', 'org.xfce.Xfconf', 'GetProperty' if v is None else 'SetProperty',
                        GLib.Variant('(ss)', (kanal, ad)) if v is None else GLib.Variant('(ssv)', (kanal, ad, GLib.Variant('b' if isinstance(v, bool) else 's', v))), None, 0, 2000, None)
        return r.unpack()[0] if v is None else None
    except GLib.Error:
        return None         # ayar hiç yazılmamış


def arkada(fn, sonra=None):
    """yavaş işler pencereyi bekletmesin"""
    def is_():
        r = fn()
        if sonra:
            GLib.idle_add(lambda: sonra(r) and False)
    threading.Thread(target=is_, daemon=True).start()


ACIK = dict(ZEMIN='#f3f5fa', KART='#fbfcfe', KENAR='rgba(0,0,0,0.10)', CIZGI='rgba(0,0,0,0.07)', YAZI='#1b1b1b', SOLUK='#5d5d5d', UZERI='rgba(0,0,0,0.05)', MAVI='#005fb8', MAVIYAZI='#ffffff', ALT='#e9edf5', IZ='#868686', TOP='#ffffff')
KOYU = dict(ZEMIN='#242529', KART='#2f3136', KENAR='rgba(255,255,255,0.12)', CIZGI='rgba(255,255,255,0.08)', YAZI='#ffffff', SOLUK='#c5c5c5', UZERI='rgba(255,255,255,0.08)', MAVI='#4cc2ff', MAVIYAZI='#000000', ALT='#1f2024', IZ='#9a9a9a', TOP='#454545')
CSS = '''
window.w11 { background: transparent; }
.w11 * { font-family: Selawik, "Segoe UI", sans-serif; font-size: 13px; text-shadow: none; -gtk-icon-shadow: none; outline-style: none; }
.w11 .govde { background: ZEMIN; color: YAZI; border: 1px solid KENAR; border-radius: KOSE; }
.w11 label { color: YAZI; }
.w11 .soluk, .w11 .soluk label { color: SOLUK; font-size: 12px; }
.w11 .kalin { font-weight: 600; font-size: 14px; }
.w11 button { background: none; border: 1px solid transparent; box-shadow: none; border-radius: 4px; padding: 6px; min-height: 0; min-width: 0; color: YAZI; }
.w11 button:hover, .w11 button:focus { background: UZERI; }
.w11 button:focus { border-color: MAVI; }
.w11 button.kart { background: KART; border-color: CIZGI; }
.w11 button.kart:hover { background: UZERI; }
.w11 button.acik, .w11 button.acik:hover { background: MAVI; border-color: MAVI; }
.w11 button.acik image, .w11 button.acik label { color: MAVIYAZI; }
.w11 button.sol { border-radius: 4px 0 0 4px; }
.w11 button.sag { border-radius: 0 4px 4px 0; padding: 6px 9px; }
.w11 button.satir { padding: 8px 10px; }
.w11 entry { background: KART; color: YAZI; border: 1px solid CIZGI; border-radius: 18px; box-shadow: none; padding: 7px 12px; }
.w11 entry.duz { border-radius: 4px; }
.w11 entry:focus { border-color: MAVI; }
.w11 entry selection { background: MAVI; color: MAVIYAZI; }
.w11 .alt { background: ALT; border-top: 1px solid CIZGI; border-radius: 0 0 KOSE KOSE; padding: 6px 14px; }
.w11 scale { padding: 8px 10px; }
.w11 scale trough { min-height: 4px; border: none; border-radius: 2px; background: IZ; }
.w11 scale highlight { min-height: 4px; border: none; border-radius: 2px; background: MAVI; }
.w11 scale slider { min-width: 10px; min-height: 10px; margin: -8px; background: MAVI; border: 5px solid TOP; border-radius: 10px; box-shadow: 0 0 0 1px KENAR; }
.w11 scrolledwindow, .w11 viewport, .w11 list { background: none; border: none; }
.w11 scrollbar { background: none; border: none; }
.w11 scrollbar slider { background: IZ; border-radius: 3px; min-width: 4px; border: 2px solid transparent; }
.w11 .gun { border-radius: 18px; min-width: 26px; min-height: 24px; }
.w11 .bugun { background: MAVI; } .w11 .bugun label { color: MAVIYAZI; }
.w11 .oteki label { color: SOLUK; }
.w11 .cizgi { background: CIZGI; min-height: 1px; }
.w11 .uyg label { font-size: 12px; }
'''


def simge(ad, boy=16):
    r = Gtk.Image.new_from_icon_name(ad, Gtk.IconSize.MENU) if isinstance(ad, str) else Gtk.Image.new_from_gicon(ad, Gtk.IconSize.MENU)
    r.set_pixel_size(boy)
    return r


def yazi(s, *sinif, **k):
    y = Gtk.Label(label=s, xalign=k.pop('xalign', 0), ellipsize=Pango.EllipsizeMode.END, **k)
    for c in sinif:
        y.get_style_context().add_class(c)
    return y


def dugme(icerik, fn, *sinif, ipucu=None, sag=None):
    b = Gtk.Button()
    b.add(icerik)
    for c in sinif:
        b.get_style_context().add_class(c)
    b.connect('clicked', lambda _b: fn())
    if ipucu:
        b.set_tooltip_text(ipucu)
        b.get_accessible().set_name(ipucu)
    if sag:
        b.connect('button-press-event', lambda _b, e: (sag(e), True)[1] if e.button == 3 else False)
    return b


def kutu(yon, *cocuk, aralik=0, **k):
    b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if yon == 'd' else Gtk.Orientation.HORIZONTAL, spacing=aralik, **k)
    for c in cocuk:
        b.pack_start(c, False, False, 0)
    return b


def satir(ikon, ad, fn, alt=None, son=None, sag=None):
    k = kutu('y', simge(ikon, 18 if alt is None else 26), aralik=12)
    k.pack_start(yazi(ad) if alt is None else kutu('d', yazi(ad), yazi(alt, 'soluk')), True, True, 0)
    if son:
        k.pack_end(simge(son, 14), False, False, 0)
    return dugme(k, fn, 'satir', sag=sag)


def temizle(k):
    for c in k.get_children():
        c.destroy()


def kaydirici(icerik, **k):
    s = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, **k)
    s.add(icerik)
    return s


class Pencere(Gtk.Window):
    """çubuğun üstünde açılan, dışına tıklanınca kapanan yuvarlak köşeli pencere"""
    sagda, en, boy = False, 400, 400

    def __init__(self, app):
        super().__init__(type=Gtk.WindowType.TOPLEVEL, title='Windows 11', decorated=False, resizable=False, skip_taskbar_hint=True, skip_pager_hint=True, type_hint=Gdk.WindowTypeHint.UTILITY)
        self.app = app
        self.get_style_context().add_class('w11')
        self.set_keep_above(True)
        self.stick()
        g = self.get_screen().get_rgba_visual()
        if g:
            self.set_visual(g)
        self.govde = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.govde.get_style_context().add_class('govde')
        self.add(self.govde)
        self.connect('key-press-event', self._tus)
        self.connect('focus-out-event', self._cikti)
        self.connect('delete-event', lambda *_a: (self.kapat(), True)[1])
        self.kapandi = 0
        self._menu = False
        self.kur()

    def _tus(self, _w, e):
        if e.keyval == Gdk.KEY_Escape:
            self.geri() or self.kapat()
            return True
        return self.tus(e)

    def tus(self, e):
        return False

    def geri(self):
        return False

    def _cikti(self, *_a):
        if not self._menu:
            self.kapat()

    def kapat(self):
        if self.get_visible():
            self.kapandi = time.monotonic()
            self.hide()

    def degistir(self):
        # düğmeye basmak önce odağı alıp pencereyi kapatıyor: hemen ardından yeniden açılmasın
        if self.get_visible() or time.monotonic() - self.kapandi < 0.3:
            return self.kapat()
        self.goster()

    def goster(self):
        self.hazirla()
        self.govde.show_all()
        self.gorunenler()
        # ağırlıklı ekran: çubuğun durduğu
        e = Gdk.Display.get_default()
        m = e.get_primary_monitor() or e.get_monitor(0)
        a = m.get_workarea()
        en, boy = self.en, min(self.boy, a.height - 24)
        self.govde.set_size_request(en, boy)
        self.resize(en, boy)
        x = a.x + (a.width - en - 12 if self.sagda else (a.width - en) // 2)
        y = a.y + a.height - boy - 12
        self.move(x, y + 28)
        self.set_opacity(0)
        self.show()
        self.move(x, y + 28)
        self.present_with_time(GdkX11.x11_get_server_time(self.get_window()))
        t0 = time.monotonic()

        if self.sagda:
            self.set_focus(None)

        def adim(*_a):
            t = min(1, (time.monotonic() - t0) / 0.16)
            k = 1 - (1 - t) ** 3
            self.set_opacity(k)
            self.move(x, y + round(28 * (1 - k)))
            return t < 1
        self.add_tick_callback(adim)

    def hazirla(self):
        pass

    def gorunenler(self):
        pass

    def menu(self, ogeler, e=None, yer=None):
        """ogeler: (yazı, işlev) | None = çizgi. Menü açıkken pencere kapanmaz."""
        m = menu_yap(ogeler)
        self._menu = True
        m.connect('deactivate', lambda *_a: (setattr(self, '_menu', False), GLib.timeout_add(200, lambda: self.is_active() or self._menu or self.kapat())))
        m.attach_to_widget(self)
        if yer:
            m.popup_at_widget(yer, Gdk.Gravity.NORTH_EAST, Gdk.Gravity.SOUTH_EAST, None)
        else:
            m.popup_at_pointer(e)


def menu_yap(ogeler):
    m = Gtk.Menu()
    for o in ogeler:
        if o is None:
            m.append(Gtk.SeparatorMenuItem())
            continue
        i = Gtk.MenuItem(label=o[0])
        if isinstance(o[1], list):
            i.set_submenu(menu_yap(o[1]))
        else:
            i.connect('activate', lambda _i, f=o[1]: f())
        m.append(i)
    m.show_all()
    return m


def guc_menusu():
    c = lambda *k: (lambda: ac('xfce4-session-logout', *k))
    return [(_('Kilitle'), lambda: ac_ilk('xflock4')), (_('Uyku'), c('--suspend')), (_('Oturumu kapat'), c('--logout')), (_('Kapat'), c('--halt')), (_('Yeniden başlat'), c('--reboot'))]


# ------------------------------------------------------------------ Başlat
class Baslat(Pencere):
    en, boy = 640, 700
    ILK = ('xfce4-web-browser.desktop', 'firefox.desktop', 'org.mozilla.firefox.desktop', 'firefox-esr.desktop', 'thunar.desktop', 'org.xfce.thunar.desktop', 'thunar-file-manager.desktop', 'xfce-settings-manager.desktop', 'xfce4-terminal.desktop', 'org.xfce.terminal.desktop',
           'org.xfce.mousepad.desktop', 'org.xfce.ristretto.desktop', 'org.xfce.Parole.desktop', 'org.xfce.screenshooter.desktop', 'xfce4-screenshooter.desktop', 'xfce4-taskmanager.desktop', 'mintinstall.desktop', 'mx-packageinstaller.desktop', 'org.gnome.Software.desktop',
           'org.gnome.Calculator.desktop', 'galculator.desktop', 'libreoffice-writer.desktop', 'libreoffice-calc.desktop', 'thunderbird.desktop', 'org.mozilla.Thunderbird.desktop', 'org.gnome.Rhythmbox3.desktop', 'vlc.desktop', 'gimp.desktop', 'steam.desktop')

    def kur(self):
        self.ara = Gtk.Entry(placeholder_text=_('Uygulama, ayar ve belge arayın'), margin_start=32, margin_end=32, margin_top=26)
        self.ara.set_icon_from_icon_name(Gtk.EntryIconPosition.PRIMARY, 'system-search-symbolic')
        self.ara.connect('changed', lambda _e: self.suz())
        self.ara.connect('activate', lambda _e: self.ilk())
        self.govde.pack_start(self.ara, False, False, 0)
        self.sayfa = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=120, margin_start=24, margin_end=24, margin_top=18)
        self.govde.pack_start(self.sayfa, True, True, 0)
        self.ev, self.hepsi, self.bul = (Gtk.Box(orientation=Gtk.Orientation.VERTICAL) for _i in range(3))
        for ad, k in (('ev', self.ev), ('hepsi', self.hepsi), ('bul', self.bul)):
            self.sayfa.add_named(k, ad)
        alt = kutu('y')
        alt.get_style_context().add_class('alt')
        ad = GLib.get_real_name()
        ad = ad if ad not in ('', 'Unknown') else GLib.get_user_name()
        alt.pack_start(dugme(kutu('y', simge('avatar-default-symbolic', 20), yazi(ad), aralik=10), lambda: (self.kapat(), ac_ilk('mugshot', 'xfce4-about')), 'satir'), False, False, 14)
        self.guc = dugme(simge('system-shutdown-symbolic', 18), lambda: self.menu(guc_menusu(), yer=self.guc), 'satir', ipucu=_('Kapat'))
        alt.pack_end(self.guc, False, False, 14)
        self.govde.pack_end(alt, False, False, 0)
        self.izle = Gio.AppInfoMonitor.get()
        self.uyg = None
        self.izle.connect('changed', lambda _m: setattr(self, 'uyg', None))
        try:
            self.sabit = json.load(open(f'{AYAR}/xfce.json'))['sabit']
        except (OSError, ValueError, KeyError):
            self.sabit = None

    def uygulamalar(self):
        if self.uyg is None:
            l = {u.get_id(): u for u in Gio.AppInfo.get_all() if u.should_show()}
            self.uyg = dict(sorted(l.items(), key=lambda x: locale.strxfrm(x[1].get_display_name().casefold())))
        return self.uyg

    def yaz(self):
        os.makedirs(AYAR, exist_ok=True)
        with open(f'{AYAR}/xfce.json', 'w') as f:
            json.dump({'sabit': self.sabit}, f)

    def hazirla(self):
        u = self.uygulamalar()
        if self.sabit is None:
            self.sabit = []
            for i in self.ILK:
                if i in u and len(self.sabit) < 18 and u[i].get_display_name() not in [u[x].get_display_name() for x in self.sabit]:
                    self.sabit.append(i)
        self.ara.set_text('')
        self.ev_ciz()
        self.sayfa.set_visible_child_name('ev')
        self.ara.grab_focus()

    def baslik(self, ad, dug=None, fn=None):
        k = kutu('y', margin_start=12, margin_end=8, margin_bottom=8)
        k.pack_start(yazi(ad, 'kalin'), False, False, 0)
        if dug:
            k.pack_end(dugme(yazi(dug), fn, 'kart'), False, False, 0)
        return k

    def calistir(self, u):
        self.kapat()
        try:
            u.launch([], Gdk.Display.get_default().get_app_launch_context())
        except GLib.Error as e:
            print(e, file=sys.stderr)

    def sag(self, u, e):
        i = u.get_id()

        def degis():
            self.sabit = [x for x in self.sabit if x != i] if i in self.sabit else self.sabit + [i]
            self.yaz()
            self.ev_ciz()
            self.ev.show_all()
        l = [(u.get_action_name(a), lambda a=a: (self.kapat(), u.launch_action(a, None))) for a in u.list_actions()[:6]]
        self.menu(l + ([None] if l else []) + [(_("Başlangıç'tan kaldır") if i in self.sabit else _("Başlangıç'a sabitle"), degis)], e)

    def kare(self, u):
        y = yazi(u.get_display_name(), xalign=0.5, max_width_chars=11, width_chars=11, wrap=True, lines=2, justify=Gtk.Justification.CENTER, yalign=0)
        return dugme(kutu('d', simge(u.get_icon() or 'application-x-executable', 32), y, aralik=8), lambda: self.calistir(u), 'uyg', sag=lambda e: self.sag(u, e))

    def ev_ciz(self):
        temizle(self.ev)
        u = self.uygulamalar()
        self.ev.pack_start(self.baslik(_('Sabitlenmiş'), _('Tümü') + '  ›', self.hepsi_ac), False, False, 0)
        g = Gtk.Grid(column_homogeneous=True, row_spacing=6, column_spacing=2)
        for n, i in enumerate([x for x in self.sabit if x in u][:18]):
            g.attach(self.kare(u[i]), n % 6, n // 6, 1, 1)
        self.ev.pack_start(g, False, False, 0)
        self.ev.pack_start(Gtk.Box(margin_top=14), False, False, 0)
        self.ev.pack_start(self.baslik(_('Önerilen')), False, False, 0)
        l = [r for r in sorted(Gtk.RecentManager.get_default().get_items(), key=lambda r: r.get_modified() if isinstance(r.get_modified(), int) else r.get_modified().timestamp(), reverse=True)[:30] if r.is_local() and r.exists()][:6]
        if not l:
            y = yazi(_('Kullandıkça son açtıklarınız ve yeni uygulamalarınız burada görünür.'), 'soluk', margin_start=12)
            y.set_line_wrap(True)
            self.ev.pack_start(y, False, False, 0)
        g = Gtk.Grid(column_homogeneous=True, column_spacing=8)
        for n, r in enumerate(l):
            g.attach(satir(r.get_gicon() or 'text-x-generic', r.get_display_name(), lambda r=r: self.belge(r.get_uri()), alt=self.once(r)), n % 2, n // 2, 1, 1)
        self.ev.pack_start(g, False, False, 0)

    @staticmethod
    def once(r):
        m = r.get_modified()
        m = m if isinstance(m, int) else m.timestamp()
        d = datetime.datetime.fromtimestamp(m)
        return d.strftime('%H:%M') if d.date() == datetime.date.today() else tarih(d, '%e %B').strip()

    def belge(self, uri):
        self.kapat()
        try:
            Gio.AppInfo.launch_default_for_uri(uri, None)
        except GLib.Error as e:
            print(e, file=sys.stderr)

    def hepsi_ac(self):
        temizle(self.hepsi)
        self.hepsi.pack_start(self.baslik(_('Tümü'), '‹  ' + _('Geri'), self.geri), False, False, 0)
        k, harf = kutu('d'), None
        for u in self.uygulamalar().values():
            ad = u.get_display_name()
            h = ad[:1].upper()
            h = h if h.isalpha() else '#'
            if h != harf:
                harf = h
                k.pack_start(yazi(h, 'kalin', margin_start=12, margin_top=8, margin_bottom=2), False, False, 0)
            k.pack_start(satir(u.get_icon() or 'application-x-executable', ad, lambda u=u: self.calistir(u), sag=lambda e, u=u: self.sag(u, e)), False, False, 0)
        self.hepsi.pack_start(kaydirici(k), True, True, 0)
        self.hepsi.show_all()
        self.sayfa.set_visible_child_name('hepsi')

    def geri(self):
        if self.sayfa.get_visible_child_name() == 'ev':
            return False
        self.ara.set_text('')
        self.sayfa.set_visible_child_name('ev')
        self.ara.grab_focus()
        return True

    def suz(self):
        s = self.ara.get_text().strip()
        if not s:
            self.sayfa.set_visible_child_name('ev')
            return
        temizle(self.bul)
        u = self.uygulamalar()
        k = s.casefold()
        l = [x for x in u.values() if k in x.get_display_name().casefold()]
        l.sort(key=lambda x: not x.get_display_name().casefold().startswith(k))
        for grup in Gio.DesktopAppInfo.search(s):
            l += [u[i] for i in grup if i in u and u[i] not in l]
        self.sonuc = l[:7]
        dosya = [r for r in Gtk.RecentManager.get_default().get_items() if k in r.get_display_name().casefold() and r.exists()][:3]
        if not l and not dosya:
            self.bul.pack_start(yazi(_('Sonuç bulunamadı'), 'soluk', margin_start=12), False, False, 0)
        if l:
            self.bul.pack_start(self.baslik(_('En iyi eşleşme')), False, False, 0)
        for n, x in enumerate(self.sonuc):
            if n == 1:
                self.bul.pack_start(self.baslik(_('Uygulamalar')), False, False, 6)
            b = satir(x.get_icon() or 'application-x-executable', x.get_display_name(), lambda x=x: self.calistir(x), alt=(x.get_description() or _('Uygulama')) if n == 0 else None, sag=lambda e, x=x: self.sag(x, e))
            if n == 0:
                b.get_style_context().add_class('kart')
            self.bul.pack_start(b, False, False, 0)
        if dosya:
            self.bul.pack_start(self.baslik(_('Belgeler')), False, False, 6)
            for r in dosya:
                self.bul.pack_start(satir(r.get_gicon() or 'text-x-generic', r.get_display_name(), lambda r=r: self.belge(r.get_uri())), False, False, 0)
        self.bul.show_all()
        self.sayfa.set_visible_child_name('bul')

    def ilk(self):
        if self.sayfa.get_visible_child_name() == 'bul' and self.sonuc:
            self.calistir(self.sonuc[0])

    def tus(self, e):
        # odak nerede olursa olsun yazmaya başlayınca arar
        if not self.ara.is_focus() and e.string and e.string.isprintable() and e.string != ' ' and not e.state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.MOD1_MASK):
            self.ara.grab_focus_without_selecting()
            self.ara.set_position(-1)
            return self.ara.event(e)
        return False


# ------------------------------------------------------------------ sistem bilgileri
def vekil(ad, yol, arayuz):
    try:
        p = Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SYSTEM, Gio.DBusProxyFlags.DO_NOT_AUTO_START, None, ad, yol, arayuz, None)
        return p if p.get_name_owner() else None
    except GLib.Error:
        return None


def ozellik(p, ad, v=None):
    if v is None:
        o = p.get_cached_property(ad)
        return o.unpack() if o is not None else None
    p.call('org.freedesktop.DBus.Properties.Set', GLib.Variant('(ssv)', (p.get_interface_name(), ad, v)), Gio.DBusCallFlags.NONE, 5000, None, None)


class Ses:
    """pactl ile: çıkış, düzey ve uygulama başına ses"""
    @staticmethod
    def json(*k):
        try:
            return json.loads(calis('pactl', '-f', 'json', 'list', *k) or '[]')
        except ValueError:
            return []

    @staticmethod
    def oran(o):
        v = [int(k['value_percent'].strip(' %')) for k in (o.get('volume') or {}).values()]
        return max(v) if v else 0

    @classmethod
    def oku(cls):
        ad = calis('pactl', 'get-default-sink').strip()
        o = next((x for x in cls.json('sinks') if x['name'] == ad), None) if ad else None
        return (min(100, cls.oran(o)), o['mute']) if o else None

    @staticmethod
    def simge(d):
        return 'audio-volume-muted-symbolic' if not d or d[1] or d[0] == 0 else f"audio-volume-{'low' if d[0] < 34 else 'medium' if d[0] < 67 else 'high'}-symbolic"


class Ag:
    var = property(lambda s: bool(GLib.find_program_in_path('nmcli')))

    @staticmethod
    def bol(s):
        """nmcli -t çıktısı: ':' ile ayrılır, içindekiler '\\:' olur"""
        o, c = [''], iter(s)
        for h in c:
            if h == '\\':
                o[-1] += next(c, '')
            elif h == ':':
                o.append('')
            else:
                o[-1] += h
        return o

    @classmethod
    def oku(cls):
        """(wifi aygıtı var mı, açık mı, bağlı ağın adı, güç, kablolu mu)"""
        d = [cls.bol(s) for s in calis('nmcli', '-t', '-f', 'TYPE,STATE,CONNECTION', 'device').splitlines()]
        w = [x for x in d if x[0] == 'wifi']
        b = next((x[2] for x in w if x[1].startswith('connected')), None)
        guc = next((int(x[1] or 0) for x in map(cls.bol, calis('nmcli', '-t', '-f', 'IN-USE,SIGNAL', 'device', 'wifi', 'list', '--rescan', 'no').splitlines()) if x[0] == '*'), 0) if b else 0
        return bool(w), calis('nmcli', 'radio', 'wifi').strip() == 'enabled', b, guc, any(x[0] == 'ethernet' and x[1].startswith('connected') for x in d)

    @classmethod
    def liste(cls, tara=False):
        l = {}
        for x in map(cls.bol, calis('nmcli', '-t', '-f', 'IN-USE,SSID,SIGNAL,SECURITY', 'device', 'wifi', 'list', '--rescan', 'yes' if tara else 'no', sure=20).splitlines()):
            if len(x) == 4 and x[1] and (x[1] not in l or x[0] == '*' or int(x[2]) > l[x[1]][1] and not l[x[1]][0]):
                l[x[1]] = (x[0] == '*', int(x[2] or 0), x[3] not in ('', '--'))
        return sorted(l.items(), key=lambda x: (not x[1][0], -x[1][1]))

    @staticmethod
    def simge(d):
        var, acik, bagli, guc, kablo = d
        if bagli:
            return f"network-wireless-signal-{'excellent' if guc > 80 else 'good' if guc > 55 else 'ok' if guc > 30 else 'weak'}-symbolic"
        return 'network-wired-symbolic' if kablo else 'network-wireless-offline-symbolic' if var else 'network-offline-symbolic'


def wifi_baglan(ad, sifre):
    """Parolayla bağlanır, oldu mu döndürür. nmcli'ye parola ancak komut satırında verilebiliyor, orada başka kullanıcılar görür; bu yüzden doğrudan D-Bus."""
    N, NM, B = 'org.freedesktop.NetworkManager', '/org/freedesktop/NetworkManager', Gio.bus_get_sync(Gio.BusType.SYSTEM)
    cagir = lambda yol, ar, m, v=None: B.call_sync(N, yol, ar, m, v, None, 0, 10000, None).unpack()
    oku = lambda yol, ar, a: cagir(yol, 'org.freedesktop.DBus.Properties', 'Get', GLib.Variant('(ss)', (ar, a)))[0]
    adb = ad.encode()
    try:
        for c in cagir(NM, N, 'GetDevices')[0]:
            if oku(c, f'{N}.Device', 'DeviceType') != 2:
                continue
            aglar = [a for a in cagir(c, f'{N}.Device.Wireless', 'GetAllAccessPoints')[0] if bytes(oku(a, f'{N}.AccessPoint', 'Ssid')) == adb]
            if not aglar:
                continue
            a = max(aglar, key=lambda a: oku(a, f'{N}.AccessPoint', 'Strength'))
            bag, etkin = cagir(NM, N, 'AddAndActivateConnection', GLib.Variant('(a{sa{sv}}oo)', ({'802-11-wireless-security': {'psk': GLib.Variant('s', sifre)}}, c, a)))[:2]
            for _i in range(100):
                try:
                    d = oku(etkin, f'{N}.Connection.Active', 'State')
                except GLib.Error:      # bağlantı düştüyse nesnesi de gider
                    d = 4
                if d == 2:
                    return True
                if d > 2:
                    break
                time.sleep(0.3)
            cagir(bag, f'{N}.Settings.Connection', 'Delete')       # yanlış parolalı kayıt kalmasın
            return False
    except GLib.Error as h:
        print('Wi-Fi:', h.message, file=sys.stderr)
    return False


class Isik:
    """ekran parlaklığı: logind üzerinden, yetki istemeden"""
    K = '/sys/class/backlight'

    def __init__(self):
        try:
            self.ad = sorted(os.listdir(self.K))[0]
            self.son = int(open(f'{self.K}/{self.ad}/max_brightness').read())
        except (OSError, IndexError, ValueError):
            self.ad = None

    def oku(self):
        try:
            return round(int(open(f'{self.K}/{self.ad}/brightness').read()) * 100 / self.son) if self.ad else None
        except OSError:
            return None

    def yaz(self, y):
        try:
            Gio.bus_get_sync(Gio.BusType.SYSTEM).call('org.freedesktop.login1', '/org/freedesktop/login1/session/auto', 'org.freedesktop.login1.Session', 'SetBrightness',
                GLib.Variant('(ssu)', ('backlight', self.ad, max(1, round(self.son * y / 100)))), None, Gio.DBusCallFlags.NONE, 2000, None, None)
        except GLib.Error as e:
            print(e, file=sys.stderr)


# ------------------------------------------------------------------ hızlı ayarlar
class Hizli(Pencere):
    sagda, en, boy = True, 360, 330

    def kur(self):
        self.isik, self.bizden, self.bekle = Isik(), False, {}
        self.sayfa = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=160, margin_start=20, margin_end=20, margin_top=20)
        self.govde.pack_start(self.sayfa, True, True, 0)
        self.ana, self.alt_sayfa = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.sayfa.add_named(self.ana, 'ana')
        self.sayfa.add_named(self.alt_sayfa, 'alt')
        self.izgara = Gtk.Grid(column_homogeneous=True, column_spacing=12, row_spacing=12)
        self.ana.pack_start(self.izgara, False, False, 0)
        self.k = {
            'wifi': self.kutucuk('Wi-Fi', 'network-wireless-symbolic', self.wifi, self.wifi_sayfa),
            'bt': self.kutucuk('Bluetooth', 'bluetooth-active-symbolic', self.bt),
            'guc': self.kutucuk(_('Güç modu'), 'power-profile-balanced-symbolic', self.guc),
            'koyu': self.kutucuk(_('Koyu tema'), 'weather-clear-night-symbolic', lambda: (self.app.gorunum(not self.app.koyu), self.taze())),
            'sus': self.kutucuk(_('Rahatsız etmeyin'), 'notifications-disabled-symbolic', self.sus),
        }
        self.s_isik = self.surgu('display-brightness-symbolic', lambda v: self.isik.yaz(v))
        self.s_ses = self.surgu('audio-volume-high-symbolic', self.ses_yaz, lambda: (calis('pactl', 'set-sink-mute', '@DEFAULT_SINK@', 'toggle'), self.taze()), self.ses_sayfa)
        self.ana.pack_start(self.s_isik[0], False, False, 0)
        self.ana.pack_start(self.s_ses[0], False, False, 0)
        alt = kutu('y')
        alt.get_style_context().add_class('alt')
        self.pil_s, self.pil_y = simge('battery-good-symbolic'), yazi('')
        self.pil = dugme(kutu('y', self.pil_s, self.pil_y, aralik=8), lambda: (self.kapat(), ac('xfce4-power-manager-settings')), 'satir')
        alt.pack_start(self.pil, False, False, 0)
        alt.pack_end(dugme(simge('preferences-system-symbolic'), lambda: (self.kapat(), ac('xfce4-settings-manager')), 'satir', ipucu=_('Ayarlar')), False, False, 0)
        alt.pack_end(dugme(simge('camera-photo-symbolic'), lambda: (self.kapat(), GLib.timeout_add(250, lambda: ac('xfce4-screenshooter') and False)), 'satir', ipucu=_('Ekran alıntısı')), False, False, 0)
        self.govde.pack_end(alt, False, False, 0)

    def kutucuk(self, ad, ikon, fn, sayfa=None):
        s = simge(ikon, 18)
        b = dugme(s, fn, 'kart', *(['sol'] if sayfa else []), ipucu=ad)
        b.set_size_request(-1, 46)
        k = kutu('y')
        k.pack_start(b, True, True, 0)
        o = None
        if sayfa:
            o = dugme(simge('go-next-symbolic', 12), sayfa, 'kart', 'sag', ipucu=ad)
            k.pack_start(o, False, False, 0)
        y = yazi(ad, xalign=0.5, max_width_chars=14)
        return dict(kok=kutu('d', k, y, aralik=6), b=[x for x in (b, o) if x], s=s, y=y)

    def yak(self, ad, acik, ikon=None, yazi_=None):
        for b in self.k[ad]['b']:
            (b.get_style_context().add_class if acik else b.get_style_context().remove_class)('acik')
        if ikon:
            self.k[ad]['s'].set_from_icon_name(ikon, Gtk.IconSize.MENU)
            self.k[ad]['s'].set_pixel_size(18)
        if yazi_:
            self.k[ad]['y'].set_text(yazi_)

    def surgu(self, ikon, fn, tikla=None, sayfa=None):
        s = simge(ikon, 18)
        k = kutu('y', dugme(s, tikla or (lambda: None), 'satir'), aralik=4)
        c = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 2)
        c.set_draw_value(False)

        def degisti(_c):
            # sürüklerken saniyede en çok 20 kez yazılır
            if not self.bizden and fn not in self.bekle:
                self.bekle[fn] = GLib.timeout_add(50, lambda: (self.bekle.pop(fn), fn(round(c.get_value())))and False)
        c.connect('value-changed', degisti)
        k.pack_start(c, True, True, 0)
        if sayfa:
            k.pack_start(dugme(simge('go-next-symbolic', 12), sayfa, 'satir', ipucu=_('Ses karıştırıcı')), False, False, 0)
        return k, c, s

    def ses_yaz(self, v):
        calis('pactl', 'set-sink-mute', '@DEFAULT_SINK@', '1' if v == 0 else '0')
        calis('pactl', 'set-sink-volume', '@DEFAULT_SINK@', f'{v}%')
        self.s_ses[2].set_from_icon_name(Ses.simge((v, False)), Gtk.IconSize.MENU)
        self.s_ses[2].set_pixel_size(18)
        self.app.durum_sonra()

    # ---- durum
    def hazirla(self):
        self.sayfa.set_visible_child_name('ana')
        self.sayfa.set_transition_duration(0)
        self.dizili = None
        self.oku(self.topla())
        self.sayfa.set_transition_duration(160)

    def topla(self):
        """bütün bilgiler tek seferde; ayrı ayrı programlar aynı anda sorulur"""
        r, isler = {}, dict(ag=Ag.oku, ses=Ses.oku, sus=lambda: bool(xf('xfce4-notifyd', '/do-not-disturb')))
        l = [threading.Thread(target=lambda a=a, f=f: r.__setitem__(a, f())) for a, f in isler.items()]
        [t.start() for t in l]
        [t.join() for t in l]
        return r

    def taze(self):
        arkada(self.topla, self.oku)

    def oku(self, d):
        self.bizden = True
        ag = d['ag']
        self.gor = {'wifi': ag[0], 'koyu': True, 'sus': True}
        self.yak('wifi', ag[1], Ag.simge(ag) if ag[1] else 'network-wireless-offline-symbolic', ag[2] or 'Wi-Fi')
        b = vekil('org.bluez', self.app.bt_yol(), 'org.bluez.Adapter1') if self.app.bt_yol() else None
        self.gor['bt'] = b is not None
        if b:
            self.yak('bt', bool(ozellik(b, 'Powered')))
        g = self.guc_vekil()
        a = ozellik(g, 'ActiveProfile') if g else None
        self.gor['guc'] = a is not None
        if a:
            self.yak('guc', a != 'balanced', f'power-profile-{a}-symbolic', _({'power-saver': 'Güç tasarrufu', 'performance': 'Yüksek performans'}.get(a, 'Dengeli')))
        self.yak('koyu', self.app.koyu)
        self.yak('sus', d['sus'])
        dizi = [x for x in ('wifi', 'bt', 'guc', 'koyu', 'sus') if self.gor.get(x)]
        if dizi != self.dizili:
            self.dizili = dizi
            for c in self.izgara.get_children():
                self.izgara.remove(c)
            for n, x in enumerate(dizi):
                self.izgara.attach(self.k[x]['kok'], n % 3, n // 3, 1, 1)
            self.izgara.show_all()
        i = self.isik.oku()
        if i is not None:
            self.s_isik[1].set_value(i)
        self.isik_var = i is not None
        s = d['ses']
        self.ses_var = s is not None
        if s:
            self.s_ses[1].set_value(0 if s[1] else s[0])
            self.s_ses[2].set_from_icon_name(Ses.simge(s), Gtk.IconSize.MENU)
            self.s_ses[2].set_pixel_size(18)
        p = vekil('org.freedesktop.UPower', '/org/freedesktop/UPower/devices/DisplayDevice', 'org.freedesktop.UPower.Device')
        self.pil_var = bool(p) and bool(ozellik(p, 'IsPresent')) and ozellik(p, 'Type') == 2
        if self.pil_var:
            y, sarj = round(ozellik(p, 'Percentage') or 0), ozellik(p, 'State') in (1, 4, 5)
            self.pil_y.set_text(f'%{y}' if DIL == 'tr' else f'{y}%')
            self.pil_s.set_from_icon_name(f"battery-level-{y // 10 * 10}{'-charging' if sarj else ''}-symbolic", Gtk.IconSize.MENU)
        self.boy = 112 + (len(dizi) + 2) // 3 * 84 + 44 * (self.isik_var + self.ses_var)
        self.gorunenler()
        self.bizden = False

    def gorunenler(self):
        self.s_isik[0].set_visible(self.isik_var)
        self.s_ses[0].set_visible(self.ses_var)
        self.pil.set_visible(self.pil_var)

    # ---- düğmeler
    def wifi(self):
        a = 'acik' in self.k['wifi']['b'][0].get_style_context().list_classes()
        arkada(lambda: calis('nmcli', 'radio', 'wifi', 'off' if a else 'on'), lambda _r: self.taze())

    def bt(self):
        b = vekil('org.bluez', self.app.bt_yol(), 'org.bluez.Adapter1')
        if b:
            ozellik(b, 'Powered', GLib.Variant('b', not ozellik(b, 'Powered')))
            GLib.timeout_add(400, lambda: self.taze() and False)

    @staticmethod
    def guc_vekil():
        return vekil('org.freedesktop.UPower.PowerProfiles', '/org/freedesktop/UPower/PowerProfiles', 'org.freedesktop.UPower.PowerProfiles') or vekil('net.hadess.PowerProfiles', '/net/hadess/PowerProfiles', 'net.hadess.PowerProfiles')

    def guc(self):
        g = self.guc_vekil()
        l = [p['Profile'] for p in ozellik(g, 'Profiles') or []] if g else []
        if l:
            ozellik(g, 'ActiveProfile', GLib.Variant('s', l[(l.index(ozellik(g, 'ActiveProfile')) + 1) % len(l)]))
            GLib.timeout_add(250, lambda: self.taze() and False)

    def sus(self):
        xf('xfce4-notifyd', '/do-not-disturb', not xf('xfce4-notifyd', '/do-not-disturb'))
        self.taze()

    # ---- alt sayfalar
    def alt_ac(self, ad):
        temizle(self.alt_sayfa)
        self.alt_sayfa.pack_start(kutu('y', dugme(simge('go-previous-symbolic'), self.geri, 'satir', ipucu=_('Geri')), yazi(ad, 'kalin'), aralik=8), False, False, 0)
        k = kutu('d')
        self.alt_sayfa.pack_start(kaydirici(k), True, True, 0)
        self.alt_sayfa.show_all()
        self.sayfa.set_visible_child_name('alt')
        self.boy = 430
        a = Gdk.Display.get_default()
        a = (a.get_primary_monitor() or a.get_monitor(0)).get_workarea()
        self.govde.set_size_request(self.en, self.boy)
        self.move(a.x + a.width - self.en - 12, a.y + a.height - self.boy - 12)
        return k

    def geri(self):
        if self.sayfa.get_visible_child_name() == 'ana':
            return False
        self.kapat()
        self.kapandi = 0
        self.goster()
        return True

    def wifi_sayfa(self):
        k = self.alt_ac('Wi-Fi')

        def ciz(l):
            if self.sayfa.get_visible_child_name() != 'alt' or not k.get_parent():
                return
            temizle(k)
            for ad, (bagli, guc, sifreli) in l:
                k.pack_start(satir(Ag.simge((1, 1, 1, guc, 0)), ad + (' · ' + _('Bağlı') if bagli else ''), lambda a=(ad, bagli, sifreli): self.baglan(k, *a), son='changes-prevent-symbolic' if sifreli else None), False, False, 0)
            c = Gtk.Box(margin_top=6, margin_bottom=6)
            c.get_style_context().add_class('cizgi')
            k.pack_start(c, False, False, 0)
            k.pack_start(dugme(yazi(_('Daha fazla Wi-Fi ayarı')), lambda: (self.kapat(), ac_ilk('nm-connection-editor')), 'satir'), False, False, 0)
            k.show_all()
        arkada(Ag.liste, lambda l: (ciz(l), arkada(lambda: Ag.liste(True), ciz)))

    def baglan(self, k, ad, bagli, sifreli, sifre=None):
        if bagli:
            arkada(lambda: calis('nmcli', 'connection', 'down', 'id', ad), lambda _r: self.wifi_sayfa())
            return
        kayitli = ad in [Ag.bol(s)[0] for s in calis('nmcli', '-t', '-f', 'NAME', 'connection').splitlines()]
        if sifreli and not kayitli and sifre is None:
            self.sifre_sor(k, ad)
            return
        temizle(k)
        k.pack_start(yazi(_('Bağlanıyor…'), 'soluk', margin_start=10), False, False, 0)
        k.show_all()
        if sifre is not None:
            arkada(lambda: wifi_baglan(ad, sifre), lambda oldu: (self.wifi_sayfa() if oldu else self.sifre_sor(k, ad, True), self.app.durum_sonra()))
        else:
            fn = (lambda: calis('nmcli', '--wait', '25', 'connection', 'up', 'id', ad, sure=30)) if kayitli else (lambda: calis('nmcli', '--wait', '25', 'device', 'wifi', 'connect', ad, sure=30))
            arkada(fn, lambda _r: (self.wifi_sayfa(), self.app.durum_sonra()))

    def sifre_sor(self, k, ad, yanlis=False):
        temizle(k)
        e = Gtk.Entry(visibility=False, placeholder_text=_('Ağ güvenlik anahtarı'), input_purpose=Gtk.InputPurpose.PASSWORD)
        e.get_style_context().add_class('duz')
        git = lambda *_a: e.get_text() and self.baglan(k, ad, False, True, e.get_text())
        e.connect('activate', git)
        uyari = [yazi(_('Bu ağa bağlanılamadı. Parolayı denetleyip yeniden dene.'), 'soluk', margin_start=10, wrap=True, max_width_chars=36)] if yanlis else []
        for x in [yazi(ad, 'kalin', margin_start=10), *uyari, e, dugme(yazi(_('Bağlan'), xalign=0.5), git, 'acik')]:
            k.pack_start(x, False, False, 5)
        k.show_all()
        e.grab_focus()

    def ses_sayfa(self):
        k = self.alt_ac(_('Ses'))

        def ciz(d):
            temizle(k)
            ad, cikis, uyg = d
            k.pack_start(yazi(_('Çıkış aygıtı'), 'kalin', margin_start=10, margin_bottom=4), False, False, 0)
            for c in cikis:
                k.pack_start(satir('audio-speakers-symbolic', c['description'], lambda n=c['name']: (calis('pactl', 'set-default-sink', n), self.ses_sayfa()), son='object-select-symbolic' if c['name'] == ad else None), False, False, 0)
            k.pack_start(yazi(_('Ses karıştırıcı'), 'kalin', margin_start=10, margin_top=12, margin_bottom=4), False, False, 0)
            if not uyg:
                k.pack_start(yazi(_('Ses çalan uygulama yok'), 'soluk', margin_start=10), False, False, 0)
            for u in uyg:
                p, n = u.get('properties', {}), str(u['index'])
                k.pack_start(yazi(p.get('application.name') or p.get('media.name') or '?', margin_start=10, margin_top=4), False, False, 0)
                self.bizden = True
                s = self.surgu('audio-volume-high-symbolic', lambda v, n=n: calis('pactl', 'set-sink-input-volume', n, f'{v}%'), lambda n=n: calis('pactl', 'set-sink-input-mute', n, 'toggle'))
                s[1].set_value(min(100, Ses.oran(u)))
                self.bizden = False
                k.pack_start(s[0], False, False, 0)
            k.show_all()
        arkada(lambda: (calis('pactl', 'get-default-sink').strip(), Ses.json('sinks'), Ses.json('sink-inputs')), ciz)


# ------------------------------------------------------------------ takvim ve odak
class Takvim(Pencere):
    sagda, en, boy = True, 334, 440

    def kur(self):
        self.odak_dk, self.bitis, self.sustu = 30, 0, False
        self.ust = yazi('', 'kalin', margin_start=16, margin_top=16, margin_bottom=12)
        self.govde.pack_start(self.ust, False, False, 0)
        c = Gtk.Box()
        c.get_style_context().add_class('cizgi')
        self.govde.pack_start(c, False, False, 0)
        self.ay_y = yazi('', 'kalin')
        k = kutu('y', margin_start=16, margin_end=10, margin_top=10)
        k.pack_start(self.ay_y, True, True, 0)
        for ikon, n in (('go-up-symbolic', -1), ('go-down-symbolic', 1)):
            k.pack_start(dugme(simge(ikon, 12), lambda n=n: self.kaydir(n), 'satir'), False, False, 0)
        self.govde.pack_start(k, False, False, 0)
        self.g = Gtk.Grid(column_homogeneous=True, row_homogeneous=True, margin_start=10, margin_end=10, margin_bottom=6)
        self.govde.pack_start(self.g, True, True, 0)
        self.connect('scroll-event', lambda _w, e: self.kaydir(1 if e.direction == Gdk.ScrollDirection.DOWN or e.direction == Gdk.ScrollDirection.SMOOTH and e.delta_y > 0 else -1))
        self.add_events(Gdk.EventMask.SCROLL_MASK)
        alt = kutu('y')
        alt.get_style_context().add_class('alt')
        self.az, self.cok = dugme(yazi('−'), lambda: self.sure(-1), 'satir', ipucu=_('Azalt')), dugme(yazi('+'), lambda: self.sure(1), 'satir', ipucu=_('Artır'))
        self.dk = yazi('', xalign=0.5, width_chars=8)
        self.ody = yazi('')
        for x in (self.az, self.dk, self.cok):
            alt.pack_start(x, False, False, 0)
        alt.pack_end(dugme(self.ody, self.odak, 'kart'), False, False, 0)
        self.govde.pack_end(alt, False, False, 0)

    def hazirla(self):
        b = datetime.date.today()
        self.yil, self.ay = b.year, b.month
        s = tarih(b, {'tr': '%e %B %A', 'en': '%A, %B %e'}.get(DIL, '%A, %e %B')).strip()
        self.ust.set_text(s[:1].upper() + s[1:])
        self.ciz()
        self.odak_yaz()

    def kaydir(self, n):
        a = self.yil * 12 + self.ay - 1 + n
        self.yil, self.ay = a // 12, a % 12 + 1
        self.ciz()
        self.g.show_all()

    def ciz(self):
        temizle(self.g)
        a = tarih(datetime.date(self.yil, self.ay, 1), '%OB')
        self.ay_y.set_text(f'{a[:1].upper()}{a[1:]} {self.yil}')
        pazar = DIL in ('en', 'pt')
        l = calendar.Calendar(6 if pazar else 0).monthdatescalendar(self.yil, self.ay)
        while len(l) < 6:
            l.append([x + datetime.timedelta(7) for x in l[-1]])
        bugun = datetime.date.today()
        for i, d in enumerate(l[0]):
            self.g.attach(yazi(tarih(d, '%a')[:2], 'soluk', xalign=0.5), i, 0, 1, 1)
        for y, h in enumerate(l):
            for i, d in enumerate(h):
                k = Gtk.Box(halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
                c = k.get_style_context()
                c.add_class('gun')
                c.add_class('bugun') if d == bugun else c.add_class('oteki') if d.month != self.ay else None
                k.pack_start(yazi(str(d.day), xalign=0.5), True, True, 0)
                self.g.attach(k, i, y + 1, 1, 1)

    def sure(self, n):
        a = 15 if self.odak_dk + (n < 0) * -1 >= 30 else 5
        self.odak_dk = max(5, min(240, self.odak_dk + n * a))
        self.odak_yaz()

    def odak_yaz(self):
        s = self.bitis
        k = max(0, round(s - time.time())) if s else 0
        self.dk.set_text(f'{k // 60}:{k % 60:02}' if s else f"{self.odak_dk}{_(' dk')}")
        self.ody.set_text(_('Bitir') if s else _('Odaklan'))
        for x in (self.az, self.cok):
            x.set_sensitive(not s)

    def odak(self):
        N = ('xfce4-notifyd', '/do-not-disturb')
        if self.bitis:
            self.bitis = 0
            if self.sustu:
                xf(*N, False)
            self.sustu = False
        else:
            self.bitis = time.time() + self.odak_dk * 60
            self.sustu = not xf(*N)
            if self.sustu:
                xf(*N, True)
            GLib.timeout_add(500, self.say)
        self.odak_yaz()

    def say(self):
        if not self.bitis:
            return False
        if time.time() >= self.bitis:
            self.odak()
            GLib.timeout_add(500, lambda: ac('notify-send', '-a', 'Windows 11', '-i', 'appointment-soon', _('Odak oturumu bitti')) and False)
            return False
        if self.get_visible():
            self.odak_yaz()
        return True


# ------------------------------------------------------------------ hizmet
class WinTusu:
    """Win tuşuna tek başına basılıp bırakıldığını anlar. Tuşu yakalamaz, yalnızca dinler:
    Xfce'ye kısayol olarak verilseydi Win+ok gibi tuşlar pencere yöneticisine ulaşmazdı. Hiçbir tuş kaydedilmez."""

    def __init__(self, fn, acik):
        import ctypes as c
        self.c, self.fn, self.acik, self.tek = c, fn, acik, False
        X, Xi = c.CDLL('libX11.so.6'), c.CDLL('libXi.so.6')
        X.XOpenDisplay.restype, X.XOpenDisplay.argtypes = c.c_void_p, [c.c_char_p]
        X.XDefaultRootWindow.restype, X.XDefaultRootWindow.argtypes = c.c_ulong, [c.c_void_p]
        X.XKeysymToKeycode.restype, X.XKeysymToKeycode.argtypes = c.c_ubyte, [c.c_void_p, c.c_ulong]
        X.XNextEvent.argtypes = X.XGetEventData.argtypes = X.XFreeEventData.argtypes = [c.c_void_p, c.c_void_p]
        X.XGrabKeyboard.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_int, c.c_int, c.c_ulong]
        X.XUngrabKeyboard.argtypes = [c.c_void_p, c.c_ulong]
        for f in (X.XPending, X.XFlush, X.XConnectionNumber):
            f.argtypes = [c.c_void_p]

        class Maske(c.Structure):
            _fields_ = [('aygit', c.c_int), ('boy', c.c_int), ('maske', c.POINTER(c.c_ubyte))]

        class Cerez(c.Structure):
            _fields_ = [('tur', c.c_int), ('seri', c.c_ulong), ('gonderilen', c.c_int), ('ekran', c.c_void_p), ('uzanti', c.c_int), ('olay', c.c_int), ('cerez', c.c_uint), ('veri', c.c_void_p)]

        class Ham(c.Structure):
            _fields_ = [('tur', c.c_int), ('seri', c.c_ulong), ('gonderilen', c.c_int), ('ekran', c.c_void_p), ('uzanti', c.c_int), ('olay', c.c_int), ('zaman', c.c_ulong), ('aygit', c.c_int), ('kaynak', c.c_int), ('kod', c.c_int)]

        self.X, self.Cerez, self.Ham = X, Cerez, Ham
        self.d = X.XOpenDisplay(None)
        if not self.d:
            raise OSError('X11 yok')
        self.kok = X.XDefaultRootWindow(self.d)
        ana, alt = c.c_int(2), c.c_int(2)
        Xi.XIQueryVersion.argtypes = [c.c_void_p, c.c_void_p, c.c_void_p]
        Xi.XIQueryVersion(self.d, c.byref(ana), c.byref(alt))
        bit = (c.c_ubyte * 4)()
        for o in (13, 14, 15):      # ham tuş basma, bırakma, fare düğmesi
            bit[o >> 3] |= 1 << (o & 7)
        m = Maske(1, 4, bit)        # 1: bütün ana aygıtlar
        Xi.XISelectEvents.argtypes = [c.c_void_p, c.c_ulong, c.c_void_p, c.c_int]
        Xi.XISelectEvents(self.d, self.kok, c.byref(m), 1)
        X.XFlush(self.d)
        self.kodlar = {X.XKeysymToKeycode(self.d, s) for s in (0xffeb, 0xffec)} - {0}
        self.tampon = (c.c_long * 24)()
        GLib.io_add_watch(X.XConnectionNumber(self.d), GLib.PRIORITY_DEFAULT, GLib.IO_IN, self.oku)

    def bos(self):
        """Klavye başkasında mı (kilit ekranı, açık bir menü)? O zaman karışma"""
        s = self.X.XGrabKeyboard(self.d, self.kok, 1, 1, 1, 0)
        if s == 0:
            self.X.XUngrabKeyboard(self.d, 0)
            self.X.XFlush(self.d)
        return s == 0

    def oku(self, *_a):
        while self.X.XPending(self.d):
            self.X.XNextEvent(self.d, self.tampon)
            o = self.Cerez.from_buffer(self.tampon)
            if o.tur != 35 or not self.X.XGetEventData(self.d, self.tampon):
                continue
            h = self.Ham.from_address(o.veri)
            win = o.olay != 15 and h.kod in self.kodlar
            if o.olay == 14 and win:
                if self.tek and (self.acik() or self.bos()):
                    self.fn()
                self.tek = False
            elif o.olay != 14:
                self.tek = win
            self.X.XFreeEventData(self.d, self.tampon)
        return True


class Hizmet:
    ARAYUZ = '<node><interface name="dev.win11.Xfce"><method name="Ac"><arg type="s" direction="in"/></method></interface></node>'

    def __init__(self):
        self.tema_oku()
        self.css = Gtk.CssProvider()
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), self.css, 900)
        self.boya()
        Gtk.Settings.get_default().connect('notify::gtk-theme-name', lambda *_a: (self.tema_oku(), self.boya()))
        self.p, self.simgeler, self.bekleyen = {}, {}, 0
        Gio.bus_own_name(Gio.BusType.SESSION, 'dev.win11.Xfce', Gio.BusNameOwnerFlags.NONE, self.baglandi, None, lambda *_a: Gtk.main_quit())
        try:
            self.win = WinTusu(lambda: self.ac('baslat'), lambda: any(p.get_visible() for p in self.p.values()))
        except (OSError, AttributeError) as h:
            print('Win tuşu dinlenemiyor:', h, file=sys.stderr)
        # görev çubuğundaki ağ ve ses simgeleri
        self.izle('pactl', 'subscribe')
        self.izle('nmcli', 'monitor')
        GLib.timeout_add_seconds(60, lambda: self.durum() or True)
        self.durum()
        # ilk açılış beklemesin: menü boşta kurulur
        GLib.timeout_add(1500, lambda: self.al('baslat').uygulamalar() and False)

    def baglandi(self, bag, _ad):
        bag.register_object('/dev/win11/Xfce', Gio.DBusNodeInfo.new_for_xml(self.ARAYUZ).interfaces[0], self.cagri, None, None)

    def cagri(self, _b, _g, _y, _a, _m, par, inv):
        inv.return_value(None)
        GLib.idle_add(lambda: self.ac(par.unpack()[0]) and False)

    def tema_oku(self):
        self.koyu = (Gtk.Settings.get_default().props.gtk_theme_name or '').lower().endswith(('-koyu', '-dark'))

    def boya(self):
        import re
        renk = {**(KOYU if self.koyu else ACIK), 'KOSE': '8px' if Gdk.Screen.get_default().is_composited() else '0'}
        self.css.load_from_data(re.sub(r'\b(' + '|'.join(sorted(renk, key=len, reverse=True)) + r')\b', lambda m: renk[m[0]], CSS).encode())

    def al(self, ad):
        if ad not in self.p:
            self.p[ad] = {'baslat': Baslat, 'hizli': Hizli, 'takvim': Takvim}[ad](self)
        return self.p[ad]

    def ac(self, ad):
        for a, p in self.p.items():
            if a != ad:
                p.kapat()
        if ad in ('baslat', 'hizli', 'takvim'):
            self.al(ad).degistir()
        elif ad == 'ara':
            p = self.al('baslat')
            if not p.get_visible():
                p.kapandi = 0
                p.degistir()
        elif ad == 'x':
            self.x()
        elif ad in ('koyu', 'acik'):
            self.gorunum(ad == 'koyu')
        elif ad == 'cik':
            Gtk.main_quit()

    def x(self):
        a = lambda *l: (lambda: ac_ilk(*l))
        m = menu_yap([
            (_('Yüklü uygulamalar'), a('mintinstall', 'mx-packageinstaller', 'gnome-software', 'pamac-manager', 'synaptic-pkexec', 'dnfdragora')), (_('Güç seçenekleri'), a('xfce4-power-manager-settings')), (_('Aygıt bilgileri'), a('hardinfo2', 'hardinfo', 'xfce4-about')),
            (_('Ağ bağlantıları'), a('nm-connection-editor')), (_('Disk yönetimi'), a('gnome-disks', 'gparted')), (_('Terminal'), a(('exo-open', '--launch', 'TerminalEmulator'), 'xfce4-terminal')), None,
            (_('Görev Yöneticisi'), a('xfce4-taskmanager', 'gnome-system-monitor')), (_('Ayarlar'), a('xfce4-settings-manager')), (_('Dosya Gezgini'), a(('exo-open', '--launch', 'FileManager'), 'thunar')), (_('Ara'), lambda: self.ac('ara')), (_('Çalıştır'), a(('xfce4-appfinder', '--collapsed'))), None,
            (_('Kapat veya oturumu kapat'), guc_menusu())])
        self.xm = m
        e = Gdk.Display.get_default()
        w = (e.get_primary_monitor() or e.get_monitor(0)).get_workarea()
        r = Gdk.Rectangle()
        r.x, r.y, r.width, r.height = w.x + w.width // 2, w.y + w.height - 8, 1, 1
        m.popup_at_rect(Gdk.get_default_root_window(), r, Gdk.Gravity.NORTH, Gdk.Gravity.SOUTH, None)

    def bt_yol(self):
        """ilk Bluetooth aygıtı"""
        try:
            if not Gio.bus_get_sync(Gio.BusType.SYSTEM).call_sync('org.freedesktop.DBus', '/', 'org.freedesktop.DBus', 'NameHasOwner', GLib.Variant('(s)', ('org.bluez',)), None, 0, 1000, None).unpack()[0]:
                return None
            r = Gio.bus_get_sync(Gio.BusType.SYSTEM).call_sync('org.bluez', '/', 'org.freedesktop.DBus.ObjectManager', 'GetManagedObjects', None, None, 0, 1500, None).unpack()[0]
            return next((y for y, a in sorted(r.items()) if 'org.bluez.Adapter1' in a), None)
        except GLib.Error:
            return None

    def gorunum(self, koyu):
        self.koyu = koyu
        subprocess.run([sys.executable, '-I', f'{EV}/ayar.py', 'koyu' if koyu else 'acik'], timeout=20)
        self.boya()

    # ---- çubuktaki simgeler: düğmelerin .desktop dosyasındaki ad değişince panel kendisi yeniler
    def izle(self, *k):
        def oku(akis, sonuc):
            try:
                s = akis.read_line_finish_utf8(sonuc)[0]
            except GLib.Error:
                return
            if s is None:
                return
            if k[0] != 'pactl' or 'sink' in s or 'server' in s:
                self.durum_sonra()
            akis.read_line_async(0, None, oku)
        try:
            p = Gio.Subprocess.new(k, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_SILENCE)
        except GLib.Error:
            return
        setattr(self, '_' + k[0], p)
        a = Gio.DataInputStream.new(p.get_stdout_pipe())
        a.read_line_async(0, None, oku)

    def durum_sonra(self):
        if not self.bekleyen:
            self.bekleyen = GLib.timeout_add(250, lambda: (setattr(self, 'bekleyen', 0), self.durum()) and False)

    def durum(self):
        arkada(lambda: {'ag': Ag.simge(Ag.oku()), 'ses': Ses.simge(Ses.oku())}, self.durum_yaz)

    def durum_yaz(self, d):
        if not hasattr(self, 'dugme_yeri'):
            try:
                self.dugme_yeri = json.load(open(f'{EV}/dugmeler.json'))
            except (OSError, ValueError):
                self.dugme_yeri = {}
        for ad, s in d.items():
            y = self.dugme_yeri.get(ad, '')
            if self.simgeler.get(ad) == s or not os.path.exists(y):
                continue
            self.simgeler[ad] = s
            l = [f'Icon={s}\n' if x.startswith('Icon=') else x for x in open(y, encoding='utf-8')]
            with open(y + '.y', 'w', encoding='utf-8') as f:
                f.writelines(l)
            os.replace(y + '.y', y)


if __name__ == '__main__':
    GLib.set_prgname('win11-xfce')
    h = Hizmet()
    if len(sys.argv) > 1 and sys.argv[1] != '--hizmet':
        GLib.timeout_add(300, lambda: h.ac(sys.argv[1]) and False)
    Gtk.main()
    for a in ('_pactl', '_nmcli'):
        if hasattr(h, a):
            getattr(h, a).force_exit()

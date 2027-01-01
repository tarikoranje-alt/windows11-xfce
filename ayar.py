#!/usr/bin/env python3
"""Xfce ayarları: ayar.py kur | kaldir | acik | koyu. Değişen her ayarın eskisi yedek.json'da durur.
Kullanıcının paneli silinmez: bizimki ayrı numarayla eklenir, kaldırınca eskisi yeniden gösterilir."""
import json, os, shutil, subprocess, sys, time

import warnings
import gi
warnings.filterwarnings('ignore', category=DeprecationWarning)
from gi.repository import Gio, GLib

EV = os.path.dirname(os.path.realpath(__file__))
YEDEK = f'{EV}/yedek.json'
CFG = os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config')
CAGIR = lambda ad: f'dbus-send --session --type=method_call --dest=dev.win11.Xfce /dev/win11/Xfce dev.win11.Xfce.Ac string:{ad}'
BUS = Gio.bus_get_sync(Gio.BusType.SESSION)
V = GLib.Variant
TEMA = {'acik': ('Windows11', 'win-masaustu-3b.jpg'), 'koyu': ('Windows11-Koyu', 'win-koyu-masaustu-3b.jpg')}


def xf(is_, imza, *k):
    r = BUS.call_sync('org.xfce.Xfconf', '/org/xfce/Xfconf', 'org.xfce.Xfconf', is_, V(imza, k), None, 0, 5000, None)
    return r.get_child_value(0) if r.n_children() else None


def oku(kanal, ad):
    """GVariant ya da None"""
    try:
        return xf('GetProperty', '(ss)', kanal, ad).get_variant()
    except GLib.Error:
        return None


def hepsi(kanal, kok='/'):
    try:
        return xf('GetAllProperties', '(ss)', kanal, kok).unpack()
    except GLib.Error:
        return {}


koy = lambda kanal, ad, v: xf('SetProperty', '(ssv)', kanal, ad, v)


def sil(kanal, ad, alt=False):
    try:
        xf('ResetProperty', '(ssb)', kanal, ad, alt)
    except GLib.Error:
        pass


# ------------------------------------------------------------------ yedek
try:
    Y = json.load(open(YEDEK, encoding='utf-8'))
except (OSError, ValueError):
    Y = {}


def yedek_yaz():
    with open(YEDEK + '.y', 'w', encoding='utf-8') as f:
        json.dump(Y, f, ensure_ascii=False, indent=0)
    os.replace(YEDEK + '.y', YEDEK)


def yaz(kanal, ad, v):
    """eskisini bir kez saklayıp yazar"""
    k = f'{kanal} {ad}'
    e = oku(kanal, ad)
    Y.setdefault('ayar', {}).setdefault(k, [e.print_(True) if e is not None else None, None])[1] = v.print_(True)
    koy(kanal, ad, v)


def kaldir_kayitli(kanal, ad):
    """kaydı saklayıp siler"""
    e = oku(kanal, ad)
    if e is not None:
        Y.setdefault('ayar', {}).setdefault(f'{kanal} {ad}', [e.print_(True), None])
        sil(kanal, ad)


def bildirim_yenile():
    """bildirim hizmeti konumu yalnız açılışta okur; ilk bildirimde kendiliğinden yeniden açılır"""
    subprocess.run(['pkill', '-u', str(os.getuid()), '-x', 'xfce4-notifyd'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def geri(k, eski, bizim):
    """yalnız hâlâ bizim değerimiz duruyorsa"""
    kanal, ad = k.split(' ', 1)
    e = oku(kanal, ad)
    if (e.print_(True) if e is not None else None) != bizim:
        return
    if eski is not None:
        koy(kanal, ad, GLib.Variant.parse(None, eski, None, None))
    elif '/file-icons/show-' in ad:
        koy(kanal, ad, V('b', True))        # xfdesktop silinen kaydı eski değeriyle geri yazabiliyor; Xfce'nin varsayılanı zaten açık
    else:
        sil(kanal, ad)


# ------------------------------------------------------------------ görünüm
def ekranlar():
    """duvar kağıdı kaydı olan ve bağlı ekranlar"""
    l = {a.rsplit('/', 1)[0] for a in hepsi('xfce4-desktop', '/backdrop') if a.endswith('/last-image')}
    try:
        gi.require_version('Gdk', '3.0')
        from gi.repository import Gdk
        s = Gdk.Screen.get_default()
        l |= {f'/backdrop/screen0/monitor{s.get_monitor_plug_name(i)}/workspace0' for i in range(s.get_n_monitors()) if s.get_monitor_plug_name(i)}
    except Exception as e:      # ekran adı alınamazsa kayıtlılarla yetinilir
        print(e, file=sys.stderr)
    return sorted(l)


def gorunum(ad):
    tema, resim = TEMA[ad]
    buyuk = oku('xsettings', '/Gdk/WindowScalingFactor')
    pen = tema + ('-xhdpi' if buyuk and buyuk.unpack() > 1 else '')
    for yol in ekranlar():
        e = oku('xfce4-desktop', f'{yol}/last-image')
        ilk = f'xfce4-desktop {yol}/last-image' not in Y.get('ayar', {})
        if ilk or e and e.unpack().startswith(EV):       # kullanıcı sonradan kendi resmini seçtiyse ona dokunulmaz
            yaz('xfce4-desktop', f'{yol}/last-image', V('s', f'{EV}/arka/{resim}'))
            yaz('xfce4-desktop', f'{yol}/image-style', V('i', 5))
    yaz('xsettings', '/Net/ThemeName', V('s', tema))
    yaz('xfwm4', '/general/theme', V('s', pen))
    yaz('xfce4-notifyd', '/theme', V('s', tema))
    # GTK 4 uygulamaları açık/koyu tercihini buradan okur
    if gs := gsettings():
        Y.setdefault('renk', gs.get_string('color-scheme'))
        gs.set_string('color-scheme', 'prefer-dark' if ad == 'koyu' else 'prefer-light')
        Gio.Settings.sync()
    yedek_yaz()


def gsettings():
    s = Gio.SettingsSchemaSource.get_default()
    s = s and s.lookup('org.gnome.desktop.interface', True)
    return Gio.Settings.new('org.gnome.desktop.interface') if s and s.has_key('color-scheme') else None


def kisayollar():
    """xfce ilk değişiklikte hazır kısayolları 'custom' altına kopyalar; o yapılmadıysa burada yapılır"""
    K = 'xfce4-keyboard-shortcuts'
    for grup in ('commands', 'xfwm4'):
        if oku(K, f'/{grup}/custom/override') is None:
            for a, v in hepsi(K, f'/{grup}/default').items():
                if isinstance(v, str):
                    koy(K, a.replace('/default/', '/custom/', 1), V('s', v))
            yaz(K, f'/{grup}/custom/override', V('b', True))
            Y.setdefault('kopya', []).append(grup)
    var_ = GLib.find_program_in_path
    komut = {'<Super>s': CAGIR('ara'), '<Super>q': CAGIR('ara'), '<Super>a': CAGIR('hizli'), '<Super>n': CAGIR('takvim'), '<Super>x': CAGIR('x'),
             '<Super>e': 'exo-open --launch FileManager', '<Super>i': 'xfce4-settings-manager', '<Super>r': 'xfce4-appfinder --collapsed', '<Super>l': 'xflock4', '<Super>p': 'xfce4-display-settings --minimal',
             '<Super>u': 'xfce4-accessibility-settings', '<Shift><Super>s': 'xfce4-screenshooter -r', '<Super>Print': 'xfce4-screenshooter -f', '<Primary><Shift>Escape': 'xfce4-taskmanager', '<Super>v': 'xfce4-popup-clipman'}
    for tus in ('Super_L', 'Super_R'):       # Win tuşunu win11.py dinler; burada kalırsa Win'li bütün kısayolları yutar
        kaldir_kayitli(K, f'/commands/custom/{tus}')
    for tus, k in komut.items():
        if var_(k.split()[0]):
            yaz(K, f'/commands/custom/{tus}', V('s', k))
    for tus, k in {'<Super>Left': 'tile_left_key', '<Super>Right': 'tile_right_key', '<Super>Up': 'maximize_window_key', '<Super>Down': 'hide_window_key', '<Super>d': 'show_desktop_key',
                   '<Primary><Super>Left': 'left_workspace_key', '<Primary><Super>Right': 'right_workspace_key', '<Primary><Super>d': 'add_workspace_key', '<Primary><Super>F4': 'del_active_workspace_key',
                   '<Shift><Super>Left': 'move_window_to_monitor_left_key', '<Shift><Super>Right': 'move_window_to_monitor_right_key'}.items():
        for ad, v in hepsi(K, '/xfwm4/custom').items():      # xfwm4 her işe tek tuş tanır, eskisi kalırsa hangisinin geçerli olacağı belli olmaz
            if v == k and ad != f'/xfwm4/custom/{tus}':
                kaldir_kayitli(K, ad)
        yaz(K, f'/xfwm4/custom/{tus}', V('s', k))


# ------------------------------------------------------------------ görev çubuğu
def panel_var():
    return BUS.call_sync('org.freedesktop.DBus', '/', 'org.freedesktop.DBus', 'NameHasOwner', V('(s)', ('org.xfce.Panel',)), None, 0, 3000, None).unpack()[0]


def panel_dur():
    if panel_var():
        subprocess.run(['xfce4-panel', '-q'], timeout=15, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _i in range(50):
            if not panel_var():
                break
            time.sleep(0.1)
        time.sleep(0.3)


def panel_ac():
    subprocess.Popen(['xfce4-panel'], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


PANEL_RENK = {'acik': '#e9edf5', 'koyu': '#1f2024'}      # tools/xfce.py RENK['panel'] ile aynı


def panel_denetle(renk):
    """Panel, pencere yöneticisi temasını yenilerken açılırsa boş ya da temasız kalabiliyor: ekrandaki rengine bakılır, tutmazsa yeniden açılır"""
    try:
        gi.require_version('Gdk', '3.0')
        from gi.repository import Gdk
        kok, e = Gdk.get_default_root_window(), Gdk.Display.get_default()
        g = (e.get_primary_monitor() or e.get_monitor(0)).get_geometry()
        def tamam():
            b = Gdk.pixbuf_get_from_window(kok, g.x + g.width // 25, g.y + g.height - 6, 1, 1)
            return b and all(abs(a - int(renk[i:i + 2], 16)) < 7 for a, i in zip(b.get_pixels()[:3], (1, 3, 5)))
        for deneme in range(3):
            for _i in range(25):
                time.sleep(0.2)
                if tamam():
                    return
            if deneme < 2:
                subprocess.run(['xfce4-panel', '-r'], timeout=15, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as h:
        print(h, file=sys.stderr)


def masaustu(*adlar):
    for d in [os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share')] + (os.environ.get('XDG_DATA_DIRS') or '/usr/local/share:/usr/share').split(':'):
        for a in adlar:
            if os.path.exists(f'{d}/applications/{a}'):
                return f'{d}/applications/{a}'
    return None


def panel_kur():
    P = 'xfce4-panel'
    panel_dur()
    eski = oku(P, '/panels')
    Y['panel'] = {'eski': eski.print_(True) if eski is not None else None}
    tut = hepsi(P)
    no = next(n for n in range(11, 99) if not any(a.startswith(f'/panels/panel-{n}') for a in tut))
    ids, sira = [], iter(range(no * 100 + 1, no * 100 + 99))
    dugmeler = {}

    def ekle(tur, **ayar):
        n = next(sira)
        koy(P, f'/plugins/plugin-{n}', V('s', tur))
        for a, v in ayar.items():
            koy(P, f'/plugins/plugin-{n}/{a.replace("_", "-")}', v)
        ids.append(n)
        return n

    def firlat(ad, ikon, komut, dosya=None, tut=None):
        n = ekle('launcher', items=V('av', [V('s', f'{ad}.desktop')]), show_label=V('b', False), disable_tooltips=V('b', False), arrow_position=V('u', 4))
        d = f'{CFG}/xfce4/panel/launcher-{n}'
        os.makedirs(d, exist_ok=True)
        Y['panel'].setdefault('klasor', []).append(d)
        if dosya:
            shutil.copyfile(dosya, f'{d}/{ad}.desktop')
        else:
            with open(f'{d}/{ad}.desktop', 'w', encoding='utf-8') as f:
                f.write(f'[Desktop Entry]\nVersion=1.0\nType=Application\nName={cev(tut or ad)}\nExec={komut}\nIcon={ikon}\nStartupNotify=false\nTerminal=false\n')
        if ad in ('ag', 'ses'):
            dugmeler[ad] = f'{d}/{ad}.desktop'

    ekle('separator', expand=V('b', True), style=V('u', 0))
    firlat('baslat', f'{EV}/simge/basla.svg', CAGIR('baslat'), tut='Başlat')
    firlat('ara', 'win11-ara-symbolic', CAGIR('ara'), tut='Ara')
    sabit = [x for x in (masaustu('thunar.desktop', 'org.xfce.thunar.desktop', 'thunar-file-manager.desktop'), tarayici(), masaustu('xfce4-terminal.desktop', 'org.xfce.terminal.desktop'), masaustu('xfce-settings-manager.desktop')) if x]
    if any(os.path.exists(f'{d}/xfce4/panel/plugins/docklike.desktop') for d in ('/usr/share', '/usr/local/share')):
        n = ekle('docklike')        # sabitlenenler ile açık pencereler tek düğmede
        with open(f'{CFG}/xfce4/panel/docklike-{n}.rc', 'w') as f:
            f.write('[user]\npinned=' + ''.join(x + ';' for x in sabit) + '\nindicatorStyle=1\nindicatorOrientation=0\n')
        Y['panel'].setdefault('dosya', []).append(f'{CFG}/xfce4/panel/docklike-{n}.rc')
    else:
        for x in sabit:
            firlat(os.path.basename(x)[:-8], '', '', dosya=x)
        ekle('tasklist', show_labels=V('b', False), grouping=V('u', 1), show_handle=V('b', False), flat_buttons=V('b', True), show_wireframes=V('b', False), show_tooltips=V('b', True))
    ekle('separator', expand=V('b', True), style=V('u', 0))
    ekle('systray', square_icons=V('b', True), size_max=V('u', 18), icon_size=V('i', 18), menu_is_primary=V('b', False))
    firlat('ag', 'network-wireless-symbolic', CAGIR('hizli'), tut='Hızlı Ayarlar')
    firlat('ses', 'audio-volume-high-symbolic', CAGIR('hizli'), tut='Hızlı Ayarlar')
    gun = '%d.%m.%Y' if DIL in ('tr', 'de') else '%d/%m/%Y' if DIL in ('fr', 'es', 'pt') else '%d-%m-%Y' if DIL == 'nl' else '%m/%d/%Y'
    saat = '%l:%M %p' if DIL == 'en' and '_US' in os.environ.get('LC_TIME', os.environ.get('LANG', '')) else '%H:%M'
    ekle('clock', mode=V('u', 2), command=V('s', CAGIR('takvim')), digital_layout=V('u', 1), digital_time_format=V('s', saat), digital_date_format=V('s', gun), digital_format=V('s', f'{saat}%n{gun}'),
         digital_time_font=V('s', 'Selawik 9'), digital_date_font=V('s', 'Selawik 9'), tooltip_format=V('s', '%A %d %B %Y'))
    ekle('showdesktop')
    p = f'/panels/panel-{no}'
    for a, v in dict(position=V('s', 'p=8;x=0;y=0'), length=V('u', 100), length_adjust=V('b', False), position_locked=V('b', True), size=V('u', 48), icon_size=V('u', 24), mode=V('u', 0), nrows=V('u', 1),
                     autohide_behavior=V('u', 0), enable_struts=V('b', True), background_style=V('u', 0), output_name=V('s', 'Primary'), plugin_ids=V('av', [V('i', i) for i in ids])).items():
        koy(P, f'{p}/{a.replace("_", "-")}', v)
    koy(P, '/panels', V('av', [V('i', no)]))
    yaz(P, '/panels/dark-mode', V('b', False))
    Y['panel'].update(no=no, ids=ids)
    with open(f'{EV}/dugmeler.json', 'w') as f:
        json.dump(dugmeler, f)
    yedek_yaz()
    panel_ac()


def tarayici():
    u = Gio.AppInfo.get_default_for_type('x-scheme-handler/https', False)
    return u.get_filename() if u and hasattr(u, 'get_filename') else masaustu('xfce4-web-browser.desktop', 'firefox.desktop')


def panel_geri():
    P, y = 'xfce4-panel', Y.get('panel')
    if not y:
        return
    panel_dur()
    su = oku(P, '/panels')
    if su and su.unpack() == [y.get('no')]:
        koy(P, '/panels', GLib.Variant.parse(None, y['eski'], None, None)) if y['eski'] else sil(P, '/panels')
    if 'no' in y:
        sil(P, f'/panels/panel-{y["no"]}', True)
    for n in y.get('ids', []):
        sil(P, f'/plugins/plugin-{n}', True)
    for d in y.get('klasor', []):
        if os.path.basename(d).startswith('launcher-'):
            shutil.rmtree(d, ignore_errors=True)
    for f in y.get('dosya', []):
        if os.path.exists(f):
            os.remove(f)
    return True


# ------------------------------------------------------------------
SIRA = ('tr', 'en', 'de', 'nl', 'fr', 'es', 'pt')
ortam = os.environ.get('WIN11_DIL') or ''
if ortam not in SIRA:
    try:
        ortam = open(f'{CFG}/win11/dil').read().strip()
    except OSError:
        ortam = ''
DIL = ortam if ortam in SIRA else next((x for x in [(os.environ.get('LC_ALL') or os.environ.get('LC_MESSAGES') or os.environ.get('LANG') or '')[:2]] if x in SIRA), 'en')


def cev(tr):
    for x in open(f'{EV}/dil.txt', encoding='utf-8'):
        p = x.rstrip('\n').split('|')
        if len(p) == len(SIRA) and p[0] == tr:
            return p[SIRA.index(DIL)]
    return tr


def kur():
    yeni = 'panel' not in Y
    for a, v in {'/Net/IconThemeName': 'Windows11-Xfce', '/Gtk/CursorThemeName': 'Windows11-Xfce', '/Net/SoundThemeName': 'Windows11-Xfce', '/Gtk/FontName': 'Selawik 10', '/Gtk/DecorationLayout': 'menu:minimize,maximize,close'}.items():
        yaz('xsettings', a, V('s', v))
    yaz('xfwm4', '/general/button_layout', V('s', 'O|HMC'))
    yaz('xfwm4', '/general/title_alignment', V('s', 'left'))
    yaz('xfwm4', '/general/title_font', V('s', 'Selawik 9'))
    yaz('xfwm4', '/general/tile_on_move', V('b', True))
    yaz('xfce4-notifyd', '/notify-location', V('u', 3))
    if yeni:
        bildirim_yenile()
    for a, v in {'show-home': False, 'show-filesystem': False, 'show-trash': True}.items():
        yaz('xfce4-desktop', f'/desktop-icons/file-icons/{a}', V('b', v))
    if yeni:
        kisayollar()
        yedek_yaz()
    su = oku('xsettings', '/Net/ThemeName')
    ad = 'koyu' if not yeni and su and su.unpack() == 'Windows11-Koyu' else 'acik'
    gorunum(ad)
    if yeni:
        time.sleep(0.6)         # pencere yöneticisi temayı yüklesin
        panel_kur()
    elif panel_var():           # yenilenen tema dosyaları ancak yeniden açılınca okunur
        subprocess.run(['xfce4-panel', '-r'], timeout=15, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(0.5)
    panel_denetle(PANEL_RENK[ad])


def kaldir():
    if not Y:
        return
    panel = panel_geri()
    try:
        for k, (eski, bizim) in Y.get('ayar', {}).items():
            geri(k, eski, bizim)
        for grup in Y.get('kopya', []):       # kısayollar biz kurmadan önce hiç değiştirilmemişti
            sil('xfce4-keyboard-shortcuts', f'/{grup}/custom', True)
        gs = gsettings()
        if gs and Y.get('renk') and gs.get_string('color-scheme') in ('prefer-dark', 'prefer-light'):
            gs.set_string('color-scheme', Y['renk'])
            Gio.Settings.sync()
        bildirim_yenile()
        os.remove(YEDEK)
    finally:
        if panel:
            time.sleep(0.6)
            panel_ac()


{'kur': kur, 'kaldir': kaldir, 'acik': lambda: gorunum('acik'), 'koyu': lambda: gorunum('koyu')}[sys.argv[1]]()

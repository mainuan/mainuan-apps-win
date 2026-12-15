"""Smart install guide: before installing a Windows program, look for a native Linux
version (or a good free alternative) that is available in the system's software store.

Nothing is installed or opened here: the user decides. Availability is checked with the
system's own catalogs (AppStream, apt, Flatpak), never by opening the store.
"""
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from core import pe


@dataclass
class Suggestion:
    name: str                 # name shown to the user
    appstream_id: str = ''    # e.g. org.freecad.FreeCAD (store deep link)
    pkg: str = ''             # apt package, e.g. freecad
    kind: str = 'alternative'  # 'native' = same program for Linux, 'alternative' = similar free app
    source: str = 'native'     # where it comes from: 'flatpak' (preferred) or 'native' (APT / AppStream)


S = Suggestion

# (regex over the Windows product name / file name, [suggestions in order of preference])
_TABLE = (
    (r'autodesk fusion|fusion ?360|autocad|inventor|solidworks|solid edge|\bcreo\b|\bcatia\b|sketchup|\brhino\b|revit',
     [S('FreeCAD', 'org.freecad.FreeCAD', 'freecad'), S('LibreCAD', 'org.librecad.librecad', 'librecad')]),
    (r'photoshop|photopea|paint\.?net|paintshop|affinity photo|clip studio|paint tool sai',
     [S('GIMP', 'org.gimp.GIMP', 'gimp'), S('Krita', 'org.kde.krita', 'krita')]),
    (r'illustrator|coreldraw|affinity designer|\bxara\b',
     [S('Inkscape', 'org.inkscape.Inkscape', 'inkscape')]),
    (r'lightroom|capture one|\bdxo\b|photolab',
     [S('darktable', 'org.darktable.Darktable', 'darktable'), S('RawTherapee', 'com.rawtherapee.RawTherapee', 'rawtherapee')]),
    (r'premiere|vegas pro|camtasia|filmora|davinci|movavi|powerdirector|pinnacle studio|windows movie maker',
     [S('Kdenlive', 'org.kde.kdenlive', 'kdenlive'), S('Shotcut', 'org.shotcut.Shotcut', 'shotcut')]),
    (r'after effects|\bmotion 5\b|hitfilm',
     [S('Blender', 'org.blender.Blender', 'blender')]),
    (r'microsoft (office|word|excel|powerpoint|365)|\bword\b.*microsoft|wps office|office 20\d\d|openoffice',
     [S('LibreOffice', 'org.libreoffice.LibreOffice', 'libreoffice')]),
    (r'notepad\+\+|notepad ?plus|ultraedit|editplus|sublime text',
     [S('Kate', 'org.kde.kate', 'kate'), S('Geany', 'org.geany.Geany', 'geany')]),
    (r'7-?zip|winrar|winzip|bandizip|peazip',
     [S('Ark', 'org.kde.ark', 'ark'), S('PeaZip', 'io.github.peazip.PeaZip', 'peazip')]),
    (r'\bvlc\b',
     [S('VLC', 'org.videolan.VLC', 'vlc', 'native')]),
    (r'potplayer|kmplayer|mpc-?hc|media player classic|gom player|windows media player',
     [S('VLC', 'org.videolan.VLC', 'vlc'), S('MPV', 'io.mpv.Mpv', 'mpv')]),
    (r'google chrome|chrome browser|microsoft edge|internet explorer|\bopera\b',
     [S('Firefox', 'org.mozilla.firefox', 'firefox'), S('Chromium', 'org.chromium.Chromium', 'chromium-browser')]),
    (r'mozilla firefox|\bfirefox\b',
     [S('Firefox', 'org.mozilla.firefox', 'firefox', 'native')]),
    (r'\bbrave\b',
     [S('Brave', 'com.brave.Browser', '', 'native')]),
    (r'thunderbird',
     [S('Thunderbird', 'org.mozilla.Thunderbird', 'thunderbird', 'native')]),
    (r'microsoft outlook|\boutlook\b|mailbird|windows live mail',
     [S('Thunderbird', 'org.mozilla.Thunderbird', 'thunderbird'), S('KMail', 'org.kde.kmail2', 'kmail')]),
    (r'spotify',
     [S('Spotify', 'com.spotify.Client', 'spotify-client', 'native')]),
    (r'discord',
     [S('Discord', 'com.discordapp.Discord', 'discord', 'native')]),
    (r'telegram',
     [S('Telegram', 'org.telegram.desktop', 'telegram-desktop', 'native')]),
    (r'whatsapp',
     [S('WhatsApp for Linux', 'com.github.eneshecan.WhatsAppForLinux', '')]),
    (r'\bsignal\b',
     [S('Signal', 'org.signal.Signal', 'signal-desktop', 'native')]),
    (r'\bskype\b',
     [S('Skype', 'com.skype.Client', 'skypeforlinux', 'native')]),
    (r'\bzoom\b',
     [S('Zoom', 'us.zoom.Zoom', 'zoom', 'native')]),
    (r'microsoft teams|\bteams\b',
     [S('Teams for Linux', 'com.github.IsmaelMartinez.teams_for_linux', '')]),
    (r'\bslack\b',
     [S('Slack', 'com.slack.Slack', 'slack-desktop', 'native')]),
    (r'\bsteam\b',
     [S('Steam', 'com.valvesoftware.Steam', 'steam-installer', 'native')]),
    (r'epic games|gog galaxy|ubisoft connect|uplay|\bea app\b|battle\.net',
     [S('Heroic Games Launcher', 'com.heroicgameslauncher.hgl', ''), S('Lutris', 'net.lutris.Lutris', 'lutris')]),
    (r'minecraft',
     [S('Prism Launcher', 'org.prismlauncher.PrismLauncher', '')]),
    (r'obs studio|obs-studio|xsplit|streamlabs',
     [S('OBS Studio', 'com.obsproject.Studio', 'obs-studio', 'native')]),
    (r'audacity|goldwave|sound forge|wavepad',
     [S('Audacity', 'org.audacityteam.Audacity', 'audacity', 'native')]),
    (r'\bblender\b|3ds max|\bmaya\b|cinema 4d',
     [S('Blender', 'org.blender.Blender', 'blender', 'native')]),
    (r'handbrake',
     [S('HandBrake', 'fr.handbrake.ghb', 'handbrake', 'native')]),
    (r'qbittorrent|utorrent|bittorrent|vuze|\bdeluge\b',
     [S('qBittorrent', 'org.qbittorrent.qBittorrent', 'qbittorrent')]),
    (r'filezilla|winscp|cyberduck',
     [S('FileZilla', 'org.filezillaproject.Filezilla', 'filezilla')]),
    (r'teamviewer|anydesk|ultraviewer|remote desktop',
     [S('RustDesk', 'com.rustdesk.RustDesk', '')]),
    (r'visual studio code|vscode|visual studio|vs code',
     [S('Visual Studio Code', 'com.visualstudio.code', 'code')]),
    (r'android studio',
     [S('Android Studio', 'com.google.AndroidStudio', '', 'native')]),
    (r'pycharm|intellij|webstorm|clion|\brider\b',
     [S('PyCharm Community', 'com.jetbrains.PyCharm-Community', '')]),
    (r'foobar2000|winamp|aimp|musicbee|itunes|windows media player|\bgroove\b',
     [S('Strawberry', 'org.strawberrymusicplayer.strawberry', 'strawberry')]),
    (r'pinta',
     [S('Pinta', 'com.github.PintaProject.Pinta', 'pinta', 'native')]),
    (r'irfanview|xnview|faststone|honeyview|windows photo',
     [S('Gwenview', 'org.kde.gwenview', 'gwenview'), S('gThumb', 'org.gnome.gThumb', 'gthumb')]),
    (r'acrobat|foxit|sumatra|pdf-?xchange|nitro pdf',
     [S('Okular', 'org.kde.okular', 'okular')]),
    (r'calibre',
     [S('calibre', 'com.calibre_ebook.calibre', 'calibre', 'native')]),
    (r'evernote|onenote|simplenote',
     [S('Joplin', 'net.cozic.joplin_desktop', '')]),
    (r'keepass|lastpass|bitwarden|1password|dashlane',
     [S('KeePassXC', 'org.keepassxc.KeePassXC', 'keepassxc')]),
    (r'ccleaner|wise disk cleaner|\bglary\b',
     [S('BleachBit', 'org.bleachbit.BleachBit', 'bleachbit')]),
    (r'matlab|mathematica|\bmaple\b',
     [S('GNU Octave', 'org.octave.Octave', 'octave')]),
    (r'wireshark',
     [S('Wireshark', 'org.wireshark.Wireshark', 'wireshark', 'native')]),
    (r'rufus|etcher|win32 disk imager|ventoy',
     [S('KDE ISO Image Writer', 'org.kde.isoimagewriter', 'isoimagewriter')]),
    (r'sharex|greenshot|snagit|lightshot|picpick',
     [S('Flameshot', 'org.flameshot.Flameshot', 'flameshot')]),
    (r'\bnero\b|imgburn|cdburnerxp|burnaware',
     [S('K3b', 'org.kde.k3b', 'k3b')]),
    (r'musescore|sibelius|\bfinale\b|noteflight',
     [S('MuseScore', 'org.musescore.MuseScore', 'musescore')]),
    (r'fl studio|ableton|cubase|studio one|bitwig|\breason\b',
     [S('LMMS', 'io.lmms.LMMS', 'lmms')]),
    (r'reaper|pro tools|logic pro|\bsonar\b|cakewalk',
     [S('Ardour', 'org.ardour.Ardour', 'ardour')]),
    (r'virtualbox|vmware|hyper-v',
     [S('VirtualBox', 'org.virtualbox.VirtualBox', 'virtualbox')]),
    (r'total commander|free commander|directory opus|xyplorer',
     [S('Double Commander', 'org.doublecmd.DoubleCmd', 'doublecmd-gtk')]),
    (r'anki',
     [S('Anki', 'net.ankiweb.Anki', 'anki', 'native')]),
    (r'zotero|mendeley|endnote',
     [S('Zotero', 'org.zotero.Zotero', 'zotero')]),
    (r'geogebra',
     [S('GeoGebra', 'org.geogebra.GeoGebra', '', 'native')]),
    (r'stellarium',
     [S('Stellarium', 'org.stellarium.Stellarium', 'stellarium', 'native')]),
    (r'\bkodi\b|plex media|plex desktop',
     [S('Kodi', 'tv.kodi.Kodi', 'kodi')]),
    (r'dropbox',
     [S('Dropbox', 'com.dropbox.Client', 'nautilus-dropbox', 'native')]),
    (r'postman',
     [S('Postman', 'com.getpostman.Postman', '', 'native')]),
    (r'github desktop',
     [S('GitHub Desktop', 'io.github.shiftey.Desktop', '', 'native')]),
    (r'\bcura\b|prusaslicer|simplify3d',
     [S('UltiMaker Cura', 'com.ultimaker.cura', '', 'native')]),
    (r'gimp',
     [S('GIMP', 'org.gimp.GIMP', 'gimp', 'native')]),
    (r'inkscape',
     [S('Inkscape', 'org.inkscape.Inkscape', 'inkscape', 'native')]),
    (r'krita',
     [S('Krita', 'org.kde.krita', 'krita', 'native')]),
    (r'libreoffice',
     [S('LibreOffice', 'org.libreoffice.LibreOffice', 'libreoffice', 'native')]),
    (r'kdenlive',
     [S('Kdenlive', 'org.kde.kdenlive', 'kdenlive', 'native')]),
)

_GENERIC = re.compile(r'^(setup|install(er)?|update|launcher|app|program|windows|win|x64|x86|64|32)$', re.I)


def _run(cmd, timeout=8):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None


def _in_appstream(cid):
    if not cid or not shutil.which('appstreamcli'):
        return False
    r = _run(['appstreamcli', 'get', cid])
    return bool(r and r.returncode == 0 and cid in r.stdout)


def _apt_candidate(pkg):
    if not pkg or not shutil.which('apt-cache'):
        return False
    r = _run(['apt-cache', 'policy', pkg])
    if not r or r.returncode != 0:
        return False
    m = re.search(r'Candidate:\s*(\S+)', r.stdout)
    return bool(m and m.group(1) != '(none)')


_FLATPAK = {}


def _flatpak_state():
    """(flatpak installed, remotes configured, set of lower-case application ids)."""
    if 'v' in _FLATPAK:
        return _FLATPAK['v']
    state = (False, False, set())
    if shutil.which('flatpak'):
        remotes = _run(['flatpak', 'remotes', '--columns=name'], timeout=10)
        has_remote = bool(remotes and remotes.returncode == 0 and remotes.stdout.strip())
        ids = set()
        if has_remote:
            r = _run(['flatpak', 'remote-ls', '--app', '--columns=application'], timeout=25)
            if r and r.returncode == 0:
                ids = {line.strip().lower() for line in r.stdout.splitlines() if line.strip()}
        state = (True, has_remote, ids)
    _FLATPAK['v'] = state
    return state


def flatpak_has(cid):
    """Is the app on Flathub? (When Flatpak is installed but Flathub is not set up yet, the store adds
    it by itself, so the app is assumed to be there; the store simply shows what exists.)"""
    if not cid:
        return False
    installed, has_remote, ids = _flatpak_state()
    if not installed:
        return False
    if not has_remote:
        return True
    return cid.lower() in ids


def is_available(s):
    """Native (APT / AppStream) availability of a suggestion."""
    return _in_appstream(s.appstream_id) or _apt_candidate(s.pkg)


def _norm(text):
    return re.sub(r'[^a-z0-9]+', '', (text or '').lower())


def _product_names(path):
    """Names that identify the Windows program: ProductName, FileDescription and file name."""
    names = []
    p = Path(path)
    if p.suffix.lower() == '.exe':
        try:
            info = pe.parse(p)
            for key in ('ProductName', 'FileDescription'):
                v = (info.version or {}).get(key)
                if v and not re.search(r'installer|setup|microsoft.*windows|operating system', v, re.I):
                    names.append(v)
        except Exception:
            pass
    stem = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', p.stem)
    stem = re.sub(r'[_\-.]+', ' ', stem)
    stem = re.sub(r'(?i)\b(setup|installer|install|x64|x86|win64|win32|amd64|64bit|32bit|windows|win|msi|exe)\b', ' ', stem)
    stem = re.sub(r'\b\d+(\s\d+){0,3}\b', ' ', stem)
    stem = re.sub(r'\s+', ' ', stem).strip()
    if stem and not _GENERIC.match(stem):
        names.append(stem)
    return names


def _search_appstream(name):
    """Native app with (almost) the same name in the AppStream catalog -> Suggestion or None."""
    if not shutil.which('appstreamcli') or len(_norm(name)) < 4:
        return None
    r = _run(['appstreamcli', 'search', name], timeout=12)
    if not r or r.returncode != 0:
        return None
    target = _norm(name)
    for block in re.split(r'\n-{3,}\n', r.stdout):
        cid = re.search(r'Identifier:\s*(\S+)\s*\[(\S+)\]', block)
        cname = re.search(r'^Name:\s*(.+)$', block, re.M)
        if not cid or not cname or cid.group(2) not in ('desktop-application', 'desktop', 'console-application'):
            continue
        n = _norm(cname.group(1))
        if n == target or (len(target) >= 5 and (n.startswith(target) or target.startswith(n)) and len(n) >= 5):
            pkg = re.search(r'^Package:\s*(\S+)', block, re.M)
            return Suggestion(cname.group(1).strip(), cid.group(1), pkg.group(1) if pkg else '', 'native')
    return None


def _classify(candidates, limit=3):
    """Flatpak first: native suggestions are only used when none of them exists as a Flatpak."""
    flat, native = [], []
    for sg in candidates:
        if len(flat) >= limit and len(native) >= limit:
            break
        if flatpak_has(sg.appstream_id):
            flat.append(Suggestion(sg.name, sg.appstream_id, sg.pkg, sg.kind, 'flatpak'))
        elif is_available(sg):
            native.append(Suggestion(sg.name, sg.appstream_id, sg.pkg, sg.kind, 'native'))
    chosen = flat or native
    chosen.sort(key=lambda x: 0 if x.kind == 'native' else 1)       # same program before "alternative"
    return chosen[:limit]


def analyze(path):
    """Return {'windows': name, 'items': [Suggestion, ...]} when the store has something, else None."""
    return _analyze_names(_product_names(path))


def forced(equivalent, shown):
    """--equivalent=<Flatpak/AppStream id or app name>: the Linux app the caller wants suggested."""
    eq = (equivalent or '').strip()
    if not eq:
        return None
    if re.match(r'^[A-Za-z0-9_\-]+(\.[A-Za-z0-9_\-]+)+$', eq):          # Flatpak / AppStream id
        sg = Suggestion(eq.split('.')[-1], eq, eq.split('.')[-1].lower(), 'alternative', 'native')
        if flatpak_has(eq):
            sg.source = 'flatpak'
        elif not is_available(sg):
            return None
        return {'windows': shown, 'items': [sg]}
    found = _search_appstream(eq)
    if not found:
        return None
    found.source = 'flatpak' if flatpak_has(found.appstream_id) else 'native'
    return {'windows': shown, 'items': [found]}


def analyze_name(name):
    """Same as analyze() for a program known only by its name (store entries)."""
    return _analyze_names([name] if name else [])


def _analyze_names(names):
    if not names:
        return None
    items = []
    shown = names[0]
    for name in names:
        low = name.lower()
        for pattern, suggestions in _TABLE:
            if re.search(pattern, low):
                items = _classify(suggestions)
                break
        if items:
            shown = name
            break
    if not items:
        for name in names:
            found = _search_appstream(name)
            if found:
                found.source = 'flatpak' if flatpak_has(found.appstream_id) else 'native'
                items = [found]
                shown = name
                break
    if not items:
        return None
    return {'windows': shown, 'items': items}


_NAME_FLAGS = ('--search', '--query', '--find', '-s', '-q')
_PKG_FLAGS = ('--package', '--pkg', '--install', '--app', '--id', '--details', '--show', '--open')
STORE_BIN = 'mainuan-store'


def _find_store():
    """(executable, Gio.AppInfo or None) of the Mainuan Store - exact match only, never a lookalike."""
    exe = shutil.which(STORE_BIN)
    info = None
    try:
        import gi
        from gi.repository import Gio
        for ai in Gio.AppInfo.get_all():
            ident = (ai.get_id() or '').lower()
            cmd = os.path.basename((ai.get_executable() or '').lower())
            if cmd == STORE_BIN or ident in ('mainuan-store.desktop', 'org.mainuan.store.desktop',
                                             'org.mainuan.mainuanstore.desktop'):
                info = ai
                if not exe and cmd:
                    exe = shutil.which(cmd)
                break
    except Exception:
        pass
    if exe:
        return exe, info
    for other in ('plasma-discover', 'gnome-software'):       # only when really installed
        path = shutil.which(other)
        if path:
            return path, None
    return None, None


def _store_source(exe):
    """Text of the store launcher and of the files next to it (to learn what it accepts)."""
    path = shutil.which(exe) if exe and not os.path.isabs(exe) else exe
    if not path or not os.path.isfile(path):
        return ''
    chunks = []
    try:
        text = Path(path).read_text(errors='ignore')[:200000]
    except OSError:
        return ''
    chunks.append(text)
    for m in re.finditer(r'(/[\w./+-]+\.(?:py|sh))', text):
        base = Path(m.group(1))
        try:
            if base.is_file():
                chunks.append(base.read_text(errors='ignore')[:400000])   # only the entry script
        except OSError:
            pass
        break
    return '\n'.join(chunks)


def _store_mode(blob):
    """How the store can be told to show an app: ('name'|'pkg', flag) | ('uri', None) | None.

    A search by name is preferred: it works with any store version that has the option and shows
    the app (and its variants) ready to install.
    """
    for flag in _NAME_FLAGS:
        if re.search(r"['\"]%s['\"]" % re.escape(flag), blob):
            return ('name', flag)
    if re.search(r'appstream:|apt:/', blob):
        return ('uri', None)
    for flag in _PKG_FLAGS:
        if re.search(r"['\"]%s['\"]" % re.escape(flag), blob):
            return ('pkg', flag)
    return None


def _store_socket():
    """Unix socket of a running Mainuan Store (its single-instance channel), or None."""
    import socket
    import tempfile
    name = 'mainuan-store-%d' % os.getuid()
    for base in (tempfile.gettempdir(), os.environ.get('XDG_RUNTIME_DIR', ''), '/tmp'):
        path = os.path.join(base, name) if base else ''
        if path and os.path.exists(path):
            try:
                sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                sock.settimeout(0.6)
                sock.connect(path)
                return sock
            except OSError:
                continue
    return None


def _raise_running_store():
    """Bring an already open Mainuan Store to the front. True if one was running."""
    sock = _store_socket()
    if sock is None:
        return False
    try:
        sock.sendall(b'show\t')
    except OSError:
        pass
    finally:
        sock.close()
    return True


def _can_hook(exe):
    main_py = Path('/usr/share/mainuan-store/main.py')
    try:
        return main_py.is_file() and 'QQmlApplicationEngine' in main_py.read_text(errors='ignore')
    except OSError:
        return False


def open_in_store(s):
    """Open the system software store (Mainuan Store) with this app already searched.

    - store already open: it is brought to the front;
    - store supports --search / appstream:// itself: it is used;
    - otherwise the store is started through core/store_launch.py, which types the name in the
      search box of the unmodified store.
    """
    exe, info = _find_store()
    if not exe:
        return False
    if os.path.basename(exe) == STORE_BIN and _raise_running_store():
        return True
    blob = _store_source(exe)
    mode = _store_mode(blob)
    cmd = [exe]
    if mode:
        kind, flag = mode
        if kind == 'uri':
            uri = ('appstream://' + quote(s.appstream_id)) if s.appstream_id else ('apt://' + quote(s.pkg))
            if 'appstream:' not in blob and s.pkg:
                uri = 'apt://' + quote(s.pkg)
            cmd.append(uri)
        elif kind == 'name':
            cmd += [flag, s.name]
        else:
            cmd += [flag, s.pkg or s.appstream_id or s.name]
    elif os.path.basename(exe) == STORE_BIN and _can_hook(exe):
        cmd = [sys.executable or '/usr/bin/python3', str(Path(__file__).with_name('store_launch.py')),
               s.name, '--source', s.source, '--id', s.appstream_id or '', '--pkg', s.pkg or '']
    try:
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False

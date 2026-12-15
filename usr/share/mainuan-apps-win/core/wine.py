"""WINE / winetricks helpers: environment, process runner with cancel, prefix creation."""
import os
import re
import shutil
import signal
import subprocess
import threading
import time
from pathlib import Path


class Cancelled(Exception):
    pass


class Canceller:
    """Shared flag + currently running process, so the UI can abort any step."""

    def __init__(self):
        self.event = threading.Event()
        self._proc = None
        self._lock = threading.Lock()
        self.prefix = None

    def set_proc(self, proc):
        with self._lock:
            self._proc = proc

    def cancel(self):
        self.event.set()
        with self._lock:
            proc = self._proc
        if proc is not None:
            _kill_group(proc)
        if self.prefix:
            wineserver_kill(self.prefix)

    @property
    def cancelled(self):
        return self.event.is_set()


def _kill_group(proc):
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        pass
    try:
        proc.wait(timeout=3)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            pass


def _first_existing(paths):
    for p in paths:
        if p and os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def wine_bin():
    found = shutil.which('wine') or shutil.which('wine64')
    if found:
        return found
    import glob
    return _first_existing(glob.glob('/usr/lib/wine*/wine64') + glob.glob('/usr/lib/wine*/wine')
                           + glob.glob('/opt/wine*/bin/wine64') + glob.glob('/opt/wine*/bin/wine')) or 'wine'


def wineserver_bin():
    """Locate wineserver (its location differs between Ubuntu, Debian and WINE builds). None if absent."""
    found = shutil.which('wineserver')
    if found:
        return found
    import glob
    dirs = [os.path.dirname(os.path.realpath(shutil.which('wine') or '/usr/bin/wine'))]
    cands = []
    for d in dirs:
        cands += [os.path.join(d, 'wineserver'), os.path.join(d, 'wineserver64')]
    patterns = ['/usr/lib/wine*/wineserver*', '/usr/lib/*/wine*/wineserver*', '/usr/lib64/wine*/wineserver*',
                '/usr/libexec/wine*/wineserver*', '/opt/wine*/bin/wineserver*', '/usr/lib/wine/wineserver*']
    for pat in patterns:
        cands += sorted(glob.glob(pat), reverse=True)
    cands = [c for c in cands if not c.endswith('32')] + [c for c in cands if c.endswith('32')]
    return _first_existing(cands)


def winetricks_bin():
    return shutil.which('winetricks')


FLATPAK_WINE = 'org.winehq.Wine'
_FLATPAK_STATE = {}


def flatpak_wine():
    """True when the Flatpak WINE (org.winehq.Wine) is installed and may be used for winetricks.
    MAINUAN_WINETRICKS=host forces the system winetricks, =flatpak insists on the Flatpak one."""
    mode = os.environ.get('MAINUAN_WINETRICKS', 'auto')
    if mode == 'host' or not shutil.which('flatpak'):
        return False
    if 'ok' not in _FLATPAK_STATE:
        try:
            _FLATPAK_STATE['ok'] = subprocess.run(['flatpak', 'info', FLATPAK_WINE], stdout=subprocess.DEVNULL,
                                                  stderr=subprocess.DEVNULL, timeout=15).returncode == 0
        except (OSError, subprocess.SubprocessError):
            _FLATPAK_STATE['ok'] = False
    return _FLATPAK_STATE['ok']


def winetricks_cmd(prefix, env):
    """Command that runs winetricks: through the Flatpak WINE when installed, else the system winetricks."""
    if flatpak_wine():
        cmd = ['flatpak', 'run', '--filesystem=%s' % prefix, '--env=WINEPREFIX=%s' % prefix,
               '--command=winetricks']
        for k in ('WINEARCH', 'WINETRICKS_SUPER_QUIET', 'WINEDEBUG'):
            if env.get(k):
                cmd.append('--env=%s=%s' % (k, env[k]))
        return cmd + [FLATPAK_WINE]
    return [winetricks_bin()]


def wine_version():
    try:
        out = subprocess.run([wine_bin(), '--version'], capture_output=True, text=True, timeout=15).stdout
        m = re.search(r'wine-([\d.]+)', out)
        return m.group(1) if m else out.strip()
    except Exception:
        return ''


def has_wine():
    return bool(shutil.which('wine') or shutil.which('wine64'))


def has_wine32():
    """False only when WINE itself says that 32-bit support is missing.

    New WoW64 builds (WINE 10 on recent Ubuntu/Debian) run 32-bit programs with the 64-bit
    loader and never need the wine32 package; old multiarch builds print a clear message.
    """
    try:
        r = subprocess.run([wine_bin(), '--version'], capture_output=True, text=True, timeout=20)
        return 'wine32 is missing' not in (r.stdout + r.stderr).lower()
    except Exception:
        return True


def wine32_broken():
    """True when a failed install left a wine package half-installed (breaks every apt/dpkg run)."""
    try:
        r = subprocess.run(['dpkg', '--audit'], capture_output=True, text=True, timeout=30)
    except Exception:
        return False
    return 'wine' in (r.stdout + r.stderr).lower()


def missing_system_deps():
    """Names of required system components that are not installed yet."""
    missing = []
    if not has_wine():
        missing.append('wine')
    if not winetricks_bin():
        missing.append('winetricks')
    if not shutil.which('cabextract'):
        missing.append('cabextract')
    return missing


def base_env(prefix, extra=None):
    env = dict(os.environ)
    env['WINEPREFIX'] = str(prefix)
    env['WINEDEBUG'] = '-all'
    env.setdefault('WINEARCH', 'win64')
    # Chromium based UIs (WebView2, Electron, CEF) render black/white windows with WINE's GPU path: use software
    env.setdefault('WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS', '--disable-gpu --no-sandbox')
    env['WINEDLLOVERRIDES'] = 'winemenubuilder.exe=d;winedbg.exe=d'   # no debugger/crash windows     # we create the menu entries ourselves
    env.pop('WINELOADER', None)
    if extra:
        env.update(extra)
    return env


def run_streaming(cmd, env, canceller, line_cb=None, timeout=None, cwd=None, tick_cb=None):
    """Run a command, stream its output, honour cancel/timeout. Returns the exit code."""
    proc = subprocess.Popen(
        cmd, env=env, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL, start_new_session=True, text=True, errors='replace', bufsize=1)
    canceller.set_proc(proc)

    def pump():
        try:
            for line in proc.stdout:
                if line_cb:
                    line_cb(line.rstrip('\n'))
        except Exception:
            pass

    t = threading.Thread(target=pump, daemon=True)
    t.start()
    started = time.time()
    try:
        while proc.poll() is None:
            if canceller.cancelled:
                _kill_group(proc)
                raise Cancelled()
            if timeout and time.time() - started > timeout:
                _kill_group(proc)
                return 124
            if tick_cb:
                tick_cb(time.time() - started)
            time.sleep(0.25)
    finally:
        canceller.set_proc(None)
    t.join(timeout=2)
    return proc.returncode


def wineserver_wait(prefix, canceller, timeout=120):
    exe = wineserver_bin()
    if not exe:
        time.sleep(3)          # cannot wait for WINE to go idle: give it a moment instead
        return
    try:
        run_streaming([exe, '-w'], base_env(prefix), canceller, timeout=timeout)
    except (OSError, ValueError):
        time.sleep(3)


def wineserver_kill(prefix):
    exe = wineserver_bin()
    if not exe:
        return
    try:
        subprocess.run([exe, '-k'], env=base_env(prefix), timeout=30,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def create_prefix(prefix, canceller, line_cb=None, tick_cb=None):
    """Create/initialise a WINE prefix. Returns True on success."""
    Path(prefix).mkdir(parents=True, exist_ok=True)
    env = base_env(prefix, {'WINEDLLOVERRIDES': 'mscoree,mshtml=;winemenubuilder.exe=d'})
    code = run_streaming([wine_bin(), 'wineboot', '-u'], env, canceller, line_cb,
                         timeout=600, tick_cb=tick_cb)
    wineserver_wait(prefix, canceller, 120)
    return code == 0 and (Path(prefix) / 'system.reg').exists()


_TRICKS_CACHE = {}


def winetricks_has(verb):
    """True if the installed winetricks knows this verb."""
    exe = winetricks_bin()
    if not exe:
        return flatpak_wine() and re.match(r'^[a-z0-9][a-z0-9_.\-]{0,40}$', verb) is not None
    if exe not in _TRICKS_CACHE:
        try:
            _TRICKS_CACHE[exe] = Path(exe).read_text(errors='ignore')
        except OSError:
            _TRICKS_CACHE[exe] = ''
    return re.search(r'^load_%s\(\)' % re.escape(verb), _TRICKS_CACHE[exe], re.M) is not None


_SLOW_DOWNLOAD = ('corefonts', 'allfonts', 'cjkfonts', 'arial', 'times', 'courier', 'tahoma', 'trebuchet',
                  'andale', 'comicsans', 'georgia', 'impact', 'verdana', 'webdings')


def winetricks(prefix, verb, canceller, line_cb=None, tick_cb=None):
    env = base_env(prefix, {'WINETRICKS_SUPER_QUIET': '1'})
    env.pop('WINEDLLOVERRIDES', None)
    if verb in _SLOW_DOWNLOAD:
        limit = 300            # font servers are slow and a missing font is harmless: do not wait forever
    elif verb.startswith('dotnet'):
        limit = 3600
    else:
        limit = 900
    cmd = winetricks_cmd(prefix, env) + ['-q', verb]
    if line_cb and cmd[0] == 'flatpak':
        line_cb('winetricks via Flatpak WINE (%s)' % FLATPAK_WINE)
    code = run_streaming(cmd, env, canceller, line_cb,
                         timeout=limit, tick_cb=tick_cb)
    wineserver_wait(prefix, canceller, 120)
    return code == 0

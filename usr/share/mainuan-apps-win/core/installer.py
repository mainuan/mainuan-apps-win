"""Install / uninstall orchestration for Windows programs (EXE/MSI) through WINE."""
import getpass
import json
import math
import os
import tempfile
import random
import re
import shutil
import string
import subprocess
import time
from datetime import datetime
from pathlib import Path

from config.constants import APPS_ROOT, CACHE_DIR, INSTALLING_PREFIX, LOG_DIR, RUNTIME_DIR
from core import games, categories, deps, lnk, pe, priv, store, wine
from core.wine import Cancelled, Canceller
from i18n import _


class InstallError(Exception):
    """`key` is an English message that the UI translates; `detail` is the technical cause."""

    def __init__(self, key, detail=''):
        super().__init__(key)
        self.key = key
        self.detail = detail


_SILENT_FLAGS = {
    'inno': ['/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-'],
    'nsis': ['/S'],
    'wix': ['/quiet', '/norestart'],
    'installshield': ['/s', '/v/qn'],
    'squirrel': ['--silent'],
}
_BAD_EXE = re.compile(
    r'unins|uninst|uninstall|setup|install|updat|upgrad|redist|vc_?red|dotnet|crash|report|helper|'
    r'elevat|service|cef|webview|vulkan|dxsetup|directx|7z\.exe$|msiexec|notification|diagnos', re.I)
_GENERIC_PRODUCT = re.compile(r'microsoft|windows|operating system|installer|setup', re.I)
_SKIP_DIRS = ('Common Files', 'Internet Explorer', 'Windows NT', 'Windows Media Player', 'Windows Portable Devices',
              'Windows Defender', 'Windows Mail', 'Windows Photo Viewer', 'WindowsPowerShell', 'Reference Assemblies',
              'Microsoft.NET', 'MSBuild', 'Microsoft')


def _clean_title(stem):
    t = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', stem)
    t = re.sub(r'[_\-.]+', ' ', t)
    t = re.sub(r'(?i)\b(setup|installer|install|x64|x86|win64|win32|amd64|64bit|32bit|msi|exe|win|windows)\b', ' ', t)
    t = re.sub(r'\b\d+(\s\d+){1,3}\b', ' ', t)
    t = re.sub(r'\s+', ' ', t).strip()
    return t or stem


def win_to_unix(prefix, winpath):
    m = re.match(r'^([A-Za-z]):[\\/]*(.*)$', winpath or '')
    if not m or m.group(1).lower() != 'c':
        return None
    cur = Path(prefix) / 'drive_c'
    for part in re.split(r'[\\/]+', m.group(2)):
        if not part:
            continue
        nxt = cur / part
        if not nxt.exists():
            try:
                match = next((c for c in cur.iterdir() if c.name.lower() == part.lower()), None)
            except OSError:
                return None
            if match is None:
                return None
            nxt = match
        cur = nxt
    return cur


def unix_to_win(prefix, path):
    rel = Path(path).relative_to(Path(prefix) / 'drive_c')
    return 'C:\\' + '\\'.join(rel.parts)


def _snapshot(prefix):
    """Set of files in the places where Windows programs install themselves."""
    base = Path(prefix) / 'drive_c'
    roots = [base / 'Program Files', base / 'Program Files (x86)', base / 'ProgramData']
    users = base / 'users'
    try:
        for u in users.iterdir():
            roots += [u / 'AppData', u / 'Desktop', u / 'Start Menu']
    except OSError:
        pass
    seen = set()
    for r in roots:
        for dirpath, dirnames, filenames in os.walk(r):
            for f in filenames:
                seen.add(os.path.join(dirpath, f))
                if len(seen) > 400000:
                    return seen
    return seen


def _is_upx(path):
    try:
        with open(path, 'rb') as fh:
            return b'UPX0' in fh.read(1024)
    except OSError:
        return False


class InstallJob:
    def __init__(self, source, on_progress, on_log=None, plan=None):
        self.source = Path(source)
        self.plan = plan or {}
        self.on_progress = on_progress
        self.on_log = on_log or (lambda _l: None)
        self.canceller = Canceller()
        self.title = _clean_title(self.source.stem)
        self.installed_verbs = []
        self._log_file = None
        self._phase = (0.0, 1.0)
        self._last_text = ''
        self._top = 0.0
        self.expected = 150.0           # seconds, refined once the dependencies are known
        self.waiting_user = False       # interactive installer window open: nobody can tell how long it takes
        if self.plan.get('title'):
            self.title = self.plan['title']

    # ── plumbing ─────────────────────────────────────────────────────────────
    def cancel(self):
        self.canceller.cancel()

    def _p(self, frac, text):
        self._last_text = text
        self._top = max(self._top, min(1.0, frac))      # the bar never goes backwards
        self.on_progress(self._top, text)

    def _log(self, line):
        self.on_log(line)
        if self._log_file:
            try:
                self._log_file.write(line + '\n')
                self._log_file.flush()
            except OSError:
                pass

    def _ticker(self, lo, hi, text, tau=120.0):
        """Progress callback for long steps: moves smoothly towards `hi`, never reaches it."""
        state = {'last': 0.0}

        def tick(elapsed):
            if elapsed - state['last'] < 0.5:
                return
            state['last'] = elapsed
            self._p(lo + (hi - lo) * 0.97 * (1 - math.exp(-elapsed / tau)), text)
        return tick

    # ── main flow ────────────────────────────────────────────────────────────
    def run(self):
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime('%Y%m%d-%H%M%S')
        self._log_file = open(LOG_DIR / ('install-%s-%s.log' % (re.sub(r'\W+', '_', self.source.stem)[:40], stamp)),
                              'w', encoding='utf-8')
        try:
            return self._run()
        except (Cancelled, InstallError):
            raise
        except Exception as exc:
            import traceback
            self._log(traceback.format_exc())
            raise InstallError('Installation failed', '%s: %s  [%s]' % (type(exc).__name__, exc, self._last_text))
        finally:
            self.canceller.prefix = None
            try:
                self._log_file.close()
            except Exception:
                pass

    def _run(self):
        src = self.source
        ext = src.suffix.lower()
        if ext not in ('.exe', '.msi') or not src.is_file():
            raise InstallError('Only .exe and .msi files are supported.')
        self._p(0.01, _('Analyzing the installer…'))
        info = None
        if ext == '.exe':
            info = pe.parse(src)
            if not info.valid:
                raise InstallError('Only .exe and .msi files are supported.')
            kind = info.installer_kind
            if self.plan.get('kind'):
                kind = None if self.plan['kind'] == 'portable' else self.plan['kind']
            vs = info.version
            hint = vs.get('ProductName') or ''
            if hint and not _GENERIC_PRODUCT.search(hint) and not self.plan.get('title'):
                self.title = hint
        else:
            with open(src, 'rb') as fh:
                if fh.read(8) != b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1':
                    raise InstallError('Only .exe and .msi files are supported.')
            kind = 'msi'
        self._log('Installer: %s (%s)' % (src, kind or 'unknown type'))

        self._ensure_system(info)

        staging = RUNTIME_DIR / (INSTALLING_PREFIX + ''.join(random.choice(string.ascii_lowercase) for _i in range(8)))
        RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
        self.canceller.prefix = staging
        committed = None
        try:
            # 1. WINE environment
            self._p(0.15, _('Creating the WINE environment…'))
            ok = self._make_prefix(staging)
            if not ok:
                raise InstallError('Could not create the WINE environment.')

            # 2. dependencies the installer itself needs (e.g. .NET installers)
            pre = deps.base_verbs(info, list(self.plan.get('verbs') or []) + ([self.plan['windows']]
                                                                          if self.plan.get('windows') else []))
            if len(pre) > 1 and self.plan:
                self._log('dependencies for this program: %s' % ', '.join(pre))
            for v in (deps.verbs_for(info) if info else []):
                if v not in pre:
                    pre.append(v)
            if 'vcrun2022' in pre:                      # 2015-2022 share one runtime
                pre = [v for v in pre if v not in ('vcrun2015', 'vcrun2017', 'vcrun2019')]
            pre.sort(key=deps._sort_key)
            self.expected = 45 + 90 + sum(deps.verb_cost(v) for v in pre)
            self._install_verbs(staging, pre, 0.28, 0.50)
            self._run_wine_cmds(staging, list(self.plan.get('commands') or []) + deps.registry_tweaks(info, kind))

            # 3. the program
            before = _snapshot(staging)
            self._run_installer(staging, kind, 0.50, 0.82)
            self._p(0.82, _('Detecting the installed program…'))
            after = _snapshot(staging)
            new_files = after - before
            main_exe, shortcut_name = self._find_main_exe(staging, new_files)
            if main_exe is None:
                if kind in (None, 'portable') and ext == '.exe' and not deps.bootstrap_kind(info):
                    main_exe = self._portable(staging, src)
                elif deps.bootstrap_kind(info):
                    raise InstallError('This installer downloads the program online and WINE could not complete it. '
                                       'Try again and follow the installer window, or use the native Linux version.')
                else:
                    raise InstallError('The installer finished but nothing was installed.')

            # 4. dependencies of the installed program
            main_info = pe.parse(main_exe)
            self._p(0.86, _('Checking dependencies…'))
            post = [v for v in deps.verbs_for(main_info, deps.local_dlls(main_exe.parent))
                    if v not in self.installed_verbs]
            self.game = (self.plan['game'] if 'game' in self.plan
                         else games.is_game(main_info, self.plan.get('categories', '')))
            if self.game:
                self._log('profile: game (umu-run: %s, vulkan: %s)' % (games.umu_bin() or 'no', games.has_vulkan()))
                post += [v for v in games.game_verbs() if v not in self.installed_verbs and v not in post
                         and wine.winetricks_has(v)]
                post.sort(key=deps._sort_key)
                self.expected += sum(deps.verb_cost(v) for v in post)
            self._install_verbs(staging, post, 0.86, 0.93)

            # 5. save + integrate
            return self._finalize(staging, main_exe, main_info, shortcut_name, info, kind)
        except BaseException:
            from core import reaper
            reaper.release(staging)
            shutil.rmtree(staging, ignore_errors=True)
            raise

    # ── steps ────────────────────────────────────────────────────────────────
    def _ensure_system(self, info):
        if wine.wine32_broken():
            priv.run_helper(['repair'], self.canceller, self._log)
        need32 = bool(info and info.machine == 'x86')
        missing = wine.missing_system_deps()
        if not missing and not (need32 and not wine.has_wine32()):
            return
        self._p(0.02, _('Installing system components (WINE)…'))

        def on_line(line):
            self._log(line)
            if line.startswith('PROGRESS '):
                parts = line.split()
                try:
                    self._p(0.02 + 0.13 * int(parts[1]) / 100.0, _('Installing system components (WINE)…'))
                except (ValueError, IndexError):
                    pass

        rc, code, _detail = priv.run_helper(['ensure-deps'], self.canceller, on_line)
        if code == 'NOPKEXEC':
            raise InstallError('Administrator helper not available (pkexec/polkit).')
        if wine.missing_system_deps():
            raise InstallError('WINE could not be installed. Check your internet connection and try again.')
        if need32 and not wine.has_wine32():
            # new WoW64 builds of WINE run 32-bit programs without wine32: try anyway
            self._log('warning: 32-bit WINE support not detected')

    def _install_verbs(self, prefix, verbs, lo, hi):
        if not verbs:
            return
        step = (hi - lo) / len(verbs)
        for i, verb in enumerate(verbs):
            a, b = lo + i * step, lo + (i + 1) * step
            text = _('Installing dependency: {name}…').format(name=deps.verb_label(verb))
            if len(verbs) > 1:
                text += '  (%d/%d)' % (i + 1, len(verbs))
            self._p(a, text)
            ok = wine.winetricks(prefix, verb, self.canceller, self._log,
                                 tick_cb=self._ticker(a, b, text, 180))
            self._log('winetricks %s: %s' % (verb, 'ok' if ok else 'FAILED (continuing)'))
            if ok:
                self.installed_verbs.append(verb)
            self._p(b, text)

    def _make_prefix(self, staging):
        """Fresh WINE prefix. A pristine template is kept in the cache, so only the first install pays wineboot."""
        tpl = CACHE_DIR / 'mainuan-apps-win' / 'template-prefix'
        marker = tpl / '.mainuan-template'
        ver = wine.wine_version() or '?'
        try:
            if marker.read_text() == ver and (tpl / 'system.reg').exists():
                shutil.rmtree(staging, ignore_errors=True)
                rc = subprocess.run(['cp', '-a', '--reflink=auto', str(tpl), str(staging)],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
                if rc == 0 and (staging / 'system.reg').exists():
                    (staging / '.mainuan-template').unlink(missing_ok=True)
                    self._log('prefix: copied from template')
                    return True
                shutil.rmtree(staging, ignore_errors=True)
        except OSError:
            pass
        ok = wine.create_prefix(staging, self.canceller, self._log,
                                tick_cb=self._ticker(0.15, 0.28, _('Creating the WINE environment…'), 25))
        if ok:
            try:
                tmp = tpl.parent / ('template-%d.tmp' % os.getpid())
                shutil.rmtree(tmp, ignore_errors=True)
                tpl.parent.mkdir(parents=True, exist_ok=True)
                if subprocess.run(['cp', '-a', '--reflink=auto', str(staging), str(tmp)],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
                    (tmp / '.mainuan-template').write_text(ver)
                    shutil.rmtree(tpl, ignore_errors=True)
                    os.rename(tmp, tpl)
                else:
                    shutil.rmtree(tmp, ignore_errors=True)
            except OSError:
                pass
        return ok

    def _run_wine_cmds(self, prefix, cmds):
        """Registry tweaks from catalog recipes / known installers (whitelisted `reg` commands only)."""
        for args in cmds:
            if not args or args[0] != 'reg':
                continue
            cmd = [wine.wine_bin()] + args
            self._log('$ ' + ' '.join(cmd))
            wine.run_streaming(cmd, wine.base_env(prefix), self.canceller, self._log, timeout=120)
        if cmds:
            wine.wineserver_wait(prefix, self.canceller, 60)

    def _run_installer(self, prefix, kind, lo, hi):
        src = self.source
        silent_flags = self.plan.get('silent') or _SILENT_FLAGS.get(kind)
        can_silent = kind == 'msi' or silent_flags is not None
        attempts = ([False] if can_silent else []) + [True]
        for interactive in attempts:
            if interactive:
                text = _('Follow the installer window to finish the installation.')
            else:
                text = _('Installing the program…')
            self._p(lo, text)
            self.waiting_user = interactive
            if kind == 'msi':
                winpath = 'Z:' + str(src).replace('/', '\\')
                cmd = [wine.wine_bin(), 'msiexec', '/i', winpath] + ([] if interactive else ['/qn', '/norestart'])
            else:
                cmd = [wine.wine_bin(), str(src)] + ([] if interactive else silent_flags)
            env = wine.base_env(prefix)
            self._log('$ ' + ' '.join(cmd))
            pre = _snapshot(prefix)
            code = wine.run_streaming(cmd, env, self.canceller, self._log,
                                      timeout=None if interactive else 900, cwd=str(src.parent),
                                      tick_cb=self._ticker(lo, hi, text, 240 if not interactive else 900))
            self.waiting_user = False
            self._log('installer exit code: %s' % code)
            if interactive:
                ws = wine.wineserver_bin()
                if ws:
                    wine.run_streaming([ws, '-w'], env, self.canceller, timeout=15)
                wine.wineserver_kill(prefix)
            else:
                wine.wineserver_wait(prefix, self.canceller, 300)
            if _snapshot(prefix) - pre:
                return
        if kind != 'msi' and not getattr(self, '_upx_tried', False) and _is_upx(src):
            # some UPX-packed installers do not unpack under WINE: retry once with an unpacked copy
            self._upx_tried = True
            upx = shutil.which('upx')
            if upx:
                tmpdir = Path(tempfile.mkdtemp(prefix='upx-', dir=str(CACHE_DIR)))
                dst = tmpdir / src.name
                rc = subprocess.run([upx, '-d', '-q', str(src), '-o', str(dst)], stdout=subprocess.DEVNULL,
                                    stderr=subprocess.DEVNULL).returncode
                if rc == 0 and dst.exists():
                    self._log('UPX: retrying with the unpacked installer')
                    self.source = dst
                    try:
                        self._run_installer(prefix, kind, lo, hi)
                    finally:
                        self.source = src
                shutil.rmtree(tmpdir, ignore_errors=True)
        # nothing new: the caller decides whether it is a portable program

    def _find_main_exe(self, prefix, new_files):
        exes = [Path(p) for p in new_files if p.lower().endswith('.exe')]
        lnks = [Path(p) for p in new_files if p.lower().endswith('.lnk')]
        shortcut_name = None
        hint = self.plan.get('exe_hint')
        if hint:
            u = win_to_unix(prefix, hint)
            if u and u.is_file():
                return u, None
        for l in sorted(lnks, key=lambda p: (len(p.parts), str(p))):
            t = lnk.target(l)
            if not t:
                continue
            u = win_to_unix(prefix, t)
            if u and u.is_file() and u.suffix.lower() == '.exe' and not _BAD_EXE.search(u.name):
                rel = [x.lower() for x in u.relative_to(Path(prefix) / 'drive_c').parts]
                if rel and rel[0] == 'windows':
                    continue
                return u, l.stem
        cands = [e for e in exes if not _BAD_EXE.search(e.name)
                 and not any(s in e.parts for s in _SKIP_DIRS)]
        if not cands:
            cands = [e for e in exes if not re.search(r'unins|uninst', e.name, re.I)]
        if not cands:
            return None, None
        words = set(re.findall(r'[a-z0-9]+', self.title.lower()))

        def score(p):
            try:
                size = p.stat().st_size
            except OSError:
                return -1
            name_words = set(re.findall(r'[a-z0-9]+', p.stem.lower() + ' ' + p.parent.name.lower()))
            depth = len(p.relative_to(Path(prefix) / 'drive_c').parts)
            return math.log(size + 1) + 4 * len(words & name_words) - 0.7 * depth
        cands.sort(key=score, reverse=True)
        return cands[0], shortcut_name

    def _portable(self, prefix, src):
        """The file was not an installer: keep the program itself inside the prefix."""
        title = re.sub(r'[\\/:*?"<>|]+', ' ', self.title).strip() or src.stem
        dest = Path(prefix) / 'drive_c' / 'Program Files' / title
        dest.mkdir(parents=True, exist_ok=True)
        folder = src.parent
        home = Path.home()
        copy_siblings = False
        if folder not in (home, home / 'Downloads', home / 'Desktop', home / 'Documents', Path('/tmp')):
            count = size = 0
            for p in folder.rglob('*'):
                count += 1
                try:
                    size += p.stat().st_size if p.is_file() else 0
                except OSError:
                    pass
                if count > 500 or size > 600 * 1024 * 1024:
                    break
            else:
                copy_siblings = True
        if copy_siblings:
            shutil.copytree(folder, dest, dirs_exist_ok=True, symlinks=True)
        else:
            shutil.copy2(src, dest / src.name)
        return dest / src.name

    def _finalize(self, staging, main_exe, main_info, shortcut_name, inst_info, kind):
        self._p(0.93, _('Saving to the protected folder…'))
        vs = main_info.version or {}
        name = (vs.get('ProductName') or '').strip()
        if not name or _GENERIC_PRODUCT.search(name):
            name = shortcut_name or (vs.get('FileDescription') or '').strip() or self.title
        if self.plan.get('title'):
            name = self.plan['title']
        name = re.sub(r'\s+', ' ', name).strip()[:60] or self.title
        version = vs.get('ProductVersion') or vs.get('FileVersion') or self.plan.get('version') or ''
        comment = vs.get('FileDescription') or _('Windows application')
        cats = categories.guess(
            [name, vs.get('FileDescription'), vs.get('CompanyName'), main_exe.stem, main_exe.parent.name],
            main_info.imports)

        icon = pe.icon_png_bytes(main_exe)
        if icon is None and inst_info is not None:
            icon = pe.icon_png_bytes(self.source)
        if icon is None:
            icon = Path('/usr/share/pixmaps/org.mainuan.appswin.png').read_bytes()

        from core import reaper
        reaper.release(staging)

        existing = [p.name for p in APPS_ROOT.iterdir()] if APPS_ROOT.is_dir() else []
        dirname = store.safe_dirname(name, existing)
        exe_win = unix_to_win(staging, main_exe)
        exe_rel = str(main_exe.relative_to(staging))

        for attempt in range(3):
            try:
                priv.must(['begin', dirname], self.canceller, self._log)
                break
            except priv.HelperError as exc:
                if exc.code == 'EXISTS' and attempt < 2:
                    dirname = store.safe_dirname(name, existing + [dirname])
                    continue
                if exc.code == 'NOPKEXEC':
                    raise InstallError('Administrator helper not available (pkexec/polkit).')
                raise InstallError('Could not save the app in the protected folder.',
                                   'begin: %s %s' % (exc.code, exc.detail))
        dest = APPS_ROOT / dirname
        try:
            self._p(0.95, _('Saving to the protected folder…'))
            rc = subprocess.run(['cp', '-a', '--reflink=auto', str(staging), str(dest / 'prefix')],
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode
            if rc != 0:
                raise InstallError('Could not save the app in the protected folder.')
            (dest / 'icon.png').write_bytes(icon)
            meta = {
                'schema': store.SCHEMA, 'name': name, 'version': version, 'comment': comment,
                'categories': cats, 'exe_win': exe_win, 'exe_rel': exe_rel,
                'arch': 'win64', 'pe_arch': main_info.machine or '',
                'installed_at': datetime.now().isoformat(timespec='seconds'),
                'installed_by': getpass.getuser(),
                'size': store.dir_size(staging), 'deps': self.installed_verbs,
                'installer': self.source.name, 'installer_kind': kind or 'portable',
                'profile': 'game' if getattr(self, 'game', False) else 'app',
            }
            (dest / 'app.json').write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding='utf-8')
            try:
                priv.must(['seal', dirname], self.canceller, self._log)
            except priv.HelperError as exc:
                raise InstallError('Could not save the app in the protected folder.',
                                   'seal: %s %s' % (exc.code, exc.detail))
        except BaseException:
            try:
                priv.run_helper(['abort', dirname])
            except Exception:
                pass
            raise

        final = RUNTIME_DIR / dirname
        shutil.rmtree(final, ignore_errors=True)
        os.rename(staging, final)
        self.canceller.prefix = None

        self._p(0.98, _('Adding to the system menu…'))
        app = store.get_app(dirname)
        if app is None:
            raise InstallError('Could not save the app in the protected folder.')
        store.write_menu_entry(app)
        store.refresh_desktop_db()
        self._p(1.0, _('Done'))
        return app


def uninstall(app, on_progress, canceller=None, on_log=None):
    """Remove menu entry, working copy and the sealed folder."""
    canceller = canceller or Canceller()
    on_log = on_log or (lambda _l: None)
    on_progress(0.1, _('Removing from the system menu…'))
    store.remove_menu_entry(app.dirname)
    store.refresh_desktop_db()
    on_progress(0.3, _('Removing files…'))
    if app.runtime.exists():
        wine.wineserver_kill(app.runtime)
        shutil.rmtree(app.runtime, ignore_errors=True)
    rc, code, detail = priv.run_helper(['remove', app.dirname], canceller, on_log)
    if code == 'NOPKEXEC':
        raise InstallError('Administrator helper not available (pkexec/polkit).')
    if rc != 0:
        raise InstallError('Could not uninstall the app.', 'remove: rc=%s %s %s' % (rc, code or '', detail or ''))
    on_progress(1.0, _('Done'))

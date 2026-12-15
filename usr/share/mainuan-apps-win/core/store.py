"""Installed Windows apps: registry in the protected folder + per-user menu entries."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from config.constants import (APPS_ROOT, DESKTOP_DIR, ENTRY_PREFIX, ICON_DIR,
                              INSTALLING_PREFIX, RUNTIME_DIR)

NAME_RE = re.compile(r'^\w[\w .+()\-]{0,62}$')
SCHEMA = 1


@dataclass
class WinApp:
    name: str
    dirname: str
    exe_win: str = ''
    exe_rel: str = ''
    version: str = ''
    comment: str = ''
    categories: str = 'Utility;'
    arch: str = 'win64'
    pe_arch: str = ''
    installed_at: str = ''
    installed_by: str = ''
    size: int = 0
    deps: list = field(default_factory=list)
    profile: str = 'app'            # 'app' (plain WINE) or 'game' (Proton-GE / DXVK)

    @property
    def master(self):
        return APPS_ROOT / self.dirname

    @property
    def master_prefix(self):
        return self.master / 'prefix'

    @property
    def icon_master(self):
        return self.master / 'icon.png'

    @property
    def runtime(self):
        return RUNTIME_DIR / self.dirname

    @property
    def entry_file(self):
        return DESKTOP_DIR / (entry_id(self.dirname) + '.desktop')

    @property
    def icon_user(self):
        return ICON_DIR / (entry_id(self.dirname) + '.png')


def safe_dirname(name, existing=()):
    """Readable, filesystem-safe folder name for /APPS WINDOWS/<name>."""
    base = re.sub(r'[^\w .+()\-]+', ' ', name, flags=re.UNICODE)
    base = re.sub(r'\s+', ' ', base).strip(' .-_') or 'App'
    base = base[:60].strip()
    cand, n = base, 2
    existing = {e.lower() for e in existing}
    while cand.lower() in existing:
        cand = '%s (%d)' % (base, n)
        n += 1
    return cand


def entry_id(dirname):
    ascii_name = unicodedata.normalize('NFKD', dirname).encode('ascii', 'ignore').decode()
    slug = re.sub(r'[^a-z0-9]+', '-', ascii_name.lower()).strip('-')[:40] or 'app'
    return '%s%s-%s' % (ENTRY_PREFIX, slug, hashlib.sha1(dirname.encode()).hexdigest()[:6])


def _from_json(dirname, data):
    try:
        return WinApp(
            name=str(data.get('name') or dirname), dirname=dirname,
            exe_win=str(data.get('exe_win', '')), exe_rel=str(data.get('exe_rel', '')),
            version=str(data.get('version', '')), comment=str(data.get('comment', '')),
            categories=str(data.get('categories', 'Utility;')), arch=str(data.get('arch', 'win64')),
            pe_arch=str(data.get('pe_arch', '')), installed_at=str(data.get('installed_at', '')),
            installed_by=str(data.get('installed_by', '')), size=int(data.get('size', 0) or 0),
            deps=list(data.get('deps', [])), profile=str(data.get('profile', 'app')))
    except (TypeError, ValueError):
        return None


def list_apps():
    apps = []
    try:
        entries = sorted(APPS_ROOT.iterdir(), key=lambda p: p.name.lower())
    except OSError:
        return apps
    for d in entries:
        if d.name.startswith('.') or not d.is_dir():
            continue
        if not (d / '.sealed').exists():
            continue
        meta = d / 'app.json'
        try:
            data = json.loads(meta.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            continue
        app = _from_json(d.name, data)
        if app is not None:
            apps.append(app)
    return apps


def get_app(dirname):
    for a in list_apps():
        if a.dirname == dirname:
            return a
    return None


def dir_size(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
            except OSError:
                pass
    return total


# ── per-user menu integration ────────────────────────────────────────────────

def _desktop_text(app):
    exe_class = os.path.basename(app.exe_win.replace('\\', '/')).lower()
    comment = (app.comment or '').replace('\n', ' ')
    lines = [
        '[Desktop Entry]',
        'Type=Application',
        'Name=%s' % app.name.replace('\n', ' '),
        'Comment=%s' % comment,
        'Exec=mainuan-apps-win --run "%s"' % app.dirname,
        'Icon=%s' % app.icon_user,
        'Terminal=false',
        'Categories=%s' % (app.categories or 'Utility;'),
        'StartupNotify=true',
        'X-Mainuan-WinApp=%s' % app.dirname,
    ]
    if exe_class:
        lines.append('StartupWMClass=%s' % exe_class)
    return '\n'.join(lines) + '\n'


def write_menu_entry(app):
    DESKTOP_DIR.mkdir(parents=True, exist_ok=True)
    ICON_DIR.mkdir(parents=True, exist_ok=True)
    if app.icon_master.exists():
        shutil.copyfile(app.icon_master, app.icon_user)
    else:
        shutil.copyfile('/usr/share/pixmaps/org.mainuan.appswin.png', app.icon_user)
    text = _desktop_text(app)
    path = app.entry_file
    try:
        if path.exists() and path.read_text(encoding='utf-8') == text:
            return False
    except OSError:
        pass
    path.write_text(text, encoding='utf-8')
    path.chmod(0o755)
    return True


def remove_menu_entry(dirname):
    for p in (DESKTOP_DIR / (entry_id(dirname) + '.desktop'), ICON_DIR / (entry_id(dirname) + '.png')):
        try:
            p.unlink()
        except OSError:
            pass


def refresh_desktop_db():
    exe = shutil.which('update-desktop-database')
    if exe:
        try:
            subprocess.run([exe, '-q', str(DESKTOP_DIR)], timeout=20,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


def sync_user_entries():
    """Make the user's menu match the apps in the protected folder (idempotent)."""
    apps = list_apps()
    wanted = set()
    changed = False
    for app in apps:
        wanted.add(app.entry_file.name)
        try:
            changed |= write_menu_entry(app)
        except OSError:
            pass
    try:
        for f in DESKTOP_DIR.glob(ENTRY_PREFIX + '*.desktop'):
            if f.name not in wanted:
                try:
                    f.unlink()
                    changed = True
                except OSError:
                    pass
        for f in ICON_DIR.glob(ENTRY_PREFIX + '*.png'):
            if f.stem + '.desktop' not in wanted:
                try:
                    f.unlink()
                except OSError:
                    pass
    except OSError:
        pass
    # runtime copies whose app no longer exists (uninstalled by another user)
    names = {a.dirname for a in apps}
    try:
        for d in RUNTIME_DIR.iterdir():
            if d.is_dir() and not d.name.startswith('.') and d.name not in names:
                shutil.rmtree(d, ignore_errors=True)
    except OSError:
        pass
    if changed:
        refresh_desktop_db()
    return apps

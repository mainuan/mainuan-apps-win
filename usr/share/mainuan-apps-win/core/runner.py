"""Run installed Windows apps from the user's working copy of the WINE prefix."""
import getpass
import os
import shutil
import subprocess
from pathlib import Path

from config.constants import LOG_DIR, RUNTIME_DIR
from core import wine
from core.store import get_app


class LaunchError(Exception):
    pass


def runtime_ready(app):
    return (app.runtime / 'system.reg').exists()


def ensure_runtime(app, canceller=None):
    """Create this user's working copy of the sealed prefix (first run only)."""
    if runtime_ready(app):
        return app.runtime
    if not app.master_prefix.is_dir():
        raise LaunchError('missing prefix')
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    tmp = RUNTIME_DIR / ('.copying-' + app.dirname)
    shutil.rmtree(tmp, ignore_errors=True)
    cp = ['cp', '-a', '--reflink=auto', str(app.master_prefix), str(tmp)]
    if subprocess.run(cp, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode != 0:
        shutil.rmtree(tmp, ignore_errors=True)
        raise LaunchError('copy failed')
    # the sealed copy is read-only: the working copy must be writable
    subprocess.run(['chmod', '-R', 'u+rwX', str(tmp)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if app.runtime.exists():
        shutil.rmtree(app.runtime, ignore_errors=True)
    tmp.rename(app.runtime)
    # other user than the installer: let WINE create the profile of this user
    if app.installed_by and app.installed_by != getpass.getuser():
        c = canceller or wine.Canceller()
        wine.run_streaming([wine.wine_bin(), 'wineboot', '-u'], wine.base_env(app.runtime), c, timeout=300)
    return app.runtime


def exe_unix_dir(app, runtime):
    parts = [p for p in app.exe_rel.replace('\\', '/').split('/') if p]
    return Path(runtime).joinpath(*parts[:-1]) if parts else Path(runtime)


_ELECTRON_MARKERS = ('resources/app.asar', 'chrome_100_percent.pak', 'v8_context_snapshot.bin')


def extra_args(cwd):
    """Electron apps show a blank/black window under WINE unless the GPU path is off."""
    try:
        base = Path(cwd)
        for d in (base, base.parent):
            if any((d / m).exists() for m in _ELECTRON_MARKERS):
                return ['--disable-gpu', '--no-sandbox']
    except OSError:
        pass
    return []


def launch(app):
    """Start the app (the working copy must exist). Returns the Popen object."""
    runtime = app.runtime
    if not runtime_ready(app):
        raise LaunchError('runtime not ready')
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log = open(LOG_DIR / ('run-%s.log' % app.dirname), 'ab')
    env = wine.base_env(runtime)
    cwd = exe_unix_dir(app, runtime)
    if not cwd.is_dir():
        cwd = runtime
    cmd = [wine.wine_bin(), app.exe_win] + extra_args(cwd)
    if getattr(app, 'profile', 'app') == 'game':
        from core import games
        from core.installer import win_to_unix
        exe = win_to_unix(runtime, app.exe_win)
        cmd, genv = games.launch_command(str(exe) if exe else app.exe_win, cmd)
        env.update(genv)
    try:
        proc = subprocess.Popen(cmd, cwd=str(cwd), env=env,
                                stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                start_new_session=True)
        log.close()
        from core import reaper
        reaper.spawn_watcher(runtime)      # frees WINE's background services once the app is closed
        return proc
    except OSError as exc:
        raise LaunchError(str(exc))

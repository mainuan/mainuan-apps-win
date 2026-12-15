# -*- coding: utf-8 -*-
"""Free RAM/CPU once a Windows app is no longer in use.

WINE keeps a "wineserver" plus helper services (services.exe, winedevice.exe, explorer.exe, ...) alive
for every prefix. They are not needed once the real program has exited, so this watcher stops them
(`wineserver -k`) as soon as only those helpers are left. It never touches a prefix that still has a
real program running.
"""
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from core import wine

POLL = 4.0            # seconds between checks
IDLE_POLLS = 2        # consecutive idle checks before cleaning up

# Windows processes that WINE itself starts and that do no useful work without a real program.
INFRA = {
    'wineserver', 'wineserver64', 'wineserver32', 'services.exe', 'winedevice.exe', 'explorer.exe',
    'plugplay.exe', 'svchost.exe', 'rpcss.exe', 'conhost.exe', 'winedbg.exe', 'start.exe', 'tabtip.exe',
    'wineboot.exe', 'winemenubuilder.exe', 'wineconsole.exe', 'wine-preloader', 'wine64-preloader',
    'wine', 'wine64', 'wine-stable', 'wine-development', 'winetricks', 'mscorsvw.exe', 'ngen.exe',
    'crashhandler.exe', 'cmd.exe', 'rundll32.exe', 'ctfmon.exe', 'dllhost.exe', 'msiexec.exe',
}


def _read(path):
    try:
        with open(path, 'rb') as fh:
            return fh.read()
    except OSError:
        return b''


def _env_prefix(pid):
    for item in _read('/proc/%d/environ' % pid).split(b'\0'):
        if item.startswith(b'WINEPREFIX='):
            return os.path.realpath(item[11:].decode('utf-8', 'replace'))
    return None


def _wine_name(pid):
    """Name of the program a WINE process runs (lower case), or the comm for native helpers."""
    comm = _read('/proc/%d/comm' % pid).decode('utf-8', 'replace').strip().lower()
    if comm.startswith('wineserver'):
        return 'wineserver'
    # Windows processes show their name in comm (15 chars) and fully in cmdline
    args = [a for a in _read('/proc/%d/cmdline' % pid).decode('utf-8', 'replace').split('\0') if a]
    for a in reversed(args):
        base = a.replace('\\', '/').rsplit('/', 1)[-1].lower()
        if base.endswith(('.exe', '.msi', '.bat', '.com')):
            return base
    return (os.path.basename(args[0]).lower() if args else comm)


def prefix_processes(prefix):
    """[(pid, name)] of every process that belongs to the given WINE prefix."""
    prefix = os.path.realpath(str(prefix))
    out = []
    me = os.getpid()
    try:
        pids = [int(p) for p in os.listdir('/proc') if p.isdigit()]
    except OSError:
        return out
    for pid in pids:
        if pid == me:
            continue
        if _env_prefix(pid) == prefix:
            out.append((pid, _wine_name(pid)))
    return out


def has_real_work(prefix):
    """True when something other than WINE's own helper services runs in the prefix."""
    for pid, name in prefix_processes(prefix):
        if name not in INFRA:
            return True
    return False


def has_any(prefix):
    return bool(prefix_processes(prefix))


def _stop_leftovers(prefix):
    """After wineserver -k, make sure nothing of the prefix is left."""
    deadline = time.time() + 6
    while time.time() < deadline:
        left = prefix_processes(prefix)
        if not left:
            return
        time.sleep(0.5)
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for pid, _ in prefix_processes(prefix):
            try:
                os.kill(pid, sig)
            except OSError:
                pass
        time.sleep(1)


def release(prefix):
    """Stop wineserver and every helper of the prefix now."""
    wine.wineserver_kill(prefix)
    _stop_leftovers(prefix)


def watch(prefix, poll=POLL, idle_polls=IDLE_POLLS, max_wait_start=60):
    """Block until the prefix is idle, then free it. Returns True when it was released."""
    prefix = os.path.realpath(str(prefix))
    started = time.time()
    idle = 0
    seen_work = False
    while True:
        if not Path(prefix).exists():
            return False
        procs = prefix_processes(prefix)
        if not procs:
            return False                      # already gone: nothing to free
        if has_real_work(prefix):
            seen_work = True
            idle = 0
        else:
            # the program may still be starting: give it time before calling the prefix idle
            if seen_work or time.time() - started > max_wait_start:
                idle += 1
                if idle >= idle_polls:
                    release(prefix)
                    return True
        time.sleep(poll)


def spawn_watcher(prefix):
    """Start a detached watcher that outlives the manager window."""
    main_py = Path(__file__).resolve().parent.parent / 'main.py'
    try:
        subprocess.Popen([sys.executable, str(main_py), '--reap', str(prefix)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True, close_fds=True)
    except OSError:
        pass

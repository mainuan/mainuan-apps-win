"""Calls to the privileged helper (pkexec/polkit; direct call when already root)."""
import os
import shutil
import subprocess

from config.constants import HELPER
from core.wine import Cancelled, _kill_group


class HelperError(Exception):
    def __init__(self, code, detail=''):
        super().__init__('%s %s' % (code, detail))
        self.code = code
        self.detail = detail


def available():
    return os.geteuid() == 0 or shutil.which('pkexec') is not None


def run_helper(args, canceller=None, line_cb=None, timeout=3600):
    """Run the helper; stream its lines. Returns (returncode, error_code_or_None, detail)."""
    if not available():
        return 127, 'NOPKEXEC', 'pkexec not found'
    cmd = ([HELPER] if os.geteuid() == 0 else ['pkexec', HELPER]) + list(args)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL, text=True, errors='replace',
                            bufsize=1, start_new_session=True)
    if canceller is not None:
        canceller.set_proc(proc)
    err = {'code': None, 'detail': ''}

    def read():
        for line in proc.stdout:
            line = line.rstrip('\n')
            if line.startswith('ERR '):
                parts = line.split(None, 2)
                err['code'] = parts[1] if len(parts) > 1 else 'ERR'
                err['detail'] = parts[2] if len(parts) > 2 else ''
            if line_cb:
                line_cb(line)

    import threading
    import time
    t = threading.Thread(target=read, daemon=True)
    t.start()
    started = time.time()
    try:
        while proc.poll() is None:
            if canceller is not None and canceller.cancelled:
                _kill_group(proc)
                raise Cancelled()
            if timeout and time.time() - started > timeout:
                _kill_group(proc)
                return 124, 'TIMEOUT', 'helper timed out'
            time.sleep(0.2)
    finally:
        if canceller is not None:
            canceller.set_proc(None)
    t.join(timeout=2)
    if proc.returncode == 126 or proc.returncode == 127:      # pkexec: not authorised / failed
        return proc.returncode, err['code'] or 'NOAUTH', err['detail'] or 'pkexec exit %d' % proc.returncode
    return proc.returncode, err['code'], err['detail']


def must(args, canceller=None, line_cb=None, timeout=3600):
    rc, code, detail = run_helper(args, canceller, line_cb, timeout)
    if rc != 0:
        raise HelperError(code or 'FAILED', detail or 'exit code %s' % rc)

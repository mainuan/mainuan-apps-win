"""Constants for Mainuan APPS WIN."""
import os
from pathlib import Path

APP_ID = 'org.mainuan.appswin'
APP_NAME = 'Mainuan APPS WIN'
APP_VERSION = '1.7.0'

# Protected folder at the root of the system disk (root-owned, read-only for users)
APPS_ROOT = Path(os.environ.get('MAINUAN_APPS_ROOT', '/APPS WINDOWS'))
HELPER = '/usr/lib/mainuan-apps-win/mainuan-apps-win-helper'


def _xdg(var, default):
    return Path(os.environ.get(var) or (Path.home() / default))


DATA_DIR = _xdg('XDG_DATA_HOME', '.local/share')
CACHE_DIR = _xdg('XDG_CACHE_HOME', '.cache')

USER_DATA = DATA_DIR / 'mainuan-apps-win'
RUNTIME_DIR = USER_DATA / 'prefixes'          # per-user working copy of each app's WINE prefix
LOG_DIR = CACHE_DIR / 'mainuan-apps-win' / 'logs'
DESKTOP_DIR = DATA_DIR / 'applications'
ICON_DIR = DATA_DIR / 'icons' / 'hicolor' / '256x256' / 'apps'
ENTRY_PREFIX = 'mainuan-win-'
INSTALLING_PREFIX = '.installing-'

MIME_TYPES = (
    'application/vnd.microsoft.portable-executable',
    'application/x-ms-dos-executable',
    'application/x-msdownload',
    'application/x-dosexec',
    'application/x-msi',
)

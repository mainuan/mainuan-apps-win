"""Make Mainuan APPS WIN the default program for .exe / .msi files (double click)."""
import configparser
import os
from pathlib import Path

from config.constants import APP_ID, MIME_TYPES, USER_DATA

OPTOUT = USER_DATA / '.mime-optout'

DESKTOP_ID = APP_ID + '.desktop'


def _file():
    return Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config') / 'mimeapps.list'


def _load():
    cp = configparser.RawConfigParser(strict=False, delimiters=('=',))
    cp.optionxform = str
    try:
        cp.read(_file(), encoding='utf-8')
    except (configparser.Error, OSError, UnicodeDecodeError):
        cp = configparser.RawConfigParser(strict=False, delimiters=('=',))
        cp.optionxform = str
    return cp


def is_default():
    cp = _load()
    if not cp.has_section('Default Applications'):
        return False
    return all(cp.get('Default Applications', mt, fallback='').split(';')[0] == DESKTOP_ID for mt in MIME_TYPES)


def set_default(on):
    """Write the user's mimeapps.list (what xdg-open, Dolphin and Nautilus read)."""
    try:
        if on:
            OPTOUT.unlink(missing_ok=True)
        else:
            OPTOUT.parent.mkdir(parents=True, exist_ok=True)
            OPTOUT.write_text('1')
    except OSError:
        pass
    cp = _load()
    for sec in ('Default Applications', 'Added Associations'):
        if not cp.has_section(sec):
            cp.add_section(sec)
    for mt in MIME_TYPES:
        cur = [x for x in cp.get('Default Applications', mt, fallback='').split(';') if x and x != DESKTOP_ID]
        added = [x for x in cp.get('Added Associations', mt, fallback='').split(';') if x and x != DESKTOP_ID]
        if on:
            cur.insert(0, DESKTOP_ID)
            added.insert(0, DESKTOP_ID)
        for sec, vals in (('Default Applications', cur), ('Added Associations', added)):
            if vals:
                cp.set(sec, mt, ';'.join(vals) + ';')
            elif cp.has_option(sec, mt):
                cp.remove_option(sec, mt)
    path = _file()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    with open(tmp, 'w', encoding='utf-8') as fh:
        cp.write(fh, space_around_delimiters=False)
    os.replace(tmp, path)

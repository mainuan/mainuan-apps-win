"""Command-line options:  mainuan-apps-win --type= --equivalent= --winetricks= --title= file.exe"""
import re

KINDS = ('inno', 'nsis', 'wix', 'msi', 'installshield', 'squirrel', 'portable')
PROFILES = ('app', 'game')
_VERB = re.compile(r'^[a-z0-9][a-z0-9_.\-]{0,40}$')


def build(type_=None, equivalent=None, winetricks=None, title=None):
    """Validate the raw option strings. Returns a dict (only the options that were given) or raises ValueError."""
    out = {}
    if type_:
        t = type_.strip().lower()
        if t in KINDS:
            out['kind'] = t
        elif t in PROFILES:
            out['profile'] = t
        else:
            raise ValueError('--type must be one of: %s' % ', '.join(KINDS + PROFILES))
    if equivalent:
        eq = equivalent.strip()
        if len(eq) > 80 or re.search(r'[\x00-\x1f]', eq):
            raise ValueError('--equivalent is not valid')
        out['equivalent'] = eq
    if winetricks:
        verbs = [v for v in re.split(r'[,\s]+', winetricks.strip().lower()) if v]
        for v in verbs:
            if not _VERB.match(v):
                raise ValueError('--winetricks: invalid verb %r' % v)
        out['winetricks'] = list(dict.fromkeys(verbs))
    if title:
        t = re.sub(r'[\x00-\x1f]', ' ', title).strip()[:60]
        if t:
            out['title'] = t
    return out


def to_plan(opts):
    """Options -> the `plan` dict understood by InstallJob."""
    plan = {}
    if not opts:
        return plan
    if opts.get('title'):
        plan['title'] = opts['title']
    if opts.get('winetricks'):
        plan['verbs'] = list(opts['winetricks'])
    if opts.get('kind'):
        plan['kind'] = opts['kind']
    if opts.get('profile'):
        plan['game'] = opts['profile'] == 'game'
    return plan


def parse_argv(args):
    """Split ['--type=x', 'a.exe', ...] into (opts, [files]) for the headless mode."""
    raw, files = {}, []
    for a in args:
        m = re.match(r'^--(type|equivalent|winetricks|title)=(.*)$', a)
        if m:
            raw[m.group(1)] = m.group(2)
        elif not a.startswith('-'):
            files.append(a)
    return build(raw.get('type'), raw.get('equivalent'), raw.get('winetricks'), raw.get('title')), files

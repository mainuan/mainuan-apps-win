"""Dependency detection (winetricks verbs) from PE imports and .NET targets."""
import re
from pathlib import Path

from core import wine

# imported DLL (lowercase) -> winetricks verb
_IMPORT_VERBS = (
    (re.compile(r'^(msvcp|vcruntime|concrt|vcomp|mfc|atl)140(_1|_2|_atomic_wait|_codecvt_ids|_threads)?(u)?\.dll$'),
     'vcrun2022'),
    (re.compile(r'^(msvcp|msvcr|mfc|atl|vcomp)120u?\.dll$'), 'vcrun2013'),
    (re.compile(r'^(msvcp|msvcr|mfc|atl|vcomp)110u?\.dll$'), 'vcrun2012'),
    (re.compile(r'^(msvcp|msvcr|mfc|atl|vcomp)100u?\.dll$'), 'vcrun2010'),
    (re.compile(r'^(msvcp|msvcr|mfc|atl|vcomp)90u?\.dll$'), 'vcrun2008'),
    (re.compile(r'^(msvcp|msvcr|mfc|atl|vcomp)80u?\.dll$'), 'vcrun2005'),
    (re.compile(r'^d3dx9_\d+\.dll$'), 'd3dx9'),
    (re.compile(r'^d3dx10(_\d+)?\.dll$'), 'd3dx10'),
    (re.compile(r'^d3dx11_\d+\.dll$'), 'd3dx11_43'),
    (re.compile(r'^d3dcompiler_47\.dll$'), 'd3dcompiler_47'),
    (re.compile(r'^d3dcompiler_43\.dll$'), 'd3dcompiler_43'),
    (re.compile(r'^(xact|x3daudio|xapofx)\d*_\d+\.dll$'), 'xact'),
    (re.compile(r'^msxml6\.dll$'), 'msxml6'),
    (re.compile(r'^gdiplus\.dll$'), 'gdiplus'),
    (re.compile(r'^(msvcr71|msvcp71)\.dll$'), 'vcrun2003'),
    (re.compile(r'^(mfc42u?|msvcirt)\.dll$'), 'mfc42'),
    (re.compile(r'^msvbvm60\.dll$'), 'vb6run'),
    (re.compile(r'^physx(loader|core|device)?(64)?\.dll$'), 'physx'),
    (re.compile(r'^openal32\.dll$'), 'openal'),
    (re.compile(r'^xinput(1_[1-4]|9_1_0)\.dll$'), 'xinput'),
    (re.compile(r'^d3d8\.dll$'), 'd3dx9'),
)
# Where the DLL ships with Windows/WINE already -> no need to install
_BUILTIN_OK = {'gdiplus', 'msxml6'}

# Installed in this order: runtimes first, .NET last (it is the slowest and the most fragile)
_ORDER = ('vcrun', 'mfc', 'vb6run', 'd3d', 'xact', 'xinput', 'physx', 'openal', 'msxml', 'gdiplus', 'dotnet')


def dotnet_verb(target):
    """winetricks verb for a '.NETFramework,Version=vX.Y' / '.NETCoreApp,Version=vX' string."""
    m = re.match(r'(\.NETFramework|\.NETCoreApp),Version=v(\d+)\.(\d+)', target or '')
    if not m:
        return None
    kind, major, minor = m.group(1), int(m.group(2)), int(m.group(3))
    if kind == '.NETFramework':
        if major < 4:
            return 'dotnet35'
        if major == 4 and minor == 0:
            return 'dotnet40'
        return 'dotnet48'
    # modern .NET (desktop runtime covers WinForms/WPF)
    for verb in ('dotnetdesktop%d' % major, 'dotnet%d' % major):
        if wine.winetricks_has(verb):
            return verb
    return None


_FONT_VERBS = ('corefonts', 'allfonts', 'cjkfonts', 'arial', 'times', 'courier', 'tahoma', 'trebuchet', 'andale',
               'comicsans', 'georgia', 'impact', 'verdana', 'webdings')


def _sort_key(verb):
    if verb in _FONT_VERBS:
        return 99
    for i, prefix in enumerate(_ORDER):
        if verb.startswith(prefix):
            return i
    return len(_ORDER)


def verbs_for(pe_info, local_dlls=()):
    """Winetricks verbs needed by a program. `local_dlls`: DLL names shipped next to it."""
    local = {d.lower() for d in local_dlls}
    verbs = []
    for imp in sorted(pe_info.imports):
        if imp in local:
            continue
        for rx, verb in _IMPORT_VERBS:
            if rx.match(imp):
                if verb not in verbs and verb not in _BUILTIN_OK:
                    verbs.append(verb)
                break
    if pe_info.is_dotnet:
        v = dotnet_verb(pe_info.dotnet_target)
        if v and v not in verbs:
            verbs.append(v)
    verbs = [v for v in verbs if wine.winetricks_has(v)]
    verbs.sort(key=_sort_key)
    return verbs


def verb_label(verb):
    names = {
        'corefonts': 'Microsoft fonts', 'allfonts': 'Microsoft fonts (all)', 'gdiplus': 'GDI+',
        'msls31': 'Microsoft Line Services', 'msxml6': 'MSXML 6', 'riched20': 'Rich Edit 2.0', 'win10': 'Windows 10 mode',
        'vcrun2022': 'Visual C++ 2015-2022', 'vcrun2013': 'Visual C++ 2013', 'vcrun2012': 'Visual C++ 2012',
        'vcrun2010': 'Visual C++ 2010', 'vcrun2008': 'Visual C++ 2008', 'vcrun2005': 'Visual C++ 2005',
        'dotnet35': '.NET Framework 3.5', 'dotnet40': '.NET Framework 4.0', 'dotnet48': '.NET Framework 4.8',
        'd3dx9': 'DirectX 9 (d3dx9)', 'd3dx10': 'DirectX 10 (d3dx10)', 'd3dx11_43': 'DirectX 11 (d3dx11)',
        'd3dcompiler_47': 'D3D Compiler 47', 'd3dcompiler_43': 'D3D Compiler 43', 'xact': 'DirectX Audio (XACT)',
    }
    if verb in names:
        return names[verb]
    m = re.match(r'dotnet(?:desktop)?(\d+)$', verb)
    if m:
        return '.NET %s' % m.group(1)
    return verb


def local_dlls(directory, limit=200):
    out = []
    try:
        for i, p in enumerate(Path(directory).iterdir()):
            if i >= limit:
                break
            if p.suffix.lower() == '.dll':
                out.append(p.name.lower())
    except OSError:
        pass
    return out


# ── universal base + the big online bootstrappers (Office / Adobe) ──────────────
# Only what is really needed is installed (fast installs). The big bootstrappers get a small, quick set;
# fonts go last because their download servers are slow and a failure there is harmless.
UNIVERSAL_VERBS = ()
_OFFICE_VERBS = ('gdiplus', 'msls31', 'msxml6', 'riched20', 'vcrun2022', 'win10', 'corefonts')
_ADOBE_VERBS = ('gdiplus', 'riched20', 'vcrun2022', 'win10', 'corefonts')


def bootstrap_kind(pe_info):
    """'office' / 'adobe' when the EXE is Microsoft 365 / Adobe Creative Cloud online setup, else None."""
    vs = (pe_info.version or {}) if pe_info else {}
    text = ' '.join(str(vs.get(k) or '') for k in ('ProductName', 'FileDescription', 'InternalName',
                                                     'OriginalFilename', 'CompanyName')).lower()
    if re.search(r'microsoft 365|microsoft office|office 365|click-to-run|office16|officeclicktorun', text):
        return 'office'
    if 'adobe' in text and re.search(r'installer|creative cloud|set-?up', text):
        return 'adobe'
    return None


def base_verbs(pe_info, extra=()):
    """Universal libraries every program gets + what the installer family needs, in install order."""
    verbs = list(UNIVERSAL_VERBS)
    kind = bootstrap_kind(pe_info)
    if kind == 'office':
        verbs += _OFFICE_VERBS
    elif kind == 'adobe':
        verbs += _ADOBE_VERBS
    verbs += [v for v in extra if v]
    seen, out = set(), []
    for v in verbs:
        if v not in seen and wine.winetricks_has(v):
            seen.add(v)
            out.append(v)
    return out


def registry_tweaks(pe_info, kind=None):
    """Safe `wine reg ...` commands that make installers behave better under WINE."""
    out = []
    if kind in ('nsis', 'inno', None) or bootstrap_kind(pe_info):
        out += dotnet_flag_commands()
    if bootstrap_kind(pe_info) == 'office':
        out += [
            ['reg', 'add', 'HKCU\\Software\\Wine\\DllOverrides', '/v', 'sppc', '/t', 'REG_SZ', '/d',
             'native,builtin', '/f'],
            ['reg', 'add', 'HKCU\\Software\\Wine\\Direct3D', '/v', 'MaxVersionGL', '/t', 'REG_DWORD', '/d',
             '196610', '/f'],
        ]
    return out


# electron-builder / NSIS installers refuse to run when .NET 4.5+ is not registered (and then try to download it,
# which fails under WINE: "Failed to install the .NET Framework"). Registering it is instant; installing the
# real .NET 4.8 takes many minutes and is not needed by these programs.
def dotnet_flag_commands():
    key = 'HKLM\\SOFTWARE\\Microsoft\\NET Framework Setup\\NDP\\v4\\Full'
    out = []
    for arch in ('/reg:64', '/reg:32'):
        out.append(['reg', 'add', key, '/v', 'Release', '/t', 'REG_DWORD', '/d', '528040', '/f', arch])
    return out


def verb_cost(verb):
    """Rough seconds a winetricks verb takes (used for the time estimate shown to the user)."""
    if verb.startswith('dotnet'):
        return 600
    if verb in _FONT_VERBS:
        return 90
    if verb.startswith('vcrun'):
        return 50
    return 35

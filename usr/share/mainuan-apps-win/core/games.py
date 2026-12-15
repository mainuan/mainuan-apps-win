"""Game profile: Proton-GE through umu-launcher (when installed), DXVK/VKD3D, GameMode, MangoHud."""
import glob
import json
import shutil

from config.constants import USER_DATA

_GAME_DLLS = ('d3d9.dll', 'd3d10.dll', 'd3d10_1.dll', 'd3d11.dll', 'd3d12.dll', 'dxgi.dll', 'xinput1_3.dll',
              'xinput1_4.dll', 'xinput9_1_0.dll', 'steam_api.dll', 'steam_api64.dll', 'dinput8.dll', 'fmodex.dll',
              'fmod.dll', 'binkw32.dll', 'binkw64.dll', 'xaudio2_7.dll', 'xaudio2_9.dll', 'd3dx9_43.dll',
              'd3dx11_43.dll', 'x3daudio1_7.dll')
CONFIG = USER_DATA / 'settings.json'


def is_game(pe_info, categories=''):
    if 'game' in (categories or '').lower():
        return True
    imports = getattr(pe_info, 'imports', None) or set()
    hits = sum(1 for d in _GAME_DLLS if d in imports)
    return hits >= 1 and any(d in imports for d in ('d3d9.dll', 'd3d10.dll', 'd3d11.dll', 'd3d12.dll', 'dxgi.dll',
                                                      'steam_api.dll', 'steam_api64.dll'))


def umu_bin():
    return shutil.which('umu-run')


def has_vulkan():
    return bool(shutil.which('vulkaninfo') or glob.glob('/usr/share/vulkan/icd.d/*.json')
                or glob.glob('/etc/vulkan/icd.d/*.json'))


def game_verbs():
    """Libraries every game prefix gets. With Proton-GE (umu) DXVK/VKD3D come with the runtime."""
    verbs = ['vcrun2022', 'd3dx9', 'd3dcompiler_47', 'xact']
    if not umu_bin():
        verbs += ['dxvk', 'vkd3d']
    return verbs


# ── small per-user settings ──────────────────────────────────────────────────
def get_setting(key, default=False):
    try:
        return json.loads(CONFIG.read_text()).get(key, default)
    except (OSError, ValueError):
        return default


def set_setting(key, value):
    try:
        data = json.loads(CONFIG.read_text())
    except (OSError, ValueError):
        data = {}
    data[key] = value
    CONFIG.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.write_text(json.dumps(data))


def launch_command(exe_unix, wine_cmd):
    """(command list, extra env) to start a game. Proton-GE via umu-run when available, else WINE + DXVK."""
    env = {}
    if get_setting('mangohud') and shutil.which('mangohud'):
        env['MANGOHUD'] = '1'
    if umu_bin():
        env.update({'PROTONPATH': 'GE-Proton', 'GAMEID': 'umu-0', 'STORE': 'none'})
        cmd = [umu_bin(), exe_unix]
    else:
        cmd = list(wine_cmd)
    if shutil.which('gamemoderun'):
        cmd = ['gamemoderun'] + cmd
    if env.get('MANGOHUD') and not umu_bin():
        cmd = ['mangohud'] + cmd
    return cmd, env

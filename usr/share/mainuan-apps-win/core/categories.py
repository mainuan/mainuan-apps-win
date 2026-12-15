"""Guess the freedesktop menu category of a Windows program."""
import re

# (regex on name/description/company/exe name, categories)
_RULES = (
    (r'steam|epic games|gog galaxy|launcher|\bgame|games|minecraft|roblox|unity player|chess|poker|solitaire|'
     r'simulator|racing|shooter|battle|warcraft|riot|valorant|league of legends|fortnite|origin|uplay|ubisoft',
     'Game;'),
    (r'chrome|firefox|opera|brave|vivaldi|edge|browser|thunderbird|outlook|mailbird|email|e-mail',
     'Network;WebBrowser;'),
    (r'discord|telegram|whatsapp|skype|zoom|teams|slack|signal|messenger|viber|chat|icq|mirc',
     'Network;InstantMessaging;'),
    (r'torrent|filezilla|ftp|winscp|putty|vpn|teamviewer|anydesk|remote|download manager|jdownloader',
     'Network;'),
    (r'vlc|media player|mpc-hc|potplayer|kmplayer|foobar|winamp|spotify|itunes|musicbee|aimp|video player|'
     r'audio player|kodi|plex',
     'AudioVideo;Player;'),
    (r'audacity|fl studio|ableton|reaper|cubase|daw\b|synth|sound ?forge|wavelab|mp3|music|audio editor|'
     r'recorder|obs studio|camtasia|handbrake|ffmpeg|video editor|premiere|davinci|vegas|movie|subtitle',
     'AudioVideo;'),
    (r'photoshop|gimp|paint|krita|illustrator|inkscape|coreldraw|lightroom|photo|image|picture|draw|'
     r'sketch|blender|3d|cad\b|autocad|sketchup|render|design|icon|viewer|irfan|xnview|faststone',
     'Graphics;'),
    (r'word|excel|powerpoint|office|libreoffice|openoffice|wps|writer|calc\b|impress|acrobat|pdf|reader|'
     r'notepad|editor|note|onenote|evernote|accounting|invoice|finance|calendar|planner|dictionary',
     'Office;'),
    (r'visual studio|vscode|code\b|devenv|eclipse|intellij|pycharm|android studio|compiler|sdk|python|'
     r'java|git\b|github|sublime|atom|ide\b|debugger|hex editor|programming|assembler|delphi|lazarus',
     'Development;'),
    (r'calculator|math|matlab|scilab|geogebra|science|chemistry|physics|astronomy|statistic|origin lab',
     'Science;Education;'),
    (r'learn|school|study|teach|education|typing|quiz|language|anki',
     'Education;'),
    (r'antivirus|firewall|cleaner|registry|driver|bios|monitor|benchmark|cpu-z|gpu-z|hwinfo|system|'
     r'defrag|partition|disk|backup|recovery|usb|format|task manager',
     'System;'),
    (r'zip|rar|7-zip|winrar|archive|extract|compress|rename|search|everything|launcher|clipboard|'
     r'screenshot|capture|ocr|password|keepass|convert|utility|tool',
     'Utility;'),
)

_GAME_IMPORTS = ('steam_api.dll', 'steam_api64.dll', 'xinput1_3.dll', 'xinput1_4.dll', 'xinput9_1_0.dll',
                 'd3d9.dll', 'd3d11.dll', 'd3d12.dll', 'dxgi.dll', 'opengl32.dll', 'fmod.dll', 'fmodex.dll',
                 'openal32.dll', 'unityplayer.dll', 'vulkan-1.dll', 'dinput8.dll', 'xaudio2_7.dll')

LABELS = {
    'Game': 'Games', 'Network': 'Internet', 'Office': 'Office', 'Graphics': 'Graphics',
    'AudioVideo': 'Multimedia', 'Development': 'Development', 'Utility': 'Utilities',
    'System': 'System', 'Education': 'Education', 'Science': 'Science',
}


def guess(text_fields, imports=()):
    """Return a Categories= value such as 'Network;WebBrowser;'."""
    hay = ' '.join(t for t in text_fields if t).lower()
    for pattern, cats in _RULES:
        if re.search(pattern, hay):
            return cats
    low = {i.lower() for i in imports}
    if len(low & set(_GAME_IMPORTS)) >= 2 or 'steam_api.dll' in low or 'steam_api64.dll' in low \
            or 'unityplayer.dll' in low:
        return 'Game;'
    return 'Utility;'


def main_category(cats):
    first = (cats or 'Utility;').split(';')[0]
    return first if first in LABELS else 'Utility'

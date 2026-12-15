"""Tiny Windows .lnk (shell link) reader: returns the local target path."""
import struct


def _cstr(d, off):
    end = d.find(b'\0', off)
    return d[off:end if end >= 0 else len(d)].decode('cp1252', 'replace')


def _ustr(d, off):
    end = off
    while end + 1 < len(d) and d[end:end + 2] != b'\0\0':
        end += 2
    return d[off:end].decode('utf-16le', 'replace')


def target(path):
    try:
        with open(path, 'rb') as fh:
            d = fh.read(1 << 20)
        if len(d) < 0x4c or struct.unpack_from('<I', d, 0)[0] != 0x4c:
            return None
        flags = struct.unpack_from('<I', d, 0x14)[0]
        off = 0x4c
        if flags & 1:                                   # HasLinkTargetIDList
            off += 2 + struct.unpack_from('<H', d, off)[0]
        if not flags & 2:                               # HasLinkInfo
            return None
        li = off
        _size, hsize, lflags, _vol, base_off, _net, suffix_off = struct.unpack_from('<IIIIIII', d, li)
        if not lflags & 1:
            return None
        base = suffix = ''
        if hsize >= 0x24:
            ub, us = struct.unpack_from('<II', d, li + 28)
            if ub:
                base = _ustr(d, li + ub)
            if us:
                suffix = _ustr(d, li + us)
        if not base:
            base = _cstr(d, li + base_off)
            suffix = _cstr(d, li + suffix_off) if suffix_off else ''
        full = base + suffix
        return full or None
    except (OSError, struct.error):
        return None

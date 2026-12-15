"""Minimal, dependency-free reader for Windows PE files (EXE/DLL).

Extracts what the installer needs: architecture, imported DLLs, .NET target,
version strings (ProductName, ...), the main icon and the installer technology.
Everything is bounds-checked: a malformed file never raises out of this module.
"""
import mmap
import re
import struct

MACHINES = {0x014c: 'x86', 0x8664: 'x64', 0xAA64: 'arm64', 0x01c4: 'arm'}
PNG_MAGIC = b'\x89PNG\r\n\x1a\n'
RT_ICON, RT_VERSION, RT_GROUP_ICON = 3, 16, 14

# Installer technologies: (signature bytes, kind)
_SIGNATURES = (
    (b'Inno Setup Setup Data', 'inno'),
    (b'Nullsoft Install System', 'nsis'),
    (b'NullsoftInst', 'nsis'),
    (b'WixBundleManifest', 'wix'),
    (b'InstallShield', 'installshield'),
    (b'Squirrel', 'squirrel'),
)


class PEInfo:
    def __init__(self):
        self.valid = False
        self.machine = None
        self.subsystem = 0
        self.imports = set()
        self.is_dotnet = False
        self.dotnet_target = ''      # e.g. ".NETFramework,Version=v4.8"
        self.version = {}
        self.section_names = []
        self.installer_kind = None

    @property
    def is_gui(self):
        return self.subsystem == 2


class PEFile:
    def __init__(self, path):
        self.path = str(path)
        self.info = PEInfo()
        self._f = None
        self._m = None
        self._sections = []
        self._dirs = []
        self._res_base = None
        try:
            self._f = open(self.path, 'rb')
            if self._size() < 64:
                return
            self._m = mmap.mmap(self._f.fileno(), 0, access=mmap.ACCESS_READ)
            self._parse_headers()
        except (OSError, ValueError, struct.error):
            pass

    def _size(self):
        import os
        return os.fstat(self._f.fileno()).st_size

    def close(self):
        try:
            if self._m is not None:
                self._m.close()
            if self._f is not None:
                self._f.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        self.close()

    # ── headers ───────────────────────────────────────────────────────────────
    def _parse_headers(self):
        m = self._m
        if m[:2] != b'MZ':
            return
        pe = struct.unpack_from('<I', m, 0x3c)[0]
        if pe + 24 > len(m) or m[pe:pe + 4] != b'PE\0\0':
            return
        machine, nsec, _ts, _sym, _nsym, optsize, _chars = struct.unpack_from('<HHIIIHH', m, pe + 4)
        opt = pe + 24
        magic = struct.unpack_from('<H', m, opt)[0]
        if magic == 0x10b:
            dd_off, ndd_off = opt + 96, opt + 92
        elif magic == 0x20b:
            dd_off, ndd_off = opt + 112, opt + 108
        else:
            return
        self.info.machine = MACHINES.get(machine, hex(machine))
        self.info.subsystem = struct.unpack_from('<H', m, opt + 68)[0]
        ndd = min(struct.unpack_from('<I', m, ndd_off)[0], 16)
        for i in range(ndd):
            self._dirs.append(struct.unpack_from('<II', m, dd_off + 8 * i))
        sec = opt + optsize
        for i in range(min(nsec, 96)):
            name, vsize, vaddr, rsize, rptr = struct.unpack_from('<8sIIII', m, sec + 40 * i)
            self._sections.append((vaddr, max(vsize, rsize), rptr, rsize))
            self.info.section_names.append(name.rstrip(b'\0').decode('latin1', 'replace'))
        self.info.valid = True
        self._parse_imports()
        self._parse_clr()
        self._detect_installer()

    def _rva(self, rva):
        for vaddr, vsize, rptr, rsize in self._sections:
            if vaddr <= rva < vaddr + max(vsize, 1):
                off = rptr + (rva - vaddr)
                return off if off < len(self._m) else None
        return None

    def _cstr(self, off, limit=256):
        end = self._m.find(b'\0', off, off + limit)
        if end < 0:
            end = off + limit
        return self._m[off:end].decode('latin1', 'replace')

    def _dir(self, idx):
        if idx < len(self._dirs):
            return self._dirs[idx]
        return (0, 0)

    def _parse_imports(self):
        try:
            rva, size = self._dir(1)
            off = self._rva(rva) if rva and size else None
            n = 0
            while off is not None and n < 512:
                name_rva = struct.unpack_from('<I', self._m, off + 12)[0]
                if name_rva == 0:
                    break
                no = self._rva(name_rva)
                if no is not None:
                    self.info.imports.add(self._cstr(no).lower())
                off += 20
                n += 1
            rva, size = self._dir(13)           # delay-load imports
            off = self._rva(rva) if rva and size else None
            n = 0
            while off is not None and n < 512:
                name_rva = struct.unpack_from('<I', self._m, off + 4)[0]
                if name_rva == 0:
                    break
                no = self._rva(name_rva)
                if no is not None:
                    self.info.imports.add(self._cstr(no).lower())
                off += 32
                n += 1
        except (struct.error, ValueError):
            pass

    def _parse_clr(self):
        rva, size = self._dir(14)
        if rva and size:
            self.info.is_dotnet = True
        if self.info.is_dotnet or 'mscoree.dll' in self.info.imports:
            self.info.is_dotnet = True
            for marker in (b'.NETCoreApp,Version=v', b'.NETFramework,Version=v'):
                pos = self._m.find(marker)
                if pos >= 0:
                    chunk = self._m[pos:pos + 48]
                    mm = re.match(rb'[\w.]+,Version=v[\d.]+', chunk)
                    if mm:
                        self.info.dotnet_target = mm.group(0).decode('ascii', 'replace')
                        return
            if self._m.find(b'v4.0.30319') >= 0:
                self.info.dotnet_target = '.NETFramework,Version=v4.0'
            elif self._m.find(b'v2.0.50727') >= 0:
                self.info.dotnet_target = '.NETFramework,Version=v2.0'

    def _detect_installer(self):
        if '.wixburn' in self.info.section_names:
            self.info.installer_kind = 'wix'
            return
        for sig, kind in _SIGNATURES:
            if self._m.find(sig) >= 0:
                self.info.installer_kind = kind
                return

    # ── resources ─────────────────────────────────────────────────────────────
    def _res(self):
        if self._res_base is None:
            rva, size = self._dir(2)
            self._res_base = (rva, self._rva(rva)) if rva and size else (0, -1)
        return self._res_base

    def _read_dir(self, base_off, rel):
        o = base_off + rel
        named, ids = struct.unpack_from('<HH', self._m, o + 12)
        out = []
        for i in range(min(named + ids, 512)):
            nm, ofs = struct.unpack_from('<II', self._m, o + 16 + 8 * i)
            out.append((None if nm & 0x80000000 else nm, ofs))
        return out

    def resources(self, rtype):
        """[(resource_id, bytes)] for a numeric resource type (first language)."""
        items = []
        try:
            _rva, base = self._res()
            if base is None or base < 0:
                return items
            for tid, ofs in self._read_dir(base, 0):
                if tid != rtype or not ofs & 0x80000000:
                    continue
                for rid, ofs2 in self._read_dir(base, ofs & 0x7fffffff):
                    if rid is None:
                        continue
                    if ofs2 & 0x80000000:
                        langs = self._read_dir(base, ofs2 & 0x7fffffff)
                        if not langs:
                            continue
                        ofs2 = langs[0][1]
                    data_rva, size, _cp, _r = struct.unpack_from('<IIII', self._m, base + (ofs2 & 0x7fffffff))
                    off = self._rva(data_rva)
                    if off is not None and 0 < size < 32 * 1024 * 1024:
                        items.append((rid, bytes(self._m[off:off + size])))
        except (struct.error, ValueError):
            pass
        items.sort(key=lambda x: x[0])
        return items

    def version_strings(self):
        out = {}
        blobs = self.resources(RT_VERSION)
        if not blobs:
            return out
        text = blobs[0][1].decode('utf-16le', errors='ignore')
        for key in ('ProductName', 'FileDescription', 'CompanyName', 'ProductVersion',
                    'FileVersion', 'InternalName', 'OriginalFilename'):
            mm = re.search(re.escape(key) + r'\x00+([^\x00]+)', text)
            if mm:
                out[key] = mm.group(1).strip()
        self.info.version = out
        return out

    def icon_image(self):
        """Best icon of the first icon group as (kind, bytes): 'png' or 'ico'."""
        groups = self.resources(RT_GROUP_ICON)
        if not groups:
            return None
        icons = dict(self.resources(RT_ICON))
        data = groups[0][1]
        try:
            _r, _t, count = struct.unpack_from('<HHH', data, 0)
            best = None
            for i in range(min(count, 64)):
                w, h, _cc, _r2, _pl, bits, _size, iid = struct.unpack_from('<BBBBHHIH', data, 6 + 14 * i)
                w, h = w or 256, h or 256
                if iid not in icons:
                    continue
                key = (min(w, 256), bits)
                if best is None or key > best[0]:
                    best = (key, w, h, bits, icons[iid])
            if best is None:
                return None
            _k, w, h, bits, blob = best
            if blob[:8] == PNG_MAGIC:
                return ('png', blob)
            ico = struct.pack('<HHH', 0, 1, 1) + struct.pack(
                '<BBBBHHII', w % 256, h % 256, 0, 0, 1, bits, len(blob), 22) + blob
            return ('ico', ico)
        except (struct.error, ValueError):
            return None

    def find(self, needle):
        return self._m.find(needle) if self._m is not None else -1


def parse(path):
    """Return PEInfo (valid=False when the file is not a PE)."""
    with PEFile(path) as pf:
        info = pf.info
        if info.valid:
            pf.version_strings()
        return info


def icon_png_bytes(path):
    """Main icon of an EXE as PNG bytes, or None."""
    with PEFile(path) as pf:
        if not pf.info.valid:
            return None
        img = pf.icon_image()
    if not img:
        return None
    kind, blob = img
    if kind == 'png':
        return blob
    try:
        import gi
        gi.require_version('GdkPixbuf', '2.0')
        from gi.repository import GdkPixbuf
        loader = GdkPixbuf.PixbufLoader.new_with_type('ico')
        loader.write(blob)
        loader.close()
        pix = loader.get_pixbuf()
        if pix is None:
            return None
        ok, buf = pix.save_to_bufferv('png', [], [])
        return bytes(buf) if ok else None
    except Exception:
        return None

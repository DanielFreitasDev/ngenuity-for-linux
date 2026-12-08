"""Imports the visual assets used by the interface from an official NGENUITY installer.

The user downloads the official NGENUITY installer from HyperX's website and
imports it (``ngenuity-for-linux import-assets INSTALLER...``):

- 2.39 (legacy): photo of the Alloy Origins in each layout, effect icons.
- 3.x (the new NGENUITY, built with Avalonia): RBNo3.1 font, Inter font,
  icons and wallpapers of the current interface.

Everything goes to ~/.local/share/ngenuity-for-linux/assets (honoring
XDG_DATA_HOME). The files remain the property of HP: they stay only on the
user's machine and are never part of this project. Without them the interface
works the same, with a keyboard drawn in CSS, the system font and its own icons.

Nothing in the installer is executed: the .exe is read as data. The 2.39 is a
.NET .exe with an embedded zip ("Setup" resource -> msix). The 3.x is a
Velopack package (the .exe itself is a zip); the images live in the
"!AvaloniaResources" package inside the .NET DLLs.
"""

from __future__ import annotations

import io
import mmap
import os
import shutil
import struct
import tempfile
import zipfile
from pathlib import Path

WANTED_PREFIXES = (
    "Assets/Devices/AlloyOrigins/",
    "Assets/Fonts/RBNo3.1-Book.ttf",
    "Assets/Fonts/RBNo3.1-Medium.ttf",
    "Assets/Fonts/RBNo3.1-Bold.ttf",
    "Assets/Fonts/RBNo3.1-Black.ttf",
    "Assets/Effects/",
    "Assets/Keys/",
    "Assets/Images/DesktopBackground.png",
    "Assets/Icons/nav_keyboard.svg",
    "Assets/Icons/game-mode.svg",
    "Assets/Icons/game-link.svg",
    "Assets/Icons/preset.svg",
    "Assets/Icons/sync.svg",
)


# NGENUITY 3.x: (package DLL, prefix inside !AvaloniaResources, destination folder)
NG3_DIR = "ng3"
NG3_WANTED = (
    ("lib/app/NGENUITY.Controls.dll", "/Assets/Fonts/", "Fonts"),
    ("lib/app/NGENUITY.Controls.dll", "/Assets/Icons/", "ControlIcons"),
    ("lib/app/NGENUITY.dll", "/Assets/Icons/", "Icons"),
    ("lib/app/NGENUITY.Assets.dll", "/Images/Wallpapers/", "Wallpapers"),
    ("lib/app/NGENUITY.Assets.dll", "/Images/Thumbnails/", "Thumbnails"),
    ("lib/app/NGENUITY.Assets.dll", "/Logos/", "Logos"),
    ("lib/app/Avalonia.Fonts.Inter.dll", "/Assets/", "Inter"),
)
NG3_TYPES = (".svg", ".png", ".otf", ".ttf")


def assets_dir() -> Path:
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return Path(base) / "ngenuity-for-linux" / "assets"


class _Window(io.RawIOBase):
    """Read-only window over part of an mmap (the zip lives inside the .exe)."""

    def __init__(self, data: mmap.mmap, start: int, length: int):
        self._data, self._start, self._len, self._pos = data, start, length, 0

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._pos

    def seek(self, offset: int, whence: int = 0) -> int:
        base = {0: 0, 1: self._pos, 2: self._len}[whence]
        self._pos = max(0, min(self._len, base + offset))
        return self._pos

    def readinto(self, buffer) -> int:
        n = min(len(buffer), self._len - self._pos)
        start = self._start + self._pos
        buffer[:n] = self._data[start : start + n]
        self._pos += n
        return n


def _read7(blob, i: int) -> tuple[int, int]:
    value = shift = 0
    while True:
        byte = blob[i]
        i += 1
        value |= (byte & 0x7F) << shift
        shift += 7
        if byte < 0x80:
            return value, i


def _rva_to_offset(data, rva: int) -> int:
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    sections = struct.unpack_from("<H", data, pe + 6)[0]
    optional = struct.unpack_from("<H", data, pe + 20)[0]
    for n in range(sections):
        entry = pe + 24 + optional + n * 40
        vsize, va, rsize, raw = struct.unpack_from("<IIII", data, entry + 8)
        if va <= rva < va + max(vsize, rsize):
            return rva - va + raw
    raise ValueError("address outside the PE sections")


def _resource_blobs(data):
    """Walks the embedded resources of a .NET assembly: (start, size) of each one."""
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    magic = struct.unpack_from("<H", data, pe + 24)[0]
    dirs = pe + 24 + (96 if magic == 0x10B else 112)
    cli_rva = struct.unpack_from("<I", data, dirs + 14 * 8)[0]
    if not cli_rva:
        raise ValueError("not a .NET assembly")
    cli = _rva_to_offset(data, cli_rva)
    res_rva, res_size = struct.unpack_from("<II", data, cli + 24)
    if not res_rva:
        return
    base = _rva_to_offset(data, res_rva)
    # Each resource is "int32 size + data". The C# compiler aligns the next one to
    # 8 bytes; DLLs rewritten by Avalonia (Mono.Cecil) do not align. We follow both
    # paths; the caller recognizes the right resource by its content.
    pending, seen = [0], set()
    while pending:
        offset = pending.pop()
        if offset in seen or offset + 4 > res_size:
            continue
        seen.add(offset)
        length = struct.unpack_from("<I", data, base + offset)[0]
        if offset + 4 + length > res_size:
            continue
        yield base + offset + 4, length
        following = offset + 4 + length
        pending.extend({following, (following + 7) & ~7})


def _find_setup_zip(data) -> tuple[int, int]:
    """Finds the .NET "Setup" resource (the app package) inside the 2.39 installer."""
    for start, _length in _resource_blobs(data):
        found = _find_in_resources(data, start)
        if found:
            return found
    raise ValueError("'Setup' resource not found: is this the NGENUITY 2.39 installer?")


def _find_in_resources(data, start: int) -> tuple[int, int] | None:
    if struct.unpack_from("<I", data, start)[0] != 0xBEEFCACE:
        return None
    header_len = struct.unpack_from("<I", data, start + 8)[0]
    i = start + 12 + header_len
    _version, count, types = struct.unpack_from("<III", data, i)
    i += 12
    for _ in range(types):
        length, i = _read7(data, i)
        i += length
    i += (-(i - start)) % 8
    i += 4 * count
    name_offsets = struct.unpack_from(f"<{count}I", data, i)
    i += 4 * count
    data_section = struct.unpack_from("<I", data, i)[0]
    names_start = i + 4
    for name_offset in name_offsets:
        j = names_start + name_offset
        length, j = _read7(data, j)
        name = bytes(data[j : j + length]).decode("utf-16le")
        value_offset = struct.unpack_from("<I", data, j + length)[0]
        if name != "Setup":
            continue
        k = start + data_section + value_offset
        _type_code, k = _read7(data, k)
        size = struct.unpack_from("<I", data, k)[0]
        return k + 4, size
    return None


def _avalonia_entries(data, start: int, length: int) -> list[tuple[str, int, int]] | None:
    """Index of the "!AvaloniaResources" package: [(path, start, size)], or None.

    Format (Avalonia 11): int32 index size; index = int32 version (1 or 2),
    int32 count and, for each file, string (7-bit length + UTF-8),
    int32 position and int32 size, relative to the end of the index.
    """
    if length < 12:
        return None
    index_len, version, count = struct.unpack_from("<iii", data, start)
    if version not in (1, 2) or not 8 <= index_len < length or not 0 < count < 100_000:
        return None
    pos, end = start + 12, start + 4 + index_len
    entries = []
    for _ in range(count):
        size, pos = _read7(data, pos)
        path = bytes(data[pos : pos + size]).decode("utf-8", "replace")
        pos += size
        offset, item_len = struct.unpack_from("<ii", data, pos)
        pos += 8
        if (
            not path.startswith("/")
            or pos > end
            or offset < 0
            or item_len < 0
            or 4 + index_len + offset + item_len > length
        ):
            return None
        entries.append((path, end + offset, item_len))
    return entries


def _import_ngenuity3(bundle: zipfile.ZipFile, target: Path) -> int:
    copied = 0
    root = (target / NG3_DIR).resolve()
    for dll in dict.fromkeys(name for name, _, _ in NG3_WANTED):
        wanted = [(prefix, dest) for name, prefix, dest in NG3_WANTED if name == dll]
        # The images DLL is ~270 MB: it goes to a temporary file and is read with mmap.
        with tempfile.TemporaryFile(dir=target) as tmp:
            with bundle.open(dll) as src:
                shutil.copyfileobj(src, tmp, 1024 * 1024)
            tmp.flush()
            with mmap.mmap(tmp.fileno(), 0, access=mmap.ACCESS_READ) as data:
                for start, length in _resource_blobs(data):
                    for path, begin, size in _avalonia_entries(data, start, length) or ():
                        for prefix, dest in wanted:
                            if not path.startswith(prefix) or not path.lower().endswith(NG3_TYPES):
                                continue
                            destination = (root / dest / path[len(prefix) :]).resolve()
                            if root not in destination.parents:
                                continue
                            destination.parent.mkdir(parents=True, exist_ok=True)
                            destination.write_bytes(data[begin : begin + size])
                            copied += 1
    return copied


def _import_legacy(installer: Path, target: Path) -> int:
    copied = 0
    with open(installer, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        start, size = _find_setup_zip(data)
        with zipfile.ZipFile(io.BufferedReader(_Window(data, start, size))) as bundle:
            msix_name = next(n for n in bundle.namelist() if n.endswith("_x64.msix"))
            with bundle.open(msix_name) as msix_file, zipfile.ZipFile(msix_file) as msix:
                for member in msix.infolist():
                    name = member.filename.replace("%20", " ")
                    if not name.startswith(WANTED_PREFIXES) or member.is_dir():
                        continue
                    relative = Path(name).relative_to("Assets")
                    if ".." in relative.parts:
                        continue
                    destination = target / relative
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_bytes(msix.read(member))
                    copied += 1
    return copied


def import_assets(installer: Path, target: Path | None = None) -> int:
    """Imports from a 2.39 or 3.x installer (the format is detected from the content)."""
    target = target or assets_dir()
    target.mkdir(parents=True, exist_ok=True)
    if zipfile.is_zipfile(installer):
        with zipfile.ZipFile(installer) as bundle:
            if "lib/app/NGENUITY.dll" in bundle.namelist():
                return _import_ngenuity3(bundle, target)
    return _import_legacy(installer, target)

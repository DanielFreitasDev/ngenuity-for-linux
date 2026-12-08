"""Import of the NGENUITY 3.x assets."""

import hashlib
import io
import os
import ssl
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from ngenuity_for_linux import assets


def avalonia_blob(files: dict[str, bytes]) -> bytes:
    """Builds an "!AvaloniaResources" package (Avalonia 11 format, index version 2)."""
    index = bytearray(struct.pack("<ii", 2, len(files)))
    data = bytearray()
    for path, content in files.items():
        name = path.encode()
        index += bytes([len(name)]) + name + struct.pack("<ii", len(data), len(content))
        data += content
    return struct.pack("<i", len(index)) + bytes(index) + bytes(data)


def fake_dotnet_dll(resources: list[bytes], align: bool) -> bytes:
    """Minimal PE with a CLI header and embedded resources ("int32 size + data").

    align=True mimics the C# compiler (next resource aligned to 8 bytes);
    align=False mimics DLLs rewritten by Avalonia (resources back to back).
    """
    section_rva, section_raw = 0x1000, 0x200
    blob = bytearray()
    for res in resources:
        blob += struct.pack("<I", len(res)) + res
        if align:
            blob += bytes((-len(blob)) % 8)
    cli_rva = section_rva
    res_rva = section_rva + 0x48
    section = bytearray(0x48)
    struct.pack_into("<II", section, 24, res_rva, len(blob))  # CLI: Resources (RVA, size)
    section += blob
    pe = 0x80
    head = bytearray(section_raw)
    head[0:2] = b"MZ"
    struct.pack_into("<I", head, 0x3C, pe)
    head[pe : pe + 4] = b"PE\0\0"
    struct.pack_into("<HH", head, pe + 4, 0x14C, 1)  # machine, 1 section
    struct.pack_into("<H", head, pe + 20, 224)  # optional header size (PE32)
    opt = pe + 24
    struct.pack_into("<H", head, opt, 0x10B)
    struct.pack_into("<II", head, opt + 96 + 14 * 8, cli_rva, 0x48)
    sec = opt + 224
    struct.pack_into("<IIII", head, sec + 8, len(section), section_rva, len(section), section_raw)
    return bytes(head) + bytes(section)


def fake_ngenuity3_installer() -> bytes:
    """A small NGENUITY 3.x installer: a Velopack zip with Avalonia resources in its DLLs."""
    controls = avalonia_blob(
        {
            "/Assets/Fonts/RBNo3.1-Book.otf": b"OTF",
            "/Assets/Icons/a.svg": b"<svg/>",
            "/Assets/Other/skip.txt": b"no",
        }
    )
    main = avalonia_blob({"/Assets/Icons/icon-general-home.svg": b"<svg id='home'/>"})
    images = avalonia_blob(
        {
            "/Images/Wallpapers/dark-01.png": b"PNG1",
            "/Images/Thumbnails/dark-01.png": b"PNG2",
            "/Logos/logo.png": b"PNG3",
        }
    )
    inter = avalonia_blob({"/Assets/Inter-Regular.ttf": b"TTF"})
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as bundle:
        bundle.writestr("lib/app/NGENUITY.Controls.dll", fake_dotnet_dll([controls], align=False))
        bundle.writestr("lib/app/NGENUITY.dll", fake_dotnet_dll([b"strings", main], align=False))
        bundle.writestr("lib/app/NGENUITY.Assets.dll", fake_dotnet_dll([images], align=True))
        bundle.writestr("lib/app/Avalonia.Fonts.Inter.dll", fake_dotnet_dll([inter], align=True))
    return b"MZ-stub" + buffer.getvalue()  # zip after a prefix, like Velopack


class AvaloniaResourcesTest(unittest.TestCase):
    def test_index_parsing(self):
        blob = avalonia_blob({"/Assets/Fonts/A.otf": b"font", "/Assets/Icons/b.svg": b"<svg/>"})
        entries = assets._avalonia_entries(blob, 0, len(blob))
        self.assertEqual(
            [(p, blob[s : s + n]) for p, s, n in entries],
            [("/Assets/Fonts/A.otf", b"font"), ("/Assets/Icons/b.svg", b"<svg/>")],
        )

    def test_rejects_other_resources(self):
        self.assertIsNone(assets._avalonia_entries(b"\xce\xca\xef\xbe" + bytes(40), 0, 44))

    def test_finds_package_with_and_without_alignment(self):
        package = avalonia_blob({"/Assets/Icons/x.svg": b"<svg/>"})
        for align in (True, False):
            with self.subTest(align=align):
                dll = fake_dotnet_dll([b"\x01\x02\x03", package], align)
                found = [assets._avalonia_entries(dll, start, length) for start, length in assets._resource_blobs(dll)]
                self.assertIn([("/Assets/Icons/x.svg", dll.index(b"<svg/>"), 6)], found)

    def test_import_from_velopack_bundle(self):
        with tempfile.TemporaryDirectory() as tmp:
            installer = Path(tmp) / "HyperX_NGENUITY_Installer.exe"
            installer.write_bytes(fake_ngenuity3_installer())
            target = Path(tmp) / "assets"
            count = assets.import_assets(installer, target)
            ng3 = target / "ng3"
            self.assertEqual(count, 7)
            self.assertEqual((ng3 / "Fonts/RBNo3.1-Book.otf").read_bytes(), b"OTF")
            self.assertEqual((ng3 / "Icons/icon-general-home.svg").read_bytes(), b"<svg id='home'/>")
            self.assertEqual((ng3 / "Wallpapers/dark-01.png").read_bytes(), b"PNG1")
            self.assertEqual((ng3 / "Thumbnails/dark-01.png").read_bytes(), b"PNG2")
            self.assertTrue((ng3 / "Inter/Inter-Regular.ttf").is_file())
            self.assertFalse((ng3 / "Other").exists())


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


class DownloadTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        environment = mock.patch.dict(os.environ, {"XDG_CACHE_HOME": f"{self.tmp.name}/cache"})
        environment.start()
        self.addCleanup(environment.stop)
        self.payload = fake_ngenuity3_installer()
        self.installer = assets.OfficialInstaller(
            "3.2.0",
            "https://example.invalid/installer.exe",
            len(self.payload),
            hashlib.sha256(self.payload).hexdigest(),
        )

    def test_download_checks_the_pinned_file_and_imports_it(self):
        seen = []
        target = Path(self.tmp.name) / "assets"
        count = assets.download_and_import(
            target,
            progress=lambda done, total: seen.append((done, total)),
            installers=(self.installer,),
            urlopen=lambda request: FakeResponse(self.payload),
        )
        self.assertEqual(count, 7)
        self.assertEqual(seen[-1], (len(self.payload), len(self.payload)))
        self.assertTrue((target / "ng3/Fonts/RBNo3.1-Book.otf").is_file())
        # The installer is deleted afterwards.
        self.assertEqual(list((Path(self.tmp.name) / "cache/ngenuity-for-linux").iterdir()), [])

    def test_a_different_file_is_refused(self):
        changed = assets.OfficialInstaller("3.2.0", self.installer.url, self.installer.size, "0" * 64)
        with self.assertRaises(assets.DownloadError) as caught:
            assets.download_and_import(
                Path(self.tmp.name) / "assets", installers=(changed,), urlopen=lambda r: FakeResponse(self.payload)
            )
        self.assertEqual(caught.exception.key, "errors.downloadChanged")
        self.assertFalse((Path(self.tmp.name) / "assets/ng3").exists())

    def test_network_errors_are_reported(self):
        def broken(request):
            raise OSError("connection reset")

        with self.assertRaises(assets.DownloadError) as caught:
            assets.download_and_import(Path(self.tmp.name) / "assets", installers=(self.installer,), urlopen=broken)
        self.assertEqual(caught.exception.key, "errors.downloadFailed")

    def test_a_full_disk_is_reported_and_the_download_is_removed(self):
        full = OSError(28, "No space left on device")
        with (
            mock.patch.object(assets, "import_assets", side_effect=full),
            self.assertRaises(assets.DownloadError) as caught,
        ):
            assets.download_and_import(
                Path(self.tmp.name) / "assets",
                installers=(self.installer,),
                urlopen=lambda request: FakeResponse(self.payload),
            )
        self.assertEqual(caught.exception.key, "errors.importFailed")
        self.assertIn("No space left on device", caught.exception.localized("en"))
        self.assertEqual(list((Path(self.tmp.name) / "cache/ngenuity-for-linux").iterdir()), [])

    def test_the_hyperx_chain_is_completed_with_the_bundled_intermediate(self):
        context = assets._tls_context()
        subjects = [dict(x[0] for x in cert["subject"]).get("commonName") for cert in context.get_ca_certs()]
        self.assertIn("DigiCert Global G2 TLS RSA SHA256 2020 CA1", subjects)
        self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(context.check_hostname)

    def test_official_installers_are_pinned(self):
        for installer in assets.OFFICIAL_INSTALLERS:
            self.assertTrue(installer.url.startswith("https://files.hyperx.com/"))
            self.assertRegex(installer.sha256, r"^[0-9a-f]{64}$")

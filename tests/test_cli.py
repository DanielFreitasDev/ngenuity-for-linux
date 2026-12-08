"""Command line: options, the udev rules and the applications menu entry."""

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from ngenuity_for_linux import DESKTOP_ID, __version__, cli


class ParserTest(unittest.TestCase):
    def test_defaults_start_the_program(self):
        args = cli.build_parser().parse_args([])
        self.assertIsNone(args.command)
        self.assertEqual(args.port, 8765)
        self.assertEqual(args.host, "127.0.0.1")
        self.assertFalse(args.demo)

    def test_options_before_a_command(self):
        args = cli.build_parser().parse_args(["--debug", "import-assets", "a.exe", "b.exe"])
        self.assertEqual(args.command, "import-assets")
        self.assertEqual([p.name for p in args.installers], ["a.exe", "b.exe"])

    def test_version(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            cli.build_parser().parse_args(["--version"])
        self.assertIn(__version__, out.getvalue())


class UdevRulesTest(unittest.TestCase):
    def test_print_shows_both_keyboard_ids(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as stopped:
            cli.main(["install-udev-rules", "--print"])
        self.assertEqual(stopped.exception.code, 0)
        rules = out.getvalue()
        self.assertIn('ATTRS{idVendor}=="03f0", ATTRS{idProduct}=="0591"', rules)
        self.assertIn('ATTRS{idVendor}=="0951", ATTRS{idProduct}=="16e5"', rules)
        self.assertEqual(rules.count('TAG+="uaccess"'), 4)


class DesktopEntryTest(unittest.TestCase):
    def test_install_and_remove(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"XDG_DATA_HOME": tmp}):
            entry = Path(tmp) / "applications" / f"{DESKTOP_ID}.desktop"
            icon = Path(tmp) / "icons/hicolor/scalable/apps" / f"{DESKTOP_ID}.svg"
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as stopped:
                cli.main(["install-desktop-entry"])
            self.assertEqual(stopped.exception.code, 0)
            text = entry.read_text()
            self.assertIn("Name=NGENUITY for Linux", text)
            self.assertRegex(text, r"(?m)^Exec=\S")
            self.assertIn("<svg", icon.read_text())
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                cli.main(["install-desktop-entry", "--remove"])
            self.assertFalse(entry.exists())
            self.assertFalse(icon.exists())


class ImportAssetsTest(unittest.TestCase):
    def test_missing_installer_is_an_error(self):
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(SystemExit) as stopped:
            cli.main(["import-assets", "/nonexistent/HyperX_NGENUITY_Installer.exe"])
        self.assertEqual(stopped.exception.code, 1)


if __name__ == "__main__":
    unittest.main()

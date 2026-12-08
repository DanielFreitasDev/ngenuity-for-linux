"""Command line: ``ngenuity-for-linux [options] [command]``.

Without a command it starts the program (the local server) and opens the
interface in the browser. Starting it again while it runs just opens a new
window of the running program.
"""

from __future__ import annotations

import argparse
import errno
import json
import logging
import os
import shutil
import signal
import subprocess
import sys
import threading
import urllib.request
import webbrowser
import zipfile
from importlib.resources import files
from pathlib import Path

from . import APP_ID, APP_NAME, DESKTOP_ID, __version__
from .storage import Storage

log = logging.getLogger("ngenuity_for_linux")

DEFAULT_PORT = 8765
UDEV_RULES_NAME = "70-ngenuity-for-linux.rules"
UDEV_RULES_TARGET = Path("/etc/udev/rules.d") / UDEV_RULES_NAME
# No proxy for our own loopback server, whatever the environment says.
_LOCAL = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=APP_ID,
        description=f"{APP_NAME}: lighting effects, key remapping and macros for the HyperX Alloy Origins keyboard.",
        epilog="Without a command, starts the program and opens it in the browser.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--port", type=int, default=DEFAULT_PORT, help=f"local port of the interface (default: {DEFAULT_PORT})"
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="address to listen on (default: 127.0.0.1; use 0.0.0.0 only inside a container)",
    )
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser; print the sign-in link")
    parser.add_argument(
        "--demo", action="store_true", help="open the interface without the keyboard (nothing is sent to USB)"
    )
    parser.add_argument("--debug", action="store_true", help="show detailed log messages")

    commands = parser.add_subparsers(dest="command", metavar="COMMAND")
    importer = commands.add_parser(
        "import-assets",
        help="import the original look (fonts, icons, wallpapers, keyboard photo) from an NGENUITY installer",
        description=(
            "Imports fonts, icons, wallpapers and the keyboard photo from the official HyperX NGENUITY installers "
            "(2.39 and/or 3.x, the .exe files) into your data folder. The files stay on your computer."
        ),
    )
    importer.add_argument("installers", nargs="*", type=Path, metavar="INSTALLER", help="path to an installer .exe")
    importer.add_argument(
        "--download",
        action="store_true",
        help="download the official installers from the HyperX website (about 940 MB, deleted afterwards)",
    )
    udev = commands.add_parser(
        "install-udev-rules",
        help="give your user access to the keyboard without root (asks for your password once)",
    )
    udev.add_argument("--print", action="store_true", dest="print_only", help="only print the rules")
    desktop = commands.add_parser("install-desktop-entry", help=f"add {APP_NAME} to your applications menu")
    desktop.add_argument("--remove", action="store_true", help="remove the menu entry instead")
    return parser


def main(argv: list[str] | None = None) -> None:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    command = {
        "import-assets": import_assets,
        "install-udev-rules": install_udev_rules,
        "install-desktop-entry": install_desktop_entry,
    }.get(args.command, run)
    sys.exit(command(args))


# ----------------------------------------------------------------------- run


def run(args: argparse.Namespace) -> int:
    # Imported here so the other commands do not load the whole program.
    from .server import SignInCodes, serve, sign_in_url
    from .service import Service

    storage = Storage()
    token = storage.session_token()
    service = Service(storage, demo=args.demo)
    codes = SignInCodes()
    stopping = threading.Event()
    server = None

    def shutdown(*_):
        if not stopping.is_set():
            stopping.set()
            threading.Thread(target=server.shutdown, daemon=True).start()

    try:
        server = serve(service, args.host, args.port, token, codes, on_quit=shutdown)
    except OSError as exc:
        if exc.errno != errno.EADDRINUSE:
            raise
        return _open_running_instance(args, token)

    service.start()
    log.info("%s %s is running at http://127.0.0.1:%s/ (Ctrl+C to quit)", APP_NAME, __version__, args.port)
    _show(sign_in_url(args.port, codes.mint()), args.no_browser)
    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)
    try:
        server.serve_forever()
    finally:
        server.server_close()
        service.stop()
        log.info("%s stopped", APP_NAME)
    return 0


def listener_uid(port: int, proc_net: Path = Path("/proc/net")) -> int | None:
    """User id that owns the socket listening on the loopback (or any) address at ``port``."""
    loopback = {"0100007F", "00000000", "00000000000000000000000001000000", "00000000000000000000000000000000"}
    for table in ("tcp", "tcp6"):
        try:
            lines = (proc_net / table).read_text().splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            fields = line.split()
            address, _, port_hex = fields[1].partition(":")
            if fields[3] == "0A" and int(port_hex, 16) == port and address in loopback:  # 0A = LISTEN
                return int(fields[7])
    return None


def _open_running_instance(args: argparse.Namespace, token: str) -> int:
    """The port is taken: if it is this program, open a new window of it.

    The token is sent only to a server run by this same user: another user could
    otherwise listen on the port first and collect it.
    """
    from .server import AUTH_SCHEME, sign_in_url

    if listener_uid(args.port) != os.getuid():
        log.error("port %s is in use by another program; choose another one with --port", args.port)
        return 1
    base = f"http://127.0.0.1:{args.port}"
    try:
        with _LOCAL.open(f"{base}/healthz", timeout=3) as response:
            running = json.load(response).get("app") == APP_ID
    except (OSError, ValueError):
        running = False
    if not running:
        log.error("port %s is in use by another program; choose another one with --port", args.port)
        return 1
    request = urllib.request.Request(
        f"{base}/api/sign-in-codes",
        data=b"{}",
        method="POST",
        headers={"Content-Type": "application/json", "Authorization": f"{AUTH_SCHEME} {token}"},
    )
    try:
        with _LOCAL.open(request, timeout=3) as response:
            code = json.load(response)["code"]
    except (OSError, ValueError, KeyError):
        log.error(
            "%s on port %s did not accept this user's session; was it started with another HOME?", APP_NAME, args.port
        )
        return 1
    log.info("%s is already running; opening a new window", APP_NAME)
    _show(sign_in_url(args.port, code), args.no_browser)
    return 0


def _show(url: str, no_browser: bool) -> None:
    """Opens the one-time sign-in link, or prints it when there is no browser to open."""
    if no_browser or not webbrowser.open(url):
        print(f"Open this link to use {APP_NAME} (single use, valid for 10 minutes):\n  {url}", flush=True)


# ------------------------------------------------------------- import-assets


def import_assets(args: argparse.Namespace) -> int:
    from .assets import DOWNLOAD_SIZE, DownloadError, assets_dir, download_and_import
    from .assets import import_assets as run_import

    if args.download:
        print(f"Downloading the official NGENUITY installers ({DOWNLOAD_SIZE / 1e6:.0f} MB) from the HyperX website...")

        interactive = sys.stdout.isatty()
        shown = -1

        def show(done: int, total: int) -> None:
            nonlocal shown
            line = f"  {done / total:6.1%}  {done / 1e6:5.0f} of {total / 1e6:.0f} MB"
            if interactive:
                print(f"\r{line}", end="", flush=True)
            elif done * 10 // total > shown:  # in a log, one line every 10 %
                shown = done * 10 // total
                print(line, flush=True)

        try:
            count = download_and_import(progress=show)
        except DownloadError as exc:
            if interactive:
                print()  # ends the progress line
            log.error("%s", exc)
            return 1
        if interactive:
            print()
        print(f"{count} files imported into {assets_dir()}. Restart {APP_NAME} (or reload the page) to use them.")
        return 0
    if not args.installers:
        log.error("give the installer files, or --download to get them from the HyperX website")
        return 2
    for installer in args.installers:
        if not installer.is_file():
            log.error("file not found: %s", installer)
            return 1
    for installer in args.installers:
        try:
            count = run_import(installer)
        except (OSError, ValueError, zipfile.BadZipFile) as exc:
            log.error("could not import %s: %s", installer, exc)
            return 1
        print(f"{installer.name}: {count} files copied to {assets_dir()}")
    print(f"Restart {APP_NAME} (or reload the page) to use them.")
    return 0


# -------------------------------------------------------- install-udev-rules


def _data(name: str) -> str:
    return files(__package__).joinpath("data", name).read_text(encoding="utf-8")


def install_udev_rules(args: argparse.Namespace) -> int:
    rules = _data(UDEV_RULES_NAME)
    if args.print_only:
        print(rules, end="")
        return 0
    script = (
        'cat > "$1" && chmod 644 "$1" && udevadm control --reload-rules '
        "&& udevadm trigger --subsystem-match=hidraw --subsystem-match=usb"
    )
    if os.geteuid() == 0:
        command = ["/bin/sh", "-c", script, "sh", str(UDEV_RULES_TARGET)]
    elif shutil.which("pkexec"):
        command = ["pkexec", "/bin/sh", "-c", script, "sh", str(UDEV_RULES_TARGET)]
    else:
        print(
            "Run these commands to install the rules (pkexec is not available):\n"
            f"  {APP_ID} install-udev-rules --print | sudo tee {UDEV_RULES_TARGET}\n"
            "  sudo udevadm control --reload-rules && sudo udevadm trigger"
        )
        return 1
    result = subprocess.run(command, input=rules, text=True, check=False)
    if result.returncode != 0:
        log.error("the rules were not installed (exit code %s)", result.returncode)
        return 1
    print(f"Installed {UDEV_RULES_TARGET}. If the keyboard is still not accessible, unplug it and plug it back in.")
    return 0


# ----------------------------------------------------- install-desktop-entry


def _desktop_quote(argument: str) -> str:
    """Quotes one argument of a desktop entry's Exec key (Desktop Entry Specification).

    Arguments with reserved characters (a space, for instance) go between double quotes, with
    " ` $ and \\ escaped; then, as for any string value, every backslash is doubled.
    """
    argument = argument.replace("%", "%%")
    if not any(c in argument for c in " \t\n\"'\\><~|&;$*?#()`"):
        return argument
    quoted = '"' + "".join("\\" + c if c in '"`$\\' else c for c in argument) + '"'
    return quoted.replace("\\", "\\\\")


def _exec_line() -> str:
    """How the menu entry starts this same installation of the program."""
    launcher = shutil.which(APP_ID)
    if launcher:
        return _desktop_quote(launcher)
    archive = Path(sys.argv[0]).resolve()
    if archive.suffix == ".pyz":
        return f"{_desktop_quote(sys.executable)} {_desktop_quote(str(archive))}"
    return f"{_desktop_quote(sys.executable)} -m ngenuity_for_linux"


def install_desktop_entry(args: argparse.Namespace) -> int:
    data_home = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    entry = data_home / "applications" / f"{DESKTOP_ID}.desktop"
    icon = data_home / "icons/hicolor/scalable/apps" / f"{DESKTOP_ID}.svg"
    if args.remove:
        for path in (entry, icon):
            path.unlink(missing_ok=True)
        print(f"Removed {APP_NAME} from the applications menu.")
        return 0
    text = _data(f"{DESKTOP_ID}.desktop").replace(f"Exec={APP_ID}", f"Exec={_exec_line()}")
    entry.parent.mkdir(parents=True, exist_ok=True)
    icon.parent.mkdir(parents=True, exist_ok=True)
    entry.write_text(text, encoding="utf-8")
    icon.write_text(_data(f"{DESKTOP_ID}.svg"), encoding="utf-8")
    if shutil.which("update-desktop-database"):
        subprocess.run(["update-desktop-database", str(entry.parent)], check=False, capture_output=True)
    print(f"{APP_NAME} is now in your applications menu ({entry}).")
    return 0

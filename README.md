<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="docs/images/banner-light.svg">
    <img src="docs/images/banner-dark.svg" alt="NGENUITY for Linux: lighting effects, key remapping and macros for the HyperX Alloy Origins keyboard" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/DanielFreitasDev/ngenuity-for-linux/actions/workflows/ci.yml"><img src="https://github.com/DanielFreitasDev/ngenuity-for-linux/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/latest"><img src="https://img.shields.io/github/v/release/DanielFreitasDev/ngenuity-for-linux?color=8a5cf6" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/Linux-any%20distro-0a84ff?logo=linux&logoColor=white" alt="Linux">
  <img src="https://img.shields.io/badge/Python-3.11%20→%203.14-3776ab?logo=python&logoColor=white" alt="Python 3.11 to 3.14">
  <img src="https://img.shields.io/badge/dependencies-none-30d158" alt="No runtime dependencies">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPL--3.0-ff9f0a" alt="GPL-3.0 license"></a>
</p>

<p align="center">
  <b>English</b> · <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

**NGENUITY for Linux** is an open-source alternative to HyperX NGENUITY for Linux. It brings the
lighting effects, onboard profiles, key remapping and macros of the **HyperX Alloy Origins**
keyboard to Linux, with an interface modeled on NGENUITY 3.x. No Windows, no virtual machine, no
root, and nothing to install besides Python.

> [!NOTE]
> This is an unofficial project, not affiliated with, endorsed by or sponsored by HP Inc. or
> HyperX. HyperX, NGENUITY and Alloy Origins are trademarks of HP Inc. The keyboard protocol was
> studied for interoperability. No HyperX file is distributed with this project: the screenshots
> show the original look, which the program downloads from the HyperX website when you ask it to.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: light)" srcset="docs/images/lights-light.webp">
    <img src="docs/images/lights-dark.webp" alt="The Lights tab: the keyboard shows a live rainbow wave and the presets are listed below" width="100%">
  </picture>
</p>

## Features

- 🌈 **Lighting in layers.** All 18 NGENUITY effects, among them wave, breathing, color cycle,
  swipe, confetti, explosion and blaze. Stack them, pick the keys each one lights, set speed,
  colors, direction and opacity.
- 💾 **Onboard memory.** Save a preset to one of the keyboard's 3 profiles (animations of up to
  110 frames, a key-press effect, remaps, macros and Game Mode). They keep working without the
  program and on other computers: <kbd>Fn</kbd> + <kbd>1</kbd> / <kbd>2</kbd> / <kbd>3</kbd>.
- ⌨️ **Key remapping.** Any key can become another key, a mouse button, a media key, a
  shortcut, a macro, or nothing at all.
- 🎬 **Macros.** Record keys, mouse buttons and the wheel, with the timing you played them;
  play them once, repeat them, or repeat while the key is held.
- 🚀 **Launcher.** A key opens a file, a folder, a website or runs a command.
- 🎮 **Game Mode and Game Link.** Block Alt+Tab, Alt+F4, Shift+Tab and Ctrl+Esc, and switch
  presets automatically when a game starts (Proton games included).
- 🖥️ **Screen mirror and video capture.** The keyboard follows the colors of your screen, live
  or from a recorded clip.
- 🧱 **Falling Blocks, made for this keyboard.** An effect of its own: pieces of four keys fall
  down the main block and the numeric keypad at once, full rows flash and clear, and the
  navigation keys show the next piece. It follows where the keys really are, and loops seamlessly
  in a profile.
- 🎨 **The original look in one click.** The realistic keyboard photo, fonts, icons and wallpapers
  of NGENUITY, downloaded from the official installers on the HyperX website.
- 🌍 **English, Português (Brasil) and Español.** It follows the language of your desktop, and
  you can choose another one in Settings.
- 🔒 **Safe by design.** The interface runs on `127.0.0.1` only, behind a session token that other
  users of the computer cannot read.
- 🐧 **Light.** Python standard library only, no daemon, no root: a udev rule gives your user
  access to the keyboard.

<p align="center">
  <img src="docs/images/live-preview.webp" alt="Animation: the rainbow wave moving across the keyboard preview" width="88%">
</p>

<p align="center">
  <img src="docs/images/falling-blocks.webp" alt="Animation: Falling Blocks, pieces of four keys falling down the main block and the numeric keypad, full rows flashing and clearing" width="88%">
  <br><sub><b>Falling Blocks</b>, an effect made for this keyboard: one round, as a profile loops it.</sub>
</p>

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/images/editor-dark.webp" alt="Preset editor with the effect library open"><br><sub><b>Effect library</b>: add effects as layers of a preset.</sub></td>
    <td width="50%"><img src="docs/images/keys-dark.webp" alt="Keys tab: Caps Lock remapped to Ctrl"><br><sub><b>Key remapping</b>: choose a key, then what it does.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/macros-dark.webp" alt="Macro editor with recorded steps"><br><sub><b>Macros</b>: record, edit and assign them.</sub></td>
    <td><img src="docs/images/memory-dark.webp" alt="Onboard memory with three profiles"><br><sub><b>Onboard memory</b>: three profiles that work without the PC.</sub></td>
  </tr>
  <tr>
    <td><img src="docs/images/settings-dark.webp" alt="Settings window with the language list open"><br><sub><b>Settings</b>: theme, language, about and quit.</sub></td>
    <td><img src="docs/images/home-dark.webp" alt="Home page with the keyboard card"><br><sub><b>Home</b>: the keyboard, its status and shortcuts.</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/phone-home.webp" alt="Home page on a phone" width="24%">
  &nbsp;
  <img src="docs/images/phone-lights.webp" alt="Lights tab on a phone" width="24%">
  <br><sub>The interface also adapts to small screens, down to 320 px wide.</sub>
</p>

## Supported keyboards

| Keyboard                        | USB ID      | Status                                                     |
| ------------------------------- | ----------- | ---------------------------------------------------------- |
| HyperX Alloy Origins (HP)       | `03f0:0591` | ✅ Tested on firmware 21.21                                |
| HyperX Alloy Origins (Kingston) | `0951:16e5` | ✅ Same protocol and code path; not tested on hardware yet |

The physical layout is detected from the keyboard: ANSI (US), ISO (UK), ABNT2 (Brazil) and JIS
(Japan). Other HyperX devices are not supported yet; see
[Adding a device](CONTRIBUTING.md#adding-a-device) if you want to help.

## Installation

Pick the package for your distribution from the
[latest release](https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/latest). The
system packages install the udev rule and the menu entry for you.

<details open>
<summary><b>Ubuntu, Debian, Linux Mint, Pop!_OS</b></summary>

Ubuntu 24.04, Debian 12, Linux Mint 22, Pop!_OS 24.04 or newer (the program needs Python 3.11). On
Ubuntu 22.04 or Linux Mint 21, use uv, as shown under _Any distribution_ below: it brings its own
Python.

```bash
wget https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity-for-linux_1.1.0-1_all.deb
sudo apt install ./ngenuity-for-linux_1.1.0-1_all.deb
```

</details>

<details>
<summary><b>Fedora, Nobara, openSUSE Tumbleweed</b></summary>

```bash
sudo dnf install https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity-for-linux-1.1.0-1.noarch.rpm                             # Fedora, Nobara
sudo zypper install --allow-unsigned-rpm https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity-for-linux-1.1.0-1.noarch.rpm   # openSUSE
```

</details>

<details>
<summary><b>Arch Linux, Manjaro, EndeavourOS, CachyOS</b></summary>

```bash
wget https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity-for-linux-1.1.0-1-any.pkg.tar.zst
sudo pacman -U ngenuity-for-linux-1.1.0-1-any.pkg.tar.zst
```

</details>

<details>
<summary><b>Any distribution, with pipx or uv</b></summary>

```bash
pipx install https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity_for_linux-1.1.0-py3-none-any.whl
# or with uv, which also works where the system Python is older than 3.11 (it fetches Python 3.12):
uv tool install --python 3.12 https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity_for_linux-1.1.0-py3-none-any.whl

ngenuity-for-linux install-udev-rules      # once: lets your user reach the keyboard (asks for your password)
ngenuity-for-linux install-desktop-entry   # adds NGENUITY for Linux to your applications menu
```

</details>

<details>
<summary><b>A single file, without installing</b></summary>

```bash
wget https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/download/v1.1.0/ngenuity-for-linux-1.1.0.pyz
python3 ngenuity-for-linux-1.1.0.pyz install-udev-rules   # once
python3 ngenuity-for-linux-1.1.0.pyz
```

</details>

<details>
<summary><b>Docker or Podman (advanced)</b></summary>

The image is published as a GitHub package. Give it the keyboard's device nodes and publish the
port on the loopback interface only:

```bash
KEYBOARD=$(for node in /sys/class/hidraw/hidraw*; do
  grep -qiE 'HID_ID=0003:0000(03F0:00000591|0951:000016E5)' "$node/device/uevent" && echo "--device /dev/${node##*/}"
done)
docker run -d --name ngenuity-for-linux --restart unless-stopped $KEYBOARD --device /dev/bus/usb \
  -p 127.0.0.1:8765:8765 -v ngenuity-for-linux:/config -v ngenuity-for-linux-assets:/data -e LANG="$LANG" \
  ghcr.io/danielfreitasdev/ngenuity-for-linux:latest
docker logs ngenuity-for-linux   # shows the one-time link to open the interface
```

The launcher keys and Game Link need the host system, so they do not work from a container.
</details>

After installing, unplug the keyboard and plug it back in once, then open **NGENUITY for Linux**
from your applications menu (or run `ngenuity-for-linux`). Your browser opens the interface.

## Using it

- **Live mode (PC)** is selected in the pill at the top of the Lights tab: the program draws the
  effects about 30 times per second while it runs. When it closes, the keyboard goes back to an
  onboard profile.
- **Profiles 1, 2 and 3** run from the keyboard's memory. Save a preset to one of them in
  _Settings › Memory_, and it works without the program.
- To quit the program, open **Settings** at the bottom of the sidebar and choose **Quit**.
  Opening it again from the menu while it runs just opens a new window.

### The original NGENUITY look

Out of the box, the interface draws its own keyboard and uses its own icons and your system font.
The first time you open it, the home page offers **Get the original NGENUITY look** (also in
_Settings › Visual assets_): one click downloads the official NGENUITY installers from the HyperX
website, about 940 MB, and imports the photo of the Alloy Origins, the RBNo3.1 and Inter fonts, the
icons and the wallpapers. Both installers are checked against their SHA-256 and deleted afterwards.

<table>
  <tr>
    <td width="50%"><img src="docs/images/lights-dark-fresh.webp" alt="The Lights tab right after installing, with the drawn keyboard"><br><sub><b>Fresh install</b>: drawn keyboard and own icons.</sub></td>
    <td width="50%"><img src="docs/images/lights-dark.webp" alt="The Lights tab with the original look: the photo of the keyboard lit from below"><br><sub><b>Original look</b>: one click away.</sub></td>
  </tr>
</table>

From a terminal, the same download is `ngenuity-for-linux import-assets --download`, and
`ngenuity-for-linux import-assets FILE.exe` imports installers you already have. Nothing from the
installers runs: they are read as data. The files are HP's and stay on your computer, in
`~/.local/share/ngenuity-for-linux/assets`.

## How it works

```mermaid
flowchart LR
  browser["Your browser<br/>web interface"] -- "HTTP + live events<br/>127.0.0.1 only" --> server["Local server<br/>session token"]
  server --> engine["Effects engine<br/>~30 frames/s"]
  server --> store[("Presets, macros<br/>~/.config/ngenuity-for-linux")]
  engine --> usb["USB HID<br/>hidraw or usbfs"]
  server --> usb
  usb --> keyboard["HyperX Alloy Origins"]
  keyboard -- "key presses, brightness,<br/>Game Mode" --> server
```

- **Protocol.** The keyboard's USB protocol, its key layouts and the behavior of each effect were
  studied in NGENUITY 2.39 and reimplemented in Python. The details are in
  [docs/PROTOCOL.md](docs/PROTOCOL.md).
- **Two modes.** In live mode the program sends a frame of 144 colors to the keyboard about 30
  times per second. To save a profile, it renders up to 110 frames (5.5 s at 20 frames per
  second) and writes them to the keyboard's memory with the key matrix, macros and settings.
- **Interface.** Plain HTML, CSS and JavaScript modules, without a framework or build step,
  served by the program itself.

## Security

The program listens only on `127.0.0.1`. Its API can configure keys that run programs, so every
request needs a session token stored in your configuration folder, readable only by you. The
browser gets it through a one-time link and keeps it per origin; the server refuses other hosts
and cross-site requests, and never uses cookies. Imported presets show the programs their keys
would open before you keep them. Read [SECURITY.md](SECURITY.md) for the details and for how to
report a vulnerability.

## Command line

| Command                                       | What it does                                                                        |
| --------------------------------------------- | ----------------------------------------------------------------------------------- |
| `ngenuity-for-linux`                          | Starts the program and opens the interface (or opens a new window of a running one) |
| `ngenuity-for-linux --demo`                   | Opens the interface without the keyboard; nothing is sent to USB                    |
| `ngenuity-for-linux --no-browser`             | Does not open the browser; prints the one-time link instead                         |
| `ngenuity-for-linux --port 9000`              | Uses another local port (8765 by default)                                           |
| `ngenuity-for-linux install-udev-rules`       | Lets your user access the keyboard (`--print` only shows the rules)                 |
| `ngenuity-for-linux install-desktop-entry`    | Adds the program to the applications menu (`--remove` takes it out)                 |
| `ngenuity-for-linux import-assets --download` | Downloads the original look from the HyperX website (or give installer files)       |

Your presets live in `~/.config/ngenuity-for-linux/` and the imported assets in
`~/.local/share/ngenuity-for-linux/` (both follow `XDG_CONFIG_HOME` and `XDG_DATA_HOME`).

## Troubleshooting

<details>
<summary><b>"No permission to access /dev/hidrawN"</b></summary>

Install the udev rule (`ngenuity-for-linux install-udev-rules`, already done by the system
packages), then unplug the keyboard and plug it back in.
</details>

<details>
<summary><b>The keyboard is not found</b></summary>

Check that it is listed by `lsusb` as `03f0:0591` or `0951:16e5`. Close other programs that
control keyboard lighting, such as OpenRGB: two programs cannot drive the keyboard at the same
time.
</details>

<details>
<summary><b>"This window is not signed in"</b></summary>

For your security, only windows opened by the program itself can use it. Open it from the
applications menu (or run `ngenuity-for-linux`) and a signed-in window opens.
</details>

<details>
<summary><b>Does it work on Wayland?</b></summary>

Yes. Everything runs in the browser, and the screen mirror uses the screen-sharing dialog of your
desktop.
</details>

## Development

```bash
git clone https://github.com/DanielFreitasDev/ngenuity-for-linux.git
cd ngenuity-for-linux
make demo      # the interface without the keyboard
make test      # Python tests (unittest)
npm ci && npx playwright install --with-deps && make e2e   # browser tests
make help      # everything else: lint, format, packages, container…
```

[CONTRIBUTING.md](CONTRIBUTING.md) explains the project layout, the conventions and how to add
translations or devices.

## License

NGENUITY for Linux is free software, released under the
[GNU General Public License v3.0 or later](LICENSE). Some icon drawings are adapted from Feather
Icons (MIT); see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

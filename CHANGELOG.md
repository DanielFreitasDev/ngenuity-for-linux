# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- On the ABNT2 (Brazilian) layout, the key left of Z (`\|`) never lit: its color went to an LED
  slot with no key, between Esc and F1. It now uses its own LED.

## [1.1.0] - 2026-12-08

### Added

- Falling Blocks, an effect of NGENUITY for Linux made for this keyboard: pieces of four keys fall
  down the main block and the numeric keypad at once, land where a placement heuristic would put
  them, and full rows flash and clear; the navigation keys show the next piece and flash with
  every cleared row. Each round ends with the stack sliding out, so a profile loops it seamlessly,
  saved at one frame per step. The board follows the physical position of the keys on the four
  layouts.

## [1.0.1] - 2026-12-08

### Fixed

- Saving the Stacking effect to a keyboard profile stored only its first, red block. The profile
  now holds a whole round, the five blocks stacking and unstacking with their on-screen timing; to
  fit the keyboard's 110 frames, it is saved at a lower frame rate (12 frames per second at the
  default speed).

## [1.0.0] - 2026-12-08

First public release.

### Added

- Support for the HyperX Alloy Origins keyboard (`03f0:0591`, tested on firmware 21.21, and the
  Kingston `0951:16e5`), with the ANSI, ISO, ABNT2 and JIS layouts.
- The 18 lighting effects of NGENUITY in layers, live from the PC or saved to the keyboard's 3
  onboard profiles together with key remaps, macros and Game Mode.
- Key remapping (keys, mouse buttons, media keys, shortcuts, disable), macros, launcher keys,
  Game Mode and Game Link.
- Screen mirror and video capture effects.
- A web interface in the style of NGENUITY 3.x, in English, Brazilian Portuguese and Spanish,
  following the language of the desktop session, with light and dark themes.
- The original NGENUITY look in one click: the program downloads the official installers from the
  HyperX website, checks them against pinned SHA-256 values and imports the keyboard photo, fonts,
  icons and wallpapers.
- A session token, one-time sign-in links and cross-site protections for the local API.
- The `ngenuity-for-linux` command: start or reopen the program, get the original look
  (`import-assets --download`, or from installer files), install the udev rules and the menu entry.
- Packages for Debian/Ubuntu, Fedora/openSUSE and Arch Linux, a single-file `.pyz`, a wheel and a
  container image.

[Unreleased]: https://github.com/DanielFreitasDev/ngenuity-for-linux/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/DanielFreitasDev/ngenuity-for-linux/compare/v1.0.1...v1.1.0
[1.0.1]: https://github.com/DanielFreitasDev/ngenuity-for-linux/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/DanielFreitasDev/ngenuity-for-linux/releases/tag/v1.0.0

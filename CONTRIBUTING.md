# Contributing to NGENUITY for Linux

Thank you for helping! Bug reports, translations, support for new devices and code are all
welcome. By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Reporting a bug

Open an [issue](https://github.com/DanielFreitasDev/ngenuity-for-linux/issues/new/choose) with:

- what you did, what you expected and what happened;
- the output of `ngenuity-for-linux --version` and of the program started with `--debug`;
- your distribution, the keyboard's USB ID (`lsusb | grep -iE '03f0|0951'`) and its layout.

Security problems go through a private report instead: see [SECURITY.md](SECURITY.md).

## Development setup

You need Python 3.11 or newer. Node.js 20 or newer is used only by the development tools
(formatting, linting and the browser tests).

```bash
git clone https://github.com/DanielFreitasDev/ngenuity-for-linux.git
cd ngenuity-for-linux
npm ci                                   # Prettier, ESLint and Playwright
npx playwright install --with-deps       # browsers for the end-to-end tests
make demo                                # the interface without the keyboard
make run                                 # with the keyboard
```

`make help` lists every task. Before opening a pull request, run:

```bash
make lint      # Ruff, Prettier and ESLint (uses `uvx ruff` when Ruff is not installed)
make test      # Python tests
make e2e       # browser tests: Chromium, Firefox, WebKit and two phone profiles
```

The tests never touch the USB device: the protocol tests use a fake channel and the browser tests
run the program with `--demo`.

The images in `docs/images/` are generated. `node scripts/screenshots.mjs` takes the screenshots
from the demo mode; set `NGL_ASSETS=~/.local/share/ngenuity-for-linux/assets` to show the original
look (import it first, see the README), as the published images do;
`node scripts/screenshots.mjs falling-blocks` records only the Falling Blocks animation.
`python3 scripts/make_artwork.py` draws the banner and the social preview (needs Inkscape).

## Project layout

| Path                                         | What it holds                                                    |
| -------------------------------------------- | ---------------------------------------------------------------- |
| `src/ngenuity_for_linux/protocol.py`         | Packet layouts of the keyboard protocol (pure functions)         |
| `src/ngenuity_for_linux/transport.py`        | USB access through hidraw or usbfs, and the notification reader  |
| `src/ngenuity_for_linux/device.py`           | The command sequence of each keyboard operation                  |
| `src/ngenuity_for_linux/effects/`            | The lighting effects engine                                      |
| `src/ngenuity_for_linux/model.py`            | Presets, remaps and macros, with validation (the trust boundary) |
| `src/ngenuity_for_linux/service.py`          | Live mode, saving to profiles, notifications and Game Link       |
| `src/ngenuity_for_linux/server.py`           | Local HTTP server, API and live events, with the security checks |
| `src/ngenuity_for_linux/cli.py`              | The `ngenuity-for-linux` command                                 |
| `src/ngenuity_for_linux/i18n.py`, `locales/` | Translations shared by the server and the interface              |
| `src/ngenuity_for_linux/web/`                | The interface: HTML, CSS and JavaScript modules, no build step   |
| `tests/`, `e2e/`                             | Python tests and browser tests                                   |
| `packaging/`, `Containerfile`                | System packages, single-file app and container image             |
| `scripts/`                                   | Regenerate the screenshots and the artwork in `docs/images/`     |

More background: [docs/PROTOCOL.md](docs/PROTOCOL.md) for the keyboard protocol and
[AGENTS.md](AGENTS.md) for the conventions in short.

## Conventions

- **English everywhere**: code, comments, commit messages, issues and pull requests. The
  interface itself is translated (see below).
- **Style**: Ruff for Python and Prettier for JavaScript, CSS, JSON and Markdown (line length 120);
  ESLint checks the JavaScript. `make format` fixes most findings.
- **No runtime dependencies**: the program uses only the Python standard library and plain
  browser APIs. Please discuss in an issue before adding one.
- **Behavior of the keyboard**: packets must stay byte-for-byte compatible with what the keyboard
  expects; the protocol tests compare exact bytes.
- **Accessibility**: every control works with the keyboard, has a name for screen readers and keeps
  a WCAG 2.2 AA contrast; the browser tests run an axe scan.
- **Commits** follow [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) in the
  imperative mood: `fix(service): keep live mode alive after errors`. Explain _why_ in the body.
  Keep each commit to one logical change.

## Translations

The interface is available in English, Brazilian Portuguese and Spanish. Each language is one
file in `src/ngenuity_for_linux/locales/`, shared by the server (error messages, default names)
and the interface (`t("namespace.key")` in `web/i18n.js`).

- English (`en.json`) is the source text; every language must have exactly the same keys.
- Keep the `{placeholders}` of the English text. Plurals use the `_one` and `_other` suffixes.
- `make test` checks that the catalogs match; the browser tests fail on any missing translation.

To add a language, add its file and its code to `LANGUAGES` in `i18n.py` and `web/i18n.js`, its
name to `LANGUAGE_NAMES`, and its locale prefix to `language_of_locale()`.

## Adding a device

Only the HyperX Alloy Origins is supported today. Supporting another device starts with learning
its protocol:

1. Open an issue with the output of `lsusb -v -d VENDOR:PRODUCT` for the device.
2. Capture what NGENUITY sends to it, one action at a time, as described in
   [docs/USB_CAPTURE.md](docs/USB_CAPTURE.md).
3. Describe the commands in the issue, or in a pull request that adds a module next to
   `protocol.py` and `device.py` with tests built from the captured bytes.

## Releasing (maintainers)

1. Update the version in `src/ngenuity_for_linux/__init__.py`, the `<releases>` of the AppStream
   file in `src/ngenuity_for_linux/data/`, the download links of both READMEs and of the two project
   pages in `site/` (and their `softwareVersion`), and `CHANGELOG.md`.
2. Commit, then tag and push: `git tag -a v1.2.3 -m "v1.2.3" && git push origin v1.2.3`.
3. The release workflow builds the packages, the single-file app, the wheel and the container image,
   attests their provenance and publishes the GitHub release with the changelog section.

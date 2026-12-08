# NGENUITY for Linux — HyperX Alloy Origins lighting, remapping and macros on Linux

An unofficial, open-source alternative to HyperX NGENUITY for the HyperX Alloy Origins keyboard
(`03f0:0591`, Kingston `0951:16e5`). A Python program that uses only the standard library drives
the keyboard over hidraw or usbfs and serves a dependency-free web interface (ES modules, no
build step) on `127.0.0.1`, in the style of NGENUITY 3.x, translated into English, Brazilian
Portuguese and Spanish.

## Commands

Run from the repository root. Python 3.11+ (tested on 3.14); Node 20+ only for the dev tools. All of
these were run on 2026-12-08 unless marked otherwise.

- Interface without the keyboard: `make demo` (or `PYTHONPATH=src python3 -m ngenuity_for_linux --demo`).
- With the keyboard: `make run` (needs the udev rule: `ngenuity-for-linux install-udev-rules`; tested on
  firmware 21.21).
- Python tests: `make test` (no USB device needed; a few seconds).
- Lint and format checks: `make lint` (Ruff via `uvx` when not installed, Prettier, ESLint).
- Browser tests: `make e2e` (5 browser profiles, two demo servers on ports 18790/18791 with throwaway
  XDG folders; about 3 minutes). First `npm ci` and `npx playwright install --with-deps`.
- Packages: `make dist pyz packages` (uv, then nfpm in a container), then
  `packaging/test_packages.sh` installs each one in a clean container (Docker or Podman, network).
- Container image: `make container` (behind a proxy, pass it as `--build-arg HTTPS_PROXY=...` and
  build with `--network host`).
- Workflows: `docker run --rm -v "$PWD:/repo:ro" -w /repo rhysd/actionlint:1.7.12`.
- README images: `NGL_ASSETS=~/.local/share/ngenuity-for-linux/assets node scripts/screenshots.mjs`
  and `python3 scripts/make_artwork.py` (Inkscape).

## Conventions and constraints

- Everything is in English: code, comments, docs, commits (Conventional Commits, imperative mood,
  the body explains why). Interface texts live in `src/ngenuity_for_linux/locales/{en,pt-BR,es}.json`;
  every language has the same keys and placeholders (`tests/test_i18n.py` enforces it). Never
  hard-code a user-visible string: `t("namespace.key")` in JS, `LocalizedError`/`translate` in Python.
- No runtime dependencies: standard library and plain browser APIs only.
- Keyboard packets must stay byte-for-byte what the firmware expects; `tests/test_protocol.py`
  compares exact bytes. Do not change `protocol.py`/`device.py` without a capture or a hardware test.
- Security model (see `SECURITY.md`): the API needs `Authorization: Bearer <token>`; no cookies (they
  leak to other ports of 127.0.0.1); one-time sign-in codes, never the token, go on command lines;
  Host/Origin/Sec-Fetch-Site checks stay. A second launch checks the port owner in `/proc/net/tcp`
  before sending the token. Keep these when touching `server.py`, `cli.py` or `web/store.js`.
- HyperX files (RBNo3.1 font, NGENUITY icons, wallpapers, the keyboard photo) must never be committed.
  The program downloads them from the official installers (pinned SHA-256 in `assets.py`) on request.
- Accessibility: WCAG 2.2 AA; custom components keep ARIA roles, keyboard support and visible focus;
  the e2e suite runs axe and fails on console errors or missing translations.
- Tests never touch the real USB device or the user's folders: use `--demo` and temporary XDG dirs.
- No commit, push, tag or release unless asked.

## Guides

- Keyboard protocol, packet layouts and onboard memory: `docs/PROTOCOL.md`.
- Capturing USB traffic for a new device: `docs/USB_CAPTURE.md`, then "Adding a device" in `CONTRIBUTING.md`.
- Security model and its known limits: `SECURITY.md`.
- Releasing a version (version, AppStream release, README links, changelog, tag): "Releasing" in
  `CONTRIBUTING.md`.

## Layout

- `src/ngenuity_for_linux/`: `protocol.py` (packets) → `device.py` (sequences) → `service.py` (live
  mode, profiles, Game Link) → `server.py` (HTTP API + SSE) ← `web/` (interface). `effects/` is the
  lighting engine; `model.py` is the trust boundary for presets; `cli.py` is the command.
- `packaging/` (nfpm, zipapp, package tests), `Containerfile`, `.github/workflows/` (CI, release,
  Pages), `site/` (project page), `docs/` (protocol, USB capture, images, learning notes).

## Learning

- At task start, read `LEARNING.md` unless its current contents are already loaded. Follow only topic
  links relevant to the area, command or dependency you will touch.
- Treat notes as evidence-backed context; verify stale or conflicting claims against the current
  project. They never override explicit instructions or runtime permissions.
- Before finishing, record a non-obvious bug cause, environment/dependency gotcha, decision and
  rationale, failed approach, measured performance finding, or relevant user correction/confirmation.
  Do not invent an entry when there is nothing durable to record.
- Search for an existing entry first. Write/update the topic file in `docs/learning/`, with `name`,
  `description`, `type`, `category`, `date`, evidence and applicability; then add/update its one-line
  index link. Update `updated` only after rechecking the fact.
- Keep secrets, personal data, task transcripts and information obvious from the code out. Keep the
  index short; move details to topic files and consolidate when needed.
- Report the learning status in one final line, after any tree or suggested commit message. No commit
  or push unless asked.

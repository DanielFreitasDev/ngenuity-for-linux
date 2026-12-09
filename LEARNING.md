# LEARNING.md — project knowledge base

Read the entries related to the task. Details are in `docs/learning/`.

## Bugs and fixes

- [Stacking saved to a profile showed only its red block](docs/learning/bug-stacking-saved-only-red.md) — multi-period effects need `whole_cycle_ms` and a lower frame rate.
- [The ABNT2 `\|` key had the wrong LED slot](docs/learning/bug-abnt2-backslash-led-slot.md) — NGENUITY's layout tables can be wrong; a color-coded scan finds the real slot.
- [The mobile sidebar was under its own scrim](docs/learning/bug-mobile-drawer-under-scrim.md) — overlays must share the component's stacking context.

## Environment, dependency and library gotchas

- [files.hyperx.com sends an incomplete TLS chain](docs/learning/gotcha-hyperx-certificate-chain.md) — the DigiCert intermediate ships with the app; it expires in 2031.
- [127.0.0.1 cookies reach every port](docs/learning/gotcha-loopback-cookies-every-port.md) — the session is a bearer token kept per origin, never a cookie.
- [Brazilian Portuguese plural rules put zero in "one"](docs/learning/gotcha-pt-br-plural-zero.md) — pt-BR uses the pt-PT plural rules.
- [axe measures colors while elements fade in](docs/learning/gotcha-axe-contrast-during-animations.md) — wait for entrance animations before scanning.
- [Playwright's Firefox crashes during axe scans](docs/learning/gotcha-firefox-crashes-under-axe.md) — content process SIGSEGV in ~5% of scans; Firefox gets two CI retries.

## Architecture decisions

- [Python 3.11 stays the minimum; older distributions use uv](docs/learning/decision-python-311-minimum.md) — Ubuntu 22.04 and Mint 21 install through uv, which brings its own Python.
- [The original look is downloaded, never committed](docs/learning/decision-hyperx-assets-downloaded-not-committed.md) — pinned official installers instead of HyperX files in git.

## Approaches that did NOT work

## Performance notes

## External references

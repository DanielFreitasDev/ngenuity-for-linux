# Security policy

## Supported versions

Security fixes go to the latest release. Please update before reporting a problem.

| Version | Supported |
| ------- | --------- |
| 1.x     | ✅        |

## Reporting a vulnerability

Please **do not open a public issue**. Use
[private vulnerability reporting](https://github.com/DanielFreitasDev/ngenuity-for-linux/security/advisories/new)
instead: only the maintainer can read it. Describe what an attacker could do, the steps to
reproduce it, and the version you tested. You should get an answer within a week; once a fix is
released, the advisory is published with credit to you (unless you prefer otherwise).

## Security model

NGENUITY for Linux runs a small web server for its interface. Its API can change the keyboard and
configure keys that open programs on your computer, so it is protected even though it only
listens on the loopback interface:

- **Local only.** The server binds `127.0.0.1` by default. `--host` exists for containers, where
  the port must still be published on the host's loopback only (`-p 127.0.0.1:8765:8765`).
- **Session token.** Every API request needs `Authorization: Bearer <token>`. The token is created
  on first use in `~/.config/ngenuity-for-linux/session-token` (mode 0600, folder 0700): other users
  and their programs can reach the port, but cannot read the token.
- **No cookies.** Browsers send cookies for `127.0.0.1` to every port, including servers run by other
  users. The page keeps the token in `localStorage`, which is isolated per origin (port included).
- **One-time sign-in codes.** The browser is opened at `/?code=…` with a code that works once and
  expires after 10 minutes; the page exchanges it for the token. The token itself never appears on
  a command line, where other users could read it in the process list. A code can, for a moment.
- **Second launch.** Starting the program while it runs opens a new window through the running
  instance. Before sending it the token, the command checks in `/proc/net/tcp` that the process
  listening on the port belongs to the same user.
- **Malicious websites.** Requests whose `Host` is not a loopback name are refused (DNS rebinding).
  A page from another site cannot read the answers (no CORS), and the `Authorization` header and
  JSON bodies would need a CORS preflight, which is never granted. `Origin` and `Sec-Fetch-Site`
  are checked as well, and a strict Content Security Policy forbids inline scripts and framing.
- **Downloads.** The program goes online only when you ask for the original look. It downloads the two
  official installers from `files.hyperx.com` over HTTPS with certificate checks, compares their
  SHA-256 with values pinned in the source, reads them as data (nothing in them runs) and deletes them.
- **Imported presets.** A preset file can make keys open programs. On import, the interface lists
  them and keeps them only if you confirm.
- **Launcher.** Commands run without a shell (`shlex.split` and `exec`), as your user.

### Known limits

- The one-time sign-in code is visible in the process list of the browser that was opened with it,
  for as long as that browser process runs. Someone watching the process list could try to redeem
  it first; the legitimate window then shows "not signed in". On multi-user systems, mounting
  `/proc` with `hidepid=2` hides other users' command lines.
- Anyone who can run programs as your user can read the token, as with any desktop application.

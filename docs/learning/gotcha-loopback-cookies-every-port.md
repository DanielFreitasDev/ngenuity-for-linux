---
name: 127.0.0.1 cookies reach every port
description: Browsers send cookies for 127.0.0.1 to any port, so a cookie session leaks to other local servers
type: project
category: gotcha
date: 2026-12-08
---

Cookies are not isolated by port (RFC 6265), and SameSite ignores the port too. A session cookie
for `127.0.0.1:8765` is also sent to a server another user runs on `127.0.0.1:9999`.

**Problem/Context:** the first design used an HttpOnly, SameSite=Strict cookie for the local API.
**Why it matters:** another user of the computer could collect the token and, through the launcher,
run commands as the victim.
**How to apply:** the page keeps the token in `localStorage` (isolated per origin, port included)
and sends `Authorization: Bearer`; live events use `fetch` streaming because `EventSource` cannot send
headers. The server must never set or accept cookies.
**Evidence:** independent review before the first release; `tests/test_server.py`
(`test_cookies_are_not_a_session`) and `e2e/auth.spec.js` (no cookies after signing in).

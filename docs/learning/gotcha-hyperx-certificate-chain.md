---
name: files.hyperx.com sends an incomplete TLS chain
description: Python and curl fail to verify files.hyperx.com unless the DigiCert intermediate is supplied
type: project
category: gotcha
date: 2026-12-08
---

files.hyperx.com sends its own certificate twice and leaves out the "DigiCert Global G2 TLS RSA
SHA256 2020 CA1" intermediate. Browsers fetch it themselves; Python's `ssl` and curl stop with
"unable to get local issuer certificate".

**Problem/Context:** the "Download the original look" feature downloads the official NGENUITY
installers from files.hyperx.com.
**Why it matters:** without the intermediate the download always fails with a TLS error, which looks
like a network problem.
**How to apply:** `assets._tls_context()` loads the bundled
`data/digicert-global-g2-tls-rsa-sha256-2020-ca1.pem` on top of the system CAs; the chain is still
verified up to the system's DigiCert Global Root G2. The intermediate expires on 2031-03-29: replace
it then (or when HyperX fixes the server). The installers are also pinned by SHA-256.
**Evidence:** `openssl s_client -connect files.hyperx.com:443 -showcerts` lists the leaf twice and
"Verify return code: 21"; with the intermediate, `curl --cacert` downloads both installers and their
SHA-256 match the pins; `tests/test_assets.py::DownloadTest`.

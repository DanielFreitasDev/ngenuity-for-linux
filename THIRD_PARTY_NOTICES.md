# Third-party notices

## Feather Icons

Some of the icon drawings in `src/ngenuity_for_linux/web/icons.js` are adapted from
[Feather Icons](https://github.com/feathericons/feather).

```
The MIT License (MIT)

Copyright (c) 2013-2023 Cole Bemis

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## HyperX NGENUITY

HyperX, NGENUITY and Alloy Origins are trademarks of HP Inc. This project is not affiliated with,
endorsed by or sponsored by HP Inc. or HyperX.

The keyboard's USB protocol, the key layouts and the behavior of the lighting effects were studied
in HyperX NGENUITY 2.39 for interoperability and reimplemented in Python. No file of NGENUITY is
part of this project. When the user asks for the original look (on the home page, in Settings or
with `ngenuity-for-linux import-assets`), the program downloads the official installers from the
HyperX website, or reads installers the user already has, and copies fonts, icons and images from
them. Those files remain HP's and stay on the user's computer. The screenshots in this repository
show the program with that look.

## DigiCert intermediate certificate

`src/ngenuity_for_linux/data/digicert-global-g2-tls-rsa-sha256-2020-ca1.pem` is the public
"DigiCert Global G2 TLS RSA SHA256 2020 CA1" certificate. `files.hyperx.com` does not send it, so
the program adds it when checking that server's certificate, which must still chain to the DigiCert
root installed on the system.

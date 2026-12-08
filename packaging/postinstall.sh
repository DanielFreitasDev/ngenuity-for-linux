#!/bin/sh
# Byte-compile the program and give the logged-in user access to the keyboard right away.
python3 -m compileall -q /usr/lib/ngenuity-for-linux >/dev/null 2>&1 || true
if command -v udevadm >/dev/null 2>&1; then
  udevadm control --reload-rules >/dev/null 2>&1 || true
  udevadm trigger --subsystem-match=hidraw --subsystem-match=usb >/dev/null 2>&1 || true
fi
exit 0

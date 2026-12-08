#!/bin/sh
# Remove the byte-compiled files created after installation.
find /usr/lib/ngenuity-for-linux -name __pycache__ -type d -prune -exec rm -rf {} + 2>/dev/null || true
exit 0

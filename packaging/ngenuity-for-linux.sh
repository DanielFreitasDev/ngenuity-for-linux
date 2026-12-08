#!/bin/sh
# NGENUITY for Linux, as installed by the system package. -I keeps the user's Python
# environment (PYTHONPATH, user site-packages) out of the program.
exec /usr/bin/python3 -I -c 'import sys; sys.path.insert(0, "/usr/lib/ngenuity-for-linux"); from ngenuity_for_linux.cli import main; main()' "$@"

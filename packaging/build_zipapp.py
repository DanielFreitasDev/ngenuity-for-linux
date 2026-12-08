"""Builds the single-file app: dist/ngenuity-for-linux-<version>.pyz (runs with any Python 3.11+).

Usage: python3 packaging/build_zipapp.py
"""

import re
import shutil
import tempfile
import zipapp
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "src" / "ngenuity_for_linux"


def main() -> None:
    version = re.search(r'__version__ = "([^"]+)"', (PACKAGE / "__init__.py").read_text()).group(1)
    target = ROOT / "dist" / f"ngenuity-for-linux-{version}.pyz"
    target.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as staging:
        shutil.copytree(PACKAGE, Path(staging) / PACKAGE.name, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        zipapp.create_archive(
            staging, target, interpreter="/usr/bin/env python3", main="ngenuity_for_linux.cli:main", compressed=True
        )
    print(target)


if __name__ == "__main__":
    main()

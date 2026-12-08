"""Copies the program into build/staging for the system packages (nfpm), without caches.

Usage: python3 packaging/stage.py
"""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    staging = ROOT / "build" / "staging"
    shutil.rmtree(staging, ignore_errors=True)
    shutil.copytree(
        ROOT / "src" / "ngenuity_for_linux",
        staging / "ngenuity_for_linux",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )
    # The packages keep these modes: they must not depend on the umask of whoever builds them.
    for path in [staging, *staging.rglob("*")]:
        path.chmod(0o755 if path.is_dir() else 0o644)
    print(staging)


if __name__ == "__main__":
    main()

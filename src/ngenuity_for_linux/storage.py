"""JSON persistence in the user's configuration directory.

Writes are atomic (temporary file + rename): if the program dies halfway, the
previous file stays intact. The directory is private to the user (0700),
because it also holds the session token of the local web interface.
"""

from __future__ import annotations

import json
import os
import re
import secrets
import tempfile
import threading
from pathlib import Path

APP_DIR_NAME = "ngenuity-for-linux"
STATE_VERSION = 1
TOKEN_FILE = "session-token"
_SAFE_ID = re.compile(r"^[0-9a-f]{32}$")


def config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return Path(base) / APP_DIR_NAME


def _private_dir(path: Path) -> None:
    path.mkdir(mode=0o700, parents=True, exist_ok=True)


def _atomic_write(path: Path, data) -> None:
    _private_dir(path.parent)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=path.name, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
    except BaseException:
        os.unlink(tmp)
        raise


class Storage:
    def __init__(self, root: Path | None = None):
        self.root = root or config_dir()
        self.state_path = self.root / "state.json"
        self.captures_dir = self.root / "captures"
        self._lock = threading.Lock()

    def load_state(self) -> dict | None:
        try:
            with open(self.state_path, encoding="utf-8") as f:
                state = json.load(f)
        except FileNotFoundError:
            return None
        if state.get("version") != STATE_VERSION:
            raise ValueError(f"unknown configuration version in {self.state_path}")
        return state

    def save_state(self, state: dict) -> None:
        with self._lock:
            _atomic_write(self.state_path, {**state, "version": STATE_VERSION})

    def session_token(self) -> str:
        """Secret that the browser must present to use the local API.

        Created on first use and kept across restarts, so an open tab survives
        a restart of the program. Only the owner can read it (0600): another
        user or program on the same machine can reach the local port, but
        cannot read this file, so it cannot drive the keyboard or the launcher.
        """
        path = self.root / TOKEN_FILE
        with self._lock:
            try:
                token = path.read_text(encoding="ascii").strip()
                if len(token) >= 32:
                    return token
            except FileNotFoundError:
                pass
            _private_dir(self.root)
            token = secrets.token_urlsafe(32)
            fd, tmp = tempfile.mkstemp(dir=self.root, prefix=TOKEN_FILE, suffix=".tmp")
            try:
                with os.fdopen(fd, "w", encoding="ascii") as f:  # mkstemp creates the file with mode 0600
                    f.write(token + "\n")
                os.replace(tmp, path)
            except BaseException:
                os.unlink(tmp)
                raise
            return token

    # Video captures: sequences of color grids recorded from the screen.
    def _capture_path(self, capture_id: str) -> Path:
        if not _SAFE_ID.match(capture_id):
            raise ValueError("invalid capture id")
        return self.captures_dir / f"{capture_id}.json"

    def save_capture(self, capture_id: str, frames: list) -> None:
        with self._lock:
            _atomic_write(self._capture_path(capture_id), frames)

    def load_capture(self, capture_id: str) -> list:
        with open(self._capture_path(capture_id), encoding="utf-8") as f:
            return json.load(f)

    def delete_capture(self, capture_id: str) -> None:
        self._capture_path(capture_id).unlink(missing_ok=True)

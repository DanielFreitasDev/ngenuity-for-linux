"""Local HTTP server: web interface + JSON API + live events (SSE).

Security model. The API can change the keyboard and configure keys that run
programs on the PC, so it is protected even though it only listens on the
loopback interface:

- Session token: every API request carries ``Authorization: Bearer <token>``,
  the token stored in the user's configuration directory (0600). Other users
  and programs on the machine can reach the port but cannot read the token.
- No cookies: a browser would send a cookie for 127.0.0.1 to any port, also to
  a server run by another user. The page keeps the token in localStorage,
  which is isolated per origin (port included).
- Sign-in codes: the browser is opened at ``/?code=...`` with a one-time code
  that expires in a few minutes; the page exchanges it at ``/api/session`` for
  the token. The token itself never goes on a command line, where other users
  could read it in the process list.
- DNS rebinding: requests whose Host is not a loopback name are refused.
- Cross-site requests: a page from another site cannot read the answers, and
  the Authorization header and JSON bodies need a CORS preflight, which this
  server never grants; the Origin and Sec-Fetch-Site headers are checked too.
- Static files and the imported HyperX assets are public: they are this
  program's own code and copies of the user's NGENUITY installer.
"""

from __future__ import annotations

import hmac
import json
import logging
import queue
import re
import secrets
import threading
import time
from collections.abc import Callable
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from urllib.parse import urlsplit

from . import APP_ID, __version__
from .assets import NG3_DIR, assets_dir
from .i18n import LANGUAGES, LocalizedError
from .keycodes import assignable_keys
from .model import InvalidData
from .service import Service, ServiceError

log = logging.getLogger("ngenuity_for_linux.http")

AUTH_SCHEME = "Bearer"
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
JS_MODULES = (
    "app",
    "store",
    "ui",
    "i18n",
    "icons",
    "keymap",
    "keyboard",
    "lights",
    "keys",
    "devset",
    "pages",
    "media",
    "theme-boot",
)
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
    **{f"/{name}.js": (f"{name}.js", "text/javascript; charset=utf-8") for name in JS_MODULES},
}
ASSET_TYPES = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".svg": "image/svg+xml",
    ".ttf": "font/ttf",
    ".otf": "font/otf",
}
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; style-src 'self'; "
        "font-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; "
        "form-action 'none'"
    ),
}
MAX_BODY = 8 * 1024 * 1024
SSE_PING_S = 15
SIGN_IN_CODE_TTL_S = 600


class SignInCodes:
    """One-time codes that open a signed-in browser window (see the module docstring)."""

    def __init__(self, ttl_s: float = SIGN_IN_CODE_TTL_S, clock=time.monotonic):
        self._ttl = ttl_s
        self._clock = clock
        self._codes: dict[str, float] = {}
        self._lock = threading.Lock()

    def mint(self) -> str:
        code = secrets.token_urlsafe(24)
        with self._lock:
            now = self._clock()
            self._codes = {c: t for c, t in self._codes.items() if t > now}
            self._codes[code] = now + self._ttl
        return code

    def redeem(self, code: str) -> bool:
        """True once for a valid code; the code is spent either way."""
        with self._lock:
            expires = self._codes.pop(code, None)
        return expires is not None and expires > self._clock()


class ApiError(LocalizedError):
    def __init__(self, status: HTTPStatus, key: str, **params):
        super().__init__(key, **params)
        self.status = status


def _web_file(name: str) -> bytes:
    return files(__package__).joinpath("web", name).read_bytes()


def _locale_file(language: str) -> bytes:
    return files(__package__).joinpath("locales", f"{language}.json").read_bytes()


def _authority(value: str) -> tuple[str, int | None] | None:
    """(hostname, port) of a Host header or URL authority; None when it is malformed."""
    try:
        parts = urlsplit(f"//{value.strip()}")
        if parts.username is not None or parts.password is not None or parts.path or parts.query:
            return None
        return (parts.hostname or "", parts.port)
    except ValueError:
        return None


def _is_loopback(authority: tuple[str, int | None] | None) -> bool:
    return authority is not None and authority[0] in LOOPBACK_HOSTS


def make_handler(service: Service, token: str, codes: SignInCodes, on_quit: Callable[[], None]):
    routes = []

    def route(method: str, pattern: str, public: bool = False):
        def register(fn):
            routes.append((method, re.compile(f"^{pattern}$"), fn, public))
            return fn

        return register

    # --------------------------------------------------------------- routes

    @route("GET", "/api/state")
    def get_state(body, **_):
        state = service.snapshot()
        state["assignable_keys"] = assignable_keys(service.layout, service.locale)
        state["assets"] = available_assets(service.layout)
        state["app"] = {"id": APP_ID, "version": __version__}
        return state

    @route("POST", "/api/presets")
    def save_preset(body, **_):
        return service.save_preset(body)

    @route("DELETE", "/api/presets/(?P<preset_id>[0-9a-f]{32})")
    def delete_preset(body, preset_id):
        service.delete_preset(preset_id)
        return {"ok": True}

    @route("POST", "/api/presets/(?P<preset_id>[0-9a-f]{32})/duplicate")
    def duplicate_preset(body, preset_id):
        return service.duplicate_preset(preset_id)

    @route("POST", "/api/mode/pc")
    def mode_pc(body, **_):
        service.activate_pc(str(body.get("preset_id", "")))
        return {"ok": True}

    @route("POST", "/api/mode/slot/(?P<slot>[0-2])")
    def mode_slot(body, slot):
        service.activate_slot(int(slot))
        return {"ok": True}

    @route("POST", "/api/slots/(?P<slot>[0-2])/sync")
    def sync_slot(body, slot):
        service.sync_slot(int(slot), str(body.get("preset_id", "")))
        return {"ok": True}

    @route("GET", "/api/onboard")
    def read_onboard(body, **_):
        return service.read_onboard()

    @route("POST", "/api/brightness")
    def brightness(body, **_):
        service.set_brightness(body.get("percent", 100))
        return {"ok": True}

    @route("POST", "/api/options")
    def options(body, **_):
        service.set_options(body)
        return {"ok": True}

    @route("POST", "/api/matrix/(?P<effect_id>[0-9a-zA-Z_-]{1,64})")
    def matrix(body, effect_id):
        service.push_matrix(effect_id, body.get("grid") or [], int(body.get("vivid", 0)))
        return {"ok": True}

    @route("POST", "/api/captures")
    def save_capture(body, **_):
        return service.save_capture(body.get("name", ""), body.get("frames") or [])

    @route("DELETE", "/api/captures/(?P<capture_id>[0-9a-f]{32})")
    def delete_capture(body, capture_id):
        service.delete_capture(capture_id)
        return {"ok": True}

    @route("POST", "/api/session", public=True)
    def open_session(body, **_):
        # The page exchanges the one-time code of its address for the session token.
        if not codes.redeem(str(body.get("code", ""))):
            raise ApiError(HTTPStatus.UNAUTHORIZED, "errors.invalidSignInCode")
        return {"token": token}

    @route("POST", "/api/sign-in-codes")
    def sign_in_code(body, **_):
        # Used by a second launch of the program (which can read the token file) to open a new window.
        return {"code": codes.mint()}

    @route("POST", "/api/assets/download")
    def download_assets(body, **_):
        service.download_assets()
        return {"ok": True}

    @route("POST", "/api/quit")
    def quit_app(body, **_):
        # Answer first, then stop: the interface shows a "closed" message.
        threading.Timer(0.2, on_quit).start()
        return {"ok": True}

    # -------------------------------------------------------------- handler

    class Handler(BaseHTTPRequestHandler):
        server_version = APP_ID
        sys_version = ""
        protocol_version = "HTTP/1.1"
        # Idle connections (and slow clients that never finish a request) are closed after a while.
        timeout = 60

        def log_message(self, format, *args):  # the parameter name comes from BaseHTTPRequestHandler
            log.debug("%s %s", self.address_string(), format % args)

        def do_GET(self):
            self._dispatch("GET")

        def do_POST(self):
            self._dispatch("POST")

        def do_DELETE(self):
            self._dispatch("DELETE")

        def _dispatch(self, method: str) -> None:
            try:
                host = _authority(self.headers.get("Host", ""))
                if not _is_loopback(host):
                    raise ApiError(HTTPStatus.FORBIDDEN, "errors.forbiddenHost")
                path = urlsplit(self.path).path
                if method == "GET" and path == "/healthz":
                    return self._json(HTTPStatus.OK, {"app": APP_ID, "version": __version__})
                if method == "GET" and path in STATIC_FILES:
                    return self._static(*STATIC_FILES[path])
                if method == "GET" and path.startswith("/locales/"):
                    return self._locale(path[len("/locales/") :])
                if method == "GET" and path.startswith("/assets/"):
                    return self._asset(path[len("/assets/") :])
                if method != "GET":
                    self._check_origin(host)
                for route_method, pattern, fn, public in routes:
                    match = pattern.match(path)
                    if match and route_method == method:
                        if not public:
                            self._check_session()
                        # DELETE carries no body: being a non-simple method, a cross-site DELETE always
                        # needs a CORS preflight, which this server never grants.
                        body = self._read_json() if method == "POST" else {}
                        return self._json(HTTPStatus.OK, fn(body, **match.groupdict()))
                if method == "GET" and path == "/api/events":
                    self._check_session()
                    return self._events()
                raise ApiError(HTTPStatus.NOT_FOUND, "errors.notFound")
            except ApiError as exc:
                self._error(exc.status, exc)
            except (InvalidData, ServiceError, LocalizedError) as exc:
                self._error(HTTPStatus.UNPROCESSABLE_ENTITY, exc)
            except ValueError as exc:
                self._error(HTTPStatus.UNPROCESSABLE_ENTITY, LocalizedError("errors.invalidRequest", detail=str(exc)))
            except (BrokenPipeError, ConnectionResetError):
                pass
            except Exception:  # last resort: log it and answer 500
                log.exception("unexpected error in %s %s", method, urlsplit(self.path).path)
                self._error(HTTPStatus.INTERNAL_SERVER_ERROR, LocalizedError("errors.internal"))

        # ------------------------------------------------------- security

        def _check_session(self) -> None:
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                raise ApiError(HTTPStatus.FORBIDDEN, "errors.forbiddenOrigin")
            scheme, _, presented = self.headers.get("Authorization", "").partition(" ")
            if scheme != AUTH_SCHEME or not hmac.compare_digest(presented.strip().encode(), token.encode()):
                raise ApiError(HTTPStatus.UNAUTHORIZED, "errors.unauthorized")

        def _check_origin(self, host: tuple[str, int | None]) -> None:
            """Changes must come from this server's own page (or from a non-browser client)."""
            if self.headers.get("Sec-Fetch-Site") == "cross-site":
                raise ApiError(HTTPStatus.FORBIDDEN, "errors.forbiddenOrigin")
            origin = self.headers.get("Origin")
            if origin is None:
                return  # not a browser (curl, tests, a second launch): the token is still required
            parts = urlsplit(origin)
            if parts.scheme != "http" or (_authority(parts.netloc) or ("", None))[1] != host[1]:
                raise ApiError(HTTPStatus.FORBIDDEN, "errors.forbiddenOrigin")
            if not _is_loopback(_authority(parts.netloc)):
                raise ApiError(HTTPStatus.FORBIDDEN, "errors.forbiddenOrigin")

        # -------------------------------------------------------- answers

        def _read_json(self) -> dict:
            if not self.headers.get("Content-Type", "").startswith("application/json"):
                raise ApiError(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, "errors.jsonRequired")
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if length < 0:
                raise ApiError(HTTPStatus.BAD_REQUEST, "errors.invalidRequest", detail="Content-Length")
            if length > MAX_BODY:
                raise ApiError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "errors.bodyTooLarge")
            try:
                data = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError as exc:
                raise ApiError(HTTPStatus.BAD_REQUEST, "errors.invalidJson", detail=str(exc)) from exc
            if not isinstance(data, dict):
                raise ApiError(HTTPStatus.BAD_REQUEST, "errors.jsonObjectRequired")
            return data

        def _send(self, status: HTTPStatus, content_type: str, payload: bytes, cache: str = "no-store") -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(payload)))
            self.send_header("Cache-Control", cache)
            for name, value in SECURITY_HEADERS.items():
                self.send_header(name, value)
            self.end_headers()
            self.wfile.write(payload)

        def _json(self, status: HTTPStatus, data) -> None:
            self._send(status, "application/json; charset=utf-8", json.dumps(data, ensure_ascii=False).encode())

        def _error(self, status: HTTPStatus, error: LocalizedError) -> None:
            self._json(status, {"error": error.localized(service.locale), "code": error.key})

        def _static(self, name: str, content_type: str) -> None:
            self._send(HTTPStatus.OK, content_type, _web_file(name))

        def _locale(self, name: str) -> None:
            language = name.removesuffix(".json")
            if not name.endswith(".json") or language not in LANGUAGES:
                raise ApiError(HTTPStatus.NOT_FOUND, "errors.notFound")
            self._send(HTTPStatus.OK, "application/json; charset=utf-8", _locale_file(language))

        def _asset(self, relative: str) -> None:
            """Assets imported from the user's NGENUITY installer; never outside their folder."""
            root = assets_dir().resolve()
            target = (root / relative).resolve()
            content_type = ASSET_TYPES.get(target.suffix.lower())
            if root not in target.parents or not content_type or not target.is_file():
                raise ApiError(HTTPStatus.NOT_FOUND, "errors.assetNotFound")
            self._send(HTTPStatus.OK, content_type, target.read_bytes(), cache="private, max-age=86400")

        def _events(self) -> None:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive")
            for name, value in SECURITY_HEADERS.items():
                self.send_header(name, value)
            self.end_headers()
            q = service.events.subscribe()
            try:
                while True:
                    try:
                        kind, data = q.get(timeout=SSE_PING_S)
                        payload = json.dumps(data, ensure_ascii=False)
                        self.wfile.write(f"event: {kind}\ndata: {payload}\n\n".encode())
                    except queue.Empty:
                        self.wfile.write(b": ping\n\n")
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass
            finally:
                service.events.unsubscribe(q)
                self.close_connection = True

    return Handler


KEYBOARD_PHOTOS = {
    104: "KeyboardAlloyOrigins104.png",
    105: "KeyboardAlloyOrigins105_UK.png",
    106: "KeyboardAlloyOrigins106_BR.png",
    108: "KeyboardAlloyOrigins108_JP.png",
}


def available_assets(layout: int) -> dict:
    """Which optional NGENUITY assets the user imported (see assets.py)."""
    root = assets_dir()
    photo = KEYBOARD_PHOTOS.get(layout)
    ng3 = root / NG3_DIR
    return {
        "keyboard": f"Devices/AlloyOrigins/{photo}"
        if photo and (root / "Devices/AlloyOrigins" / photo).is_file()
        else None,
        "font": (root / "Fonts/RBNo3.1-Medium.ttf").is_file(),
        "effects": sorted(p.stem for p in (root / "Effects").glob("*.svg")) if (root / "Effects").is_dir() else [],
        # NGENUITY 3.x (the current interface): fonts, icons and wallpapers
        "ng3": {
            "fonts": (ng3 / "Fonts/RBNo3.1-Book.otf").is_file(),
            "inter": (ng3 / "Inter/Inter-Regular.ttf").is_file(),
            "icons": (ng3 / "Icons/icon-general-home.svg").is_file(),
            "wallpapers": sorted(
                p.stem for p in (ng3 / "Wallpapers").glob("*.png") if (ng3 / "Thumbnails" / p.name).is_file()
            )
            if (ng3 / "Wallpapers").is_dir()
            else [],
        },
    }


def sign_in_url(port: int, code: str) -> str:
    return f"http://127.0.0.1:{port}/?code={code}"


def serve(
    service: Service, host: str, port: int, token: str, codes: SignInCodes, on_quit: Callable[[], None]
) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), make_handler(service, token, codes, on_quit))
    server.daemon_threads = True
    return server

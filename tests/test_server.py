"""The local HTTP server: session, sign-in codes, cross-site protections and translated errors."""

import http.client
import json
import os
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from ngenuity_for_linux.server import AUTH_SCHEME, SignInCodes, serve
from ngenuity_for_linux.service import Service
from ngenuity_for_linux.storage import Storage


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class SignInCodesTest(unittest.TestCase):
    def test_code_works_once(self):
        codes = SignInCodes()
        code = codes.mint()
        self.assertTrue(codes.redeem(code))
        self.assertFalse(codes.redeem(code))

    def test_code_expires(self):
        clock = FakeClock()
        codes = SignInCodes(ttl_s=60, clock=clock)
        code = codes.mint()
        clock.now += 61
        self.assertFalse(codes.redeem(code))

    def test_unknown_code(self):
        self.assertFalse(SignInCodes().redeem("not-a-code"))


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        # Never read the user's real configuration or imported assets.
        environment = mock.patch.dict(
            os.environ, {"XDG_CONFIG_HOME": f"{self.tmp.name}/config", "XDG_DATA_HOME": f"{self.tmp.name}/data"}
        )
        environment.start()
        self.addCleanup(environment.stop)
        storage = Storage(Path(self.tmp.name))
        self.token = storage.session_token()
        self.service = Service(storage, demo=True)
        self.codes = SignInCodes()
        self.quit = threading.Event()
        self.server = serve(self.service, "127.0.0.1", 0, self.token, self.codes, on_quit=self.quit.set)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.tmp.cleanup()

    def request(self, method, path, body=None, headers=None, signed_in=True):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        all_headers = {"Host": f"127.0.0.1:{self.port}"}
        if signed_in:
            all_headers["Authorization"] = f"{AUTH_SCHEME} {self.token}"
        if body is not None:
            all_headers["Content-Type"] = "application/json"
            body = json.dumps(body)
        all_headers.update(headers or {})
        connection.request(method, path, body=body, headers=all_headers)
        response = connection.getresponse()
        data = response.read()
        connection.close()
        return response, data

    def test_health_and_static_files_need_no_session(self):
        response, data = self.request("GET", "/healthz", signed_in=False)
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(data)["app"], "ngenuity-for-linux")
        response, data = self.request("GET", "/", signed_in=False)
        self.assertEqual(response.status, 200)
        self.assertIn(b"NGENUITY for Linux", data)
        response, _ = self.request("GET", "/locales/pt-BR.json", signed_in=False)
        self.assertEqual(response.status, 200)

    def test_api_needs_the_session(self):
        response, data = self.request("GET", "/api/state", signed_in=False)
        self.assertEqual(response.status, 401)
        self.assertEqual(json.loads(data)["code"], "errors.unauthorized")
        for header in (f"{AUTH_SCHEME} wrong", self.token, f"Basic {self.token}"):
            response, _ = self.request("GET", "/api/state", headers={"Authorization": header}, signed_in=False)
            self.assertEqual(response.status, 401, header)
        response, data = self.request("GET", "/api/state")
        self.assertEqual(response.status, 200)
        self.assertTrue(json.loads(data)["device"]["demo"])

    def test_events_need_the_session(self):
        response, _ = self.request("GET", "/api/events", signed_in=False)
        self.assertEqual(response.status, 401)

    def test_cookies_are_not_a_session(self):
        # A browser sends 127.0.0.1 cookies to every port, so they must never authenticate.
        response, _ = self.request(
            "GET", "/api/state", headers={"Cookie": f"ngl_session={self.token}"}, signed_in=False
        )
        self.assertEqual(response.status, 401)
        _, _ = self.request("GET", "/")
        response, _ = self.request("GET", f"/?code={self.codes.mint()}", signed_in=False)
        self.assertIsNone(response.getheader("Set-Cookie"))

    def test_sign_in_code_gives_the_token_once(self):
        code = self.codes.mint()
        response, data = self.request("POST", "/api/session", body={"code": code}, signed_in=False)
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(data)["token"], self.token)
        response, data = self.request("POST", "/api/session", body={"code": code}, signed_in=False)
        self.assertEqual(response.status, 401)
        self.assertEqual(json.loads(data)["code"], "errors.invalidSignInCode")
        response, _ = self.request("POST", "/api/session", body={}, signed_in=False)
        self.assertEqual(response.status, 401)

    def test_imported_assets_are_public_but_confined(self):
        for path in ("/assets/Fonts/RBNo3.1-Medium.ttf", "/assets/../../../etc/passwd", "/assets/%2e%2e/x.png"):
            response, _ = self.request("GET", path, signed_in=False)
            self.assertEqual(response.status, 404, path)

    def test_running_program_hands_out_codes_to_the_owner_only(self):
        response, data = self.request("POST", "/api/sign-in-codes", body={})
        self.assertEqual(response.status, 200)
        self.assertTrue(self.codes.redeem(json.loads(data)["code"]))
        response, _ = self.request("POST", "/api/sign-in-codes", body={}, signed_in=False)
        self.assertEqual(response.status, 401)

    def test_foreign_host_is_refused(self):
        for host in (f"evil.example:{self.port}", "[::1]evil.com", "localhost:1@evil.com", ""):
            response, _ = self.request("GET", "/", headers={"Host": host}, signed_in=False)
            self.assertEqual(response.status, 403, host)
        response, _ = self.request("GET", "/api/state", headers={"Host": "localhost:9999"})
        self.assertEqual(response.status, 200)

    def test_cross_site_requests_are_refused(self):
        response, _ = self.request("POST", "/api/options", body={}, headers={"Origin": "https://evil.example"})
        self.assertEqual(response.status, 403)
        response, _ = self.request("GET", "/api/state", headers={"Sec-Fetch-Site": "cross-site"})
        self.assertEqual(response.status, 403)
        response, _ = self.request("POST", "/api/options", body={}, headers={"Origin": f"http://127.0.0.1:{self.port}"})
        self.assertEqual(response.status, 200)
        for origin in ("http://127.0.0.1:9999", "http://localhost:1@evil.com", "http://evil.example", "null"):
            response, _ = self.request("POST", "/api/options", body={}, headers={"Origin": origin})
            self.assertEqual(response.status, 403, origin)

    def test_negative_content_length_is_refused(self):
        response, _ = self.request(
            "POST", "/api/options", headers={"Content-Type": "application/json", "Content-Length": "-1"}
        )
        self.assertEqual(response.status, 400)

    def test_changes_must_be_json(self):
        response, _ = self.request(
            "POST", "/api/options", headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        self.assertEqual(response.status, 415)

    def test_locale_paths_cannot_escape(self):
        for path in ("/locales/../server.py", "/locales/xx.json", "/locales/en.json/../../server.py"):
            with self.subTest(path=path):
                response, _ = self.request("GET", path)
                self.assertEqual(response.status, 404)

    def test_security_headers(self):
        response, _ = self.request("GET", "/", signed_in=False)
        self.assertIn("frame-ancestors 'none'", response.getheader("Content-Security-Policy"))
        self.assertEqual(response.getheader("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.getheader("Referrer-Policy"), "no-referrer")

    def test_errors_follow_the_chosen_language(self):
        response, _ = self.request("POST", "/api/options", body={"language": "pt-BR"})
        self.assertEqual(response.status, 200)
        self.request("POST", "/api/presets", body={"name": "Second"})
        response, data = self.request("DELETE", "/api/presets/" + "0" * 32)
        self.assertEqual(response.status, 422)
        self.assertEqual(json.loads(data)["error"], "Predefinição não encontrada.")
        _, data = self.request("GET", "/api/state")
        self.assertEqual(json.loads(data)["settings"]["locale"], "pt-BR")

    def test_unknown_language_is_refused(self):
        response, data = self.request("POST", "/api/options", body={"language": "xx"})
        self.assertEqual(response.status, 422)
        self.assertEqual(json.loads(data)["code"], "errors.unknownLanguage")

    def test_delete_needs_no_body(self):
        second = json.loads(self.request("POST", "/api/presets", body={"name": "Second"})[1])
        response, _ = self.request("DELETE", f"/api/presets/{second['id']}")
        self.assertEqual(response.status, 200)
        self.assertNotIn(second["id"], [p["id"] for p in self.service.state["presets"]])

    def test_downloading_the_original_look_needs_the_session(self):
        response, _ = self.request("POST", "/api/assets/download", body={}, signed_in=False)
        self.assertEqual(response.status, 401)

    def test_quit(self):
        response, _ = self.request("POST", "/api/quit", body={})
        self.assertEqual(response.status, 200)
        self.assertTrue(self.quit.wait(2))


class SessionTokenTest(unittest.TestCase):
    def test_token_is_private_and_stable(self):
        with tempfile.TemporaryDirectory() as tmp:
            storage = Storage(Path(tmp) / "config")
            token = storage.session_token()
            self.assertGreaterEqual(len(token), 32)
            self.assertEqual(Storage(Path(tmp) / "config").session_token(), token)
            self.assertEqual((Path(tmp) / "config" / "session-token").stat().st_mode & 0o777, 0o600)
            self.assertEqual((Path(tmp) / "config").stat().st_mode & 0o777, 0o700)


if __name__ == "__main__":
    unittest.main()

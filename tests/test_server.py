"""The local HTTP server: session, sign-in codes, cross-site protections and translated errors."""

import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from ngenuity_for_linux.server import COOKIE_NAME, SignInCodes, serve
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
            all_headers["Cookie"] = f"{COOKIE_NAME}={self.token}"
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
        response, _ = self.request("GET", "/api/state", headers={"Cookie": f"{COOKIE_NAME}=wrong"}, signed_in=False)
        self.assertEqual(response.status, 401)
        response, data = self.request("GET", "/api/state")
        self.assertEqual(response.status, 200)
        self.assertTrue(json.loads(data)["device"]["demo"])

    def test_imported_assets_need_the_session(self):
        response, _ = self.request("GET", "/assets/Fonts/RBNo3.1-Medium.ttf", signed_in=False)
        self.assertEqual(response.status, 401)

    def test_sign_in_code_sets_a_strict_cookie_once(self):
        code = self.codes.mint()
        response, _ = self.request("GET", f"/?code={code}", signed_in=False)
        self.assertEqual(response.status, 303)
        self.assertEqual(response.getheader("Location"), "/")
        cookie = response.getheader("Set-Cookie")
        self.assertIn(f"{COOKIE_NAME}={self.token}", cookie)
        self.assertIn("HttpOnly", cookie)
        self.assertIn("SameSite=Strict", cookie)
        response, _ = self.request("GET", f"/?code={code}", signed_in=False)
        self.assertEqual(response.status, 200)
        self.assertIsNone(response.getheader("Set-Cookie"))

    def test_running_program_hands_out_codes_to_the_owner_only(self):
        response, data = self.request("POST", "/api/sign-in-codes", body={})
        self.assertEqual(response.status, 200)
        self.assertTrue(self.codes.redeem(json.loads(data)["code"]))
        response, _ = self.request("POST", "/api/sign-in-codes", body={}, signed_in=False)
        self.assertEqual(response.status, 401)

    def test_foreign_host_is_refused(self):
        response, _ = self.request("GET", "/", headers={"Host": f"evil.example:{self.port}"}, signed_in=False)
        self.assertEqual(response.status, 403)
        response, _ = self.request("GET", "/api/state", headers={"Host": "localhost:9999"})
        self.assertEqual(response.status, 200)

    def test_cross_site_requests_are_refused(self):
        response, _ = self.request("POST", "/api/options", body={}, headers={"Origin": "https://evil.example"})
        self.assertEqual(response.status, 403)
        response, _ = self.request("GET", "/api/state", headers={"Sec-Fetch-Site": "cross-site"})
        self.assertEqual(response.status, 403)
        response, _ = self.request("POST", "/api/options", body={}, headers={"Origin": f"http://127.0.0.1:{self.port}"})
        self.assertEqual(response.status, 200)

    def test_changes_must_be_json(self):
        response, _ = self.request(
            "POST", "/api/options", headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        self.assertEqual(response.status, 415)

    def test_locale_and_asset_paths_cannot_escape(self):
        for path in ("/locales/../server.py", "/locales/xx.json", "/assets/../../../etc/passwd"):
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

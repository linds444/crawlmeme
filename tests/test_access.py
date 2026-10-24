"""Phase 16: private access — password hashing, TOTP, signed sessions, the access gate, private-network mode,
secret redaction and the frontend audit. No network."""
import http.client, ipaddress, json, os, re, unittest
from unittest import mock
from urllib.parse import urlencode

from crawler import access, redact, server
from test_event_stream import StreamBase

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PW = "correct horse battery staple"
HASH = access.hash_password(PW, iterations=100_000)      # the minimum accepted; 600 000 in real use
SECRET = "s" * 40
RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"           # RFC 6238 test key "12345678901234567890"


def login_env(**kw):
    return {"ACCESS_PASSWORD_HASH": HASH, "SESSION_SECRET": SECRET, "ACCESS_TOTP_SECRET": "",
            "ACCESS_ALLOWED_NETS": "", "ACCESS_REQUIRE_LOGIN": "", "ACCESS_SESSION_VERSION": "", **kw}


class TestPrimitives(unittest.TestCase):

    def test_password_hash(self):
        self.assertTrue(HASH.startswith("pbkdf2_sha256$100000$"))
        self.assertTrue(access.verify_password(PW, HASH))
        self.assertFalse(access.verify_password(PW + "x", HASH))
        self.assertNotEqual(access.hash_password(PW, 100_000), HASH)                  # fresh salt every time
        weak = access.hash_password(PW, iterations=1000)
        self.assertFalse(access.verify_password(PW, weak))                             # too few iterations
        for bad in ("", "plain", "md5$1$a$b", None):
            self.assertFalse(access.verify_password(PW, bad))
        self.assertEqual(access.hash_password(PW)[:21], "pbkdf2_sha256$600000$")

    def test_totp_rfc6238_vector(self):
        self.assertEqual(access.totp(RFC_SECRET, t=59), "287082")                       # RFC 6238 appendix B
        self.assertEqual(access.totp(RFC_SECRET, t=1111111109), "081804")
        self.assertTrue(access.verify_totp(RFC_SECRET, "287082", t=59))
        self.assertTrue(access.verify_totp(RFC_SECRET, "287 082", t=59 + 30))           # one step of drift
        self.assertFalse(access.verify_totp(RFC_SECRET, "287082", t=59 + 90))
        self.assertFalse(access.verify_totp(RFC_SECRET, "abcdef", t=59))

    def test_session_signing_expiry_and_revocation(self):
        with mock.patch.dict(os.environ, login_env()):
            tok = access.make_session(now=1000)
            self.assertTrue(access.check_session(tok, now=2000))
            self.assertFalse(access.check_session(tok, now=1000 + 168 * 3600 + 1))     # expired
            payload, sig = tok.split(".")
            self.assertFalse(access.check_session(payload + "." + sig[:-2] + "AA", now=2000))   # tampered
            self.assertFalse(access.check_session("x." + sig, now=2000))
            for change in ({"SESSION_SECRET": "t" * 40}, {"ACCESS_SESSION_VERSION": "2"},
                           {"ACCESS_PASSWORD_HASH": access.hash_password("new password!!", 100_000)}):
                with mock.patch.dict(os.environ, change):
                    self.assertFalse(access.check_session(tok, now=2000), change)     # every change revokes
        with mock.patch.dict(os.environ, login_env(SESSION_SECRET="short")):
            self.assertFalse(access.login_enabled())                                    # a weak secret is not a login

    def test_safe_next_and_same_origin(self):
        for good in ("/", "/radar?x=1", "/?ca=0xab"):
            self.assertEqual(access.safe_next(good), good)
        for bad in ("//evil.test", "https://evil.test", "evil", "/\\evil", "", None):
            self.assertEqual(access.safe_next(bad), "/")
        self.assertTrue(access.same_origin({"Host": "a.test", "Origin": "https://a.test"}))
        self.assertTrue(access.same_origin({"Host": "a.test", "Referer": "https://a.test/radar"}))
        self.assertFalse(access.same_origin({"Host": "a.test", "Origin": "https://evil.test"}))
        self.assertFalse(access.same_origin({"Host": "a.test"}))

    def test_client_ip_trusts_forwarding_only_from_trusted_proxies(self):
        h = {"X-Forwarded-For": "6.6.6.6, 10.0.0.5"}
        with mock.patch.dict(os.environ, {"ACCESS_TRUSTED_PROXIES": "", "VERCEL": ""}):
            self.assertEqual(access.client_ip(h, "10.0.0.5"), ipaddress.ip_address("10.0.0.5"))     # spoof ignored
        with mock.patch.dict(os.environ, {"ACCESS_TRUSTED_PROXIES": "10.0.0.0/8", "VERCEL": ""}):
            self.assertEqual(access.client_ip(h, "10.0.0.9"), ipaddress.ip_address("6.6.6.6"))
            self.assertEqual(access.client_ip(h, "8.8.8.8"), ipaddress.ip_address("8.8.8.8"))      # not our proxy
        with mock.patch.dict(os.environ, {"VERCEL": "1"}):
            self.assertEqual(access.client_ip({"x-real-ip": "1.2.3.4"}, "127.0.0.1"), ipaddress.ip_address("1.2.3.4"))

    def test_login_throttle(self):
        with mock.patch.dict(os.environ, login_env()), mock.patch.dict(access._fails, clear=True), \
                mock.patch.object(access, "_all_fails", []):
            for _ in range(access.LOGIN_FAILS):
                self.assertEqual(access.attempt("nope", "", "1.1.1.1", now=100)[0], False)
            ok, err = access.attempt(PW, "", "1.1.1.1", now=101)
            self.assertFalse(ok)                                                       # locked even with the password
            self.assertIn("Too many attempts", err)
            self.assertTrue(access.attempt(PW, "", "2.2.2.2", now=101)[0])             # another address is fine
            self.assertTrue(access.attempt(PW, "", "1.1.1.1", now=100 + access.LOGIN_WINDOW_S + 1)[0])

    def test_totp_is_required_when_configured(self):
        with mock.patch.dict(os.environ, login_env(ACCESS_TOTP_SECRET=RFC_SECRET)), \
                mock.patch.dict(access._fails, clear=True), mock.patch.object(access, "_all_fails", []):
            self.assertFalse(access.attempt(PW, "", "3.3.3.3", now=59)[0])
            self.assertTrue(access.attempt(PW, "287082", "3.3.3.3", now=59)[0])

    def test_redaction(self):
        env = {"ALCHEMY_API_KEY": "abcdefghijkl123456", "ROBINHOOD_RPC_URLS": "https://rpc.test/v2/SECRETPATHVALUE1, https://b.test",
               "SESSION_SECRET": SECRET, "SHORT_KEY": "abc"}
        with mock.patch.dict(os.environ, env):
            out = redact.scrub("failed https://rpc.test/v2/SECRETPATHVALUE1 key=abcdefghijkl123456 abc " + SECRET)
            self.assertEqual(out, "failed <redacted> key=<redacted> abc <redacted>")
            self.assertEqual(redact.scrub("POST /v2/SECRETPATHVALUE1 failed"), "POST <redacted> failed")
            frame = server.sse("error", {"detail": "rpc https://rpc.test/v2/SECRETPATHVALUE1 timed out"}).decode()
            self.assertNotIn("SECRETPATHVALUE1", frame)


class TestGate(StreamBase):

    def req(self, method, path, body=None, headers=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        h = {"Host": "crawl.test"} | (headers or {})
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, {k.lower(): v for k, v in r.getheaders()}, data

    def login(self, pw=PW, origin="http://crawl.test", nxt="/radar"):
        body = urlencode({"password": pw, "next": nxt})
        return self.req("POST", "/login", body, {"content-type": "application/x-www-form-urlencoded",
                                                 "content-length": str(len(body)), "Origin": origin})

    def setUp(self):
        super().setUp()
        self.p = [mock.patch.dict(access._fails, clear=True), mock.patch.object(access, "_all_fails", [])]
        for p in self.p:
            p.__enter__()

    def tearDown(self):
        for p in self.p:
            p.__exit__(None, None, None)
        super().tearDown()

    def test_open_by_default_with_security_headers(self):
        with mock.patch.dict(os.environ, login_env(ACCESS_PASSWORD_HASH="", SESSION_SECRET="")):
            code, h, _ = self.req("GET", "/api/config")
        self.assertEqual(code, 200)
        for k, v in server.SECURITY_HEADERS.items():
            self.assertEqual(h[k], v)
        self.assertEqual(h["cache-control"], f"public, max-age={server.STATUS_TTL}")

    def test_login_flow(self):
        with mock.patch.dict(os.environ, login_env()):
            code, h, _ = self.req("GET", "/radar?x=1")
            self.assertEqual((code, h["location"]), (302, "/login?next=%2Fradar%3Fx%3D1"))
            self.assertEqual(self.req("GET", "/api/config")[0], 401)
            self.assertEqual(self.req("GET", "/health")[0], 200)
            self.assertEqual(self.req("GET", "/favicon.svg")[0], 200)
            code, _, page = self.req("GET", "/login?next=%2Fradar")
            self.assertEqual(code, 200)
            self.assertIn(b'value="/radar"', page)
            self.assertNotIn(b"authenticator code", page)
            code, h, page = self.login("wrong password")
            self.assertEqual((code, "set-cookie" in h), (200, False))
            self.assertIn(b"Wrong password or code.", page)
            self.assertEqual(self.login(origin="https://evil.test")[0], 403)          # login CSRF
            code, h, _ = self.login()
            self.assertEqual((code, h["location"]), (303, "/radar"))
            cookie = h["set-cookie"]
            for flag in ("HttpOnly", "SameSite=Strict", "Secure", "Path=/", "Max-Age=604800"):
                self.assertIn(flag, cookie)
            jar = {"Cookie": cookie.split(";")[0]}
            code, h, _ = self.req("GET", "/api/config", headers=jar)
            self.assertEqual((code, h["cache-control"]), (200, f"private, max-age={server.STATUS_TTL}"))
            self.assertEqual(self.req("GET", "/", headers=jar)[1]["cache-control"], "private, no-cache")
            scan = json.dumps({"token": "not-an-address"})
            post = jar | {"content-type": "application/json", "content-length": str(len(scan))}
            self.assertEqual(self.req("POST", "/api/scan", scan, post)[0], 403)        # no Origin: refused
            self.assertEqual(self.req("POST", "/api/scan", scan, post | {"Origin": "http://crawl.test"})[0], 400)
            code, h, _ = self.req("GET", "/logout", headers=jar)
            self.assertEqual((code, h["location"]), (303, "/login"))
            self.assertIn("Max-Age=0", h["set-cookie"])

    def test_cron_and_webhook_keep_their_own_auth(self):
        with mock.patch.dict(os.environ, login_env(CRON_SECRET="c", TG_BOT_TOKEN="", TG_WEBHOOK_SECRET="")):
            self.assertEqual(self.req("GET", "/api/cron/alerts")[0], 401)               # the cron bearer, not a login
            self.assertEqual(self.req("POST", "/api/telegram", "{}", {"content-length": "2"})[0], 404)

    def test_fail_closed_when_required_but_not_configured(self):
        with mock.patch.dict(os.environ, login_env(ACCESS_PASSWORD_HASH="", ACCESS_REQUIRE_LOGIN="true")):
            self.assertEqual(self.req("GET", "/")[0], 503)
            self.assertEqual(self.req("GET", "/api/radar")[0], 503)
            self.assertEqual(self.req("GET", "/health")[0], 200)

    def test_private_network_mode(self):
        with mock.patch.dict(os.environ, login_env(ACCESS_PASSWORD_HASH="", ACCESS_ALLOWED_NETS="10.0.0.0/8",
                                                   ACCESS_TRUSTED_PROXIES="", VERCEL="")):
            self.assertEqual(self.req("GET", "/api/config")[0], 403)                    # 127.0.0.1 is outside
            self.assertEqual(self.req("GET", "/api/config", headers={"X-Forwarded-For": "10.1.1.1"})[0], 403)
            self.assertEqual(self.req("GET", "/login")[0], 403)
            self.assertEqual(self.req("GET", "/health")[0], 200)
        with mock.patch.dict(os.environ, login_env(ACCESS_PASSWORD_HASH="", ACCESS_ALLOWED_NETS="127.0.0.0/8")):
            self.assertEqual(self.req("GET", "/api/config")[0], 200)


class TestFrontendAudit(unittest.TestCase):
    """Nothing secret or financial is shipped to the browser."""

    def pages(self):
        web = os.path.join(ROOT, "crawler", "web_v1")
        for name in ("index.html", "radar.html", "proof.html", os.path.join("static", "i18n.js")):
            with open(os.path.join(web, name), encoding="utf-8") as f:
                yield name, f.read()

    def test_no_secret_names_or_provider_hosts(self):
        bad = re.compile(r"ALCHEMY_API_KEY|HELIUS_API_KEY|SUPABASE_SECRET|SERVICE_ROLE|SESSION_SECRET|"
                         r"ACCESS_PASSWORD_HASH|TG_BOT_TOKEN|CRON_SECRET|alchemy\.com/v2/|helius-rpc\.com/\?api-key")
        for name, text in self.pages():
            self.assertIsNone(bad.search(text), name)

    def test_no_payment_payout_or_signing_code(self):
        bad = re.compile(r"/api/draw|/api/rewards|verifyDraw|payout_tx|eth_sendTransaction|signTransaction|"
                         r"personal_sign|window\.ethereum|solana\.connect|walletconnect", re.I)
        for name, text in self.pages():
            self.assertIsNone(bad.search(text), name)

    def test_config_exposes_no_provider_settings(self):
        with mock.patch.dict(os.environ, {"ALCHEMY_API_KEY": "k" * 20}):
            body = json.dumps(server.chains_config()) + json.dumps({"trade": server.trade.templates()})
        self.assertNotIn("k" * 20, body)
        self.assertNotIn("rpc", body.lower())


if __name__ == "__main__":
    unittest.main()

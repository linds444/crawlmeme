"""Phase 16: private access — personal login and an optional private-network-only mode. Standard library only.

Two independent layers, both configured by environment variables (no secret ever reaches the page):

  Network allowlist  ACCESS_ALLOWED_NETS="100.64.0.0/10, 192.168.0.0/16, 127.0.0.1/32" — requests from any other
                     address get 403 before anything else runs (a Tailscale / LAN / localhost-only deployment).
                     The client address is the socket peer; X-Forwarded-For is believed only when the peer is in
                     ACCESS_TRUSTED_PROXIES (your reverse proxy), and on Vercel its x-real-ip (set by the platform).
  Personal login     ACCESS_PASSWORD_HASH (pbkdf2_sha256$iterations$salt$hash from scripts/hash_password.py — the
                     password itself is never stored) + SESSION_SECRET (32+ random bytes) → /login sets a signed,
                     HttpOnly, Secure, SameSite=Strict session cookie. Optional second factor: ACCESS_TOTP_SECRET
                     (base32, any authenticator app). ACCESS_SESSION_HOURS (default 168). Every session is revoked
                     when the password, SESSION_SECRET or ACCESS_SESSION_VERSION changes.
  ACCESS_REQUIRE_LOGIN=true fails closed: if the login is not fully configured, every protected route answers 503
  instead of opening up. Recommended for any internet-facing deployment.

Not gated (each has its own authentication or carries no data): /health, the icons, the login page itself,
/api/telegram (Telegram's secret header) and /api/cron/* (CRON_SECRET bearer). The network allowlist still applies to
them — a private-network deployment runs its own crons and polls Telegram (bot/main.py).

Brute force: PBKDF2 with 600 000 iterations makes each guess slow; failed logins are limited per client address
(LOGIN_FAILS per LOGIN_WINDOW_S) and in total (GLOBAL_FAILS per window: a distributed attempt locks the login for
everyone, the owner included, until the window passes). Counters live in process memory: on serverless each instance
counts on its own, which is why the password must be strong and why the network layer exists.
"""
import base64, hashlib, hmac, ipaddress, json, os, secrets, struct, threading, time
from urllib.parse import quote

COOKIE = "cm_session"
ITERATIONS = 600_000            # OWASP 2023 recommendation for PBKDF2-HMAC-SHA256
SESSION_HOURS = 168
LOGIN_FAILS, GLOBAL_FAILS, LOGIN_WINDOW_S = 5, 30, 900
TOTP_STEP, TOTP_DIGITS, TOTP_DRIFT = 30, 6, 1

PUBLIC_PATHS = {"/login", "/logout", "/health", "/favicon.svg", "/favicon.png", "/favicon.ico",
                "/apple-touch-icon.png", "/api/telegram"}
PUBLIC_PREFIXES = ("/api/cron/",)


def _env(name):
    return os.environ.get(name, "").strip()


def _truthy(name):
    return _env(name).lower() in ("1", "true", "yes", "on")


# ---------------------------------------------------------------------------------------------------------------
# password hashing (scripts/hash_password.py makes the hash; only the hash is configured)
# ---------------------------------------------------------------------------------------------------------------
def _b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def hash_password(password, iterations=ITERATIONS, salt=None):
    salt = salt or secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"pbkdf2_sha256${iterations}${_b64(salt)}${_b64(dk)}"


def verify_password(password, stored):
    """Constant-time check of a password against a stored hash; a malformed hash never matches."""
    try:
        algo, it, salt, dk = stored.split("$")
        if algo != "pbkdf2_sha256" or int(it) < 100_000:
            return False
        got = hashlib.pbkdf2_hmac("sha256", (password or "").encode(), _unb64(salt), int(it))
        return hmac.compare_digest(got, _unb64(dk))
    except (ValueError, TypeError, AttributeError):   # malformed or missing hash
        return False


# ---------------------------------------------------------------------------------------------------------------
# TOTP (RFC 6238, SHA-1, 6 digits, 30 s), the format every authenticator app uses
# ---------------------------------------------------------------------------------------------------------------
def totp(secret_b32, t=None, step=TOTP_STEP, digits=TOTP_DIGITS):
    key = base64.b32decode(secret_b32.replace(" ", "").upper() + "=" * (-len(secret_b32.replace(" ", "")) % 8))
    counter = int((time.time() if t is None else t) // step)
    mac = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    off = mac[-1] & 0x0F
    code = (struct.unpack(">I", mac[off:off + 4])[0] & 0x7FFFFFFF) % (10 ** digits)
    return f"{code:0{digits}d}"


def verify_totp(secret_b32, code, t=None):
    code = (code or "").replace(" ", "")
    if not code.isdigit():
        return False
    now = time.time() if t is None else t
    try:
        return any(hmac.compare_digest(totp(secret_b32, now + d * TOTP_STEP), code)
                   for d in range(-TOTP_DRIFT, TOTP_DRIFT + 1))
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------------------------------------------------
# configuration
# ---------------------------------------------------------------------------------------------------------------
def nets():
    out = []
    for p in _env("ACCESS_ALLOWED_NETS").replace(",", " ").split():
        try:
            out.append(ipaddress.ip_network(p, strict=False))
        except ValueError:
            pass
    return out


def trusted_proxies():
    out = []
    for p in _env("ACCESS_TRUSTED_PROXIES").replace(",", " ").split():
        try:
            out.append(ipaddress.ip_network(p, strict=False))
        except ValueError:
            pass
    return out


def login_enabled():
    return bool(_env("ACCESS_PASSWORD_HASH") and len(_env("SESSION_SECRET")) >= 32)


def misconfigured():
    """ACCESS_REQUIRE_LOGIN without a usable login: protected routes fail closed."""
    return _truthy("ACCESS_REQUIRE_LOGIN") and not login_enabled()


def status():
    """What the server enforces, without any secret: for /health-style diagnostics and the docs."""
    return {"login": login_enabled(), "totp": bool(_env("ACCESS_TOTP_SECRET")), "network": bool(nets()),
            "require_login": _truthy("ACCESS_REQUIRE_LOGIN"), "misconfigured": misconfigured()}


def is_public(path):
    return path in PUBLIC_PATHS or path.startswith(PUBLIC_PREFIXES)


# ---------------------------------------------------------------------------------------------------------------
# client address
# ---------------------------------------------------------------------------------------------------------------
def client_ip(headers, peer):
    """The requesting address. Forwarding headers are believed only from a trusted proxy (or Vercel's edge)."""
    try:
        addr = ipaddress.ip_address(peer)
    except ValueError:
        addr = None
    if _env("VERCEL") and headers.get("x-real-ip"):
        try:
            return ipaddress.ip_address(headers.get("x-real-ip").strip())
        except ValueError:
            return addr
    if addr is not None and any(addr in n for n in trusted_proxies()):
        hops = [h.strip() for h in (headers.get("X-Forwarded-For") or "").split(",") if h.strip()]
        for h in reversed(hops):            # nearest first: skip our own proxies, take the first outside address
            try:
                ip = ipaddress.ip_address(h)
            except ValueError:
                break
            if not any(ip in n for n in trusted_proxies()):
                return ip
    return addr


def network_ok(headers, peer):
    allowed = nets()
    if not allowed:
        return True
    ip = client_ip(headers, peer)
    return ip is not None and any(ip in n for n in allowed)


# ---------------------------------------------------------------------------------------------------------------
# sessions: payload.signature, HMAC-SHA256 under a key bound to SESSION_SECRET, the password hash and a version
# ---------------------------------------------------------------------------------------------------------------
def _key():
    material = "|".join((_env("SESSION_SECRET"), hashlib.sha256(_env("ACCESS_PASSWORD_HASH").encode()).hexdigest(),
                         _env("ACCESS_SESSION_VERSION") or "1"))
    return hashlib.sha256(b"crawlmeme-session|" + material.encode()).digest()


def session_hours():
    try:
        h = float(_env("ACCESS_SESSION_HOURS"))
        return h if 0 < h <= 24 * 90 else SESSION_HOURS
    except ValueError:
        return SESSION_HOURS


def make_session(now=None):
    now = int(time.time() if now is None else now)
    payload = _b64(json.dumps({"iat": now, "exp": now + int(session_hours() * 3600),
                               "n": secrets.token_hex(8)}, separators=(",", ":")).encode())
    sig = _b64(hmac.new(_key(), payload.encode(), hashlib.sha256).digest())
    return f"{payload}.{sig}"


def check_session(token, now=None):
    if not token or "." not in token or not login_enabled():
        return False
    payload, sig = token.rsplit(".", 1)
    want = _b64(hmac.new(_key(), payload.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(want, sig):
        return False
    try:
        data = json.loads(_unb64(payload))
        return int(data["exp"]) > (time.time() if now is None else now)
    except (ValueError, KeyError, TypeError):
        return False


def cookie_from(headers):
    for part in (headers.get("Cookie") or "").split(";"):
        k, _, v = part.strip().partition("=")
        if k == COOKIE:
            return v
    return None


def secure_request(headers, peer):
    """HTTPS, or a plain-HTTP localhost dev server (the cookie's Secure flag would stop the browser storing it)."""
    if (headers.get("X-Forwarded-Proto") or "").lower() == "https" or _env("VERCEL"):
        return True
    host = (headers.get("Host") or "").split(":")[0]
    return host not in ("localhost", "127.0.0.1", "[::1]")


def session_cookie(token, secure):
    return (f"{COOKIE}={token}; Path=/; Max-Age={int(session_hours() * 3600)}; HttpOnly; SameSite=Strict"
            + ("; Secure" if secure else ""))


def clear_cookie(secure):
    return f"{COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict" + ("; Secure" if secure else "")


def same_origin(headers):
    """Cross-site request forgery guard for state-changing requests: Origin (or Referer) must be this host."""
    host = headers.get("Host") or ""
    src = headers.get("Origin") or headers.get("Referer") or ""
    if not src or not host:
        return False
    try:
        from urllib.parse import urlparse
        return urlparse(src).netloc == host
    except ValueError:
        return False


def safe_next(target):
    """Only same-site relative paths: no //host, no scheme, no backslash tricks."""
    if not target or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return "/"
    return target


def login_url(path_qs):
    return "/login?next=" + quote(safe_next(path_qs), safe="")


# ---------------------------------------------------------------------------------------------------------------
# login attempts
# ---------------------------------------------------------------------------------------------------------------
_lock = threading.Lock()
_fails = {}          # ip -> [timestamps]
_all_fails = []


def throttled(ip, now=None):
    now = time.time() if now is None else now
    with _lock:
        _all_fails[:] = [t for t in _all_fails if now - t < LOGIN_WINDOW_S]
        mine = [t for t in _fails.get(ip, []) if now - t < LOGIN_WINDOW_S]
        _fails[ip] = mine
        return len(mine) >= LOGIN_FAILS or len(_all_fails) >= GLOBAL_FAILS


def record_failure(ip, now=None):
    now = time.time() if now is None else now
    with _lock:
        _fails.setdefault(ip, []).append(now)
        _all_fails.append(now)
        if len(_fails) > 10000:
            for k in [k for k, v in _fails.items() if not v or now - v[-1] >= LOGIN_WINDOW_S]:
                del _fails[k]


def record_success(ip):
    with _lock:
        _fails.pop(ip, None)


def attempt(password, code, ip, now=None):
    """→ (ok, error message). Checks the throttle first, then the password, then the second factor."""
    if throttled(ip, now):
        return False, "Too many attempts. Wait 15 minutes."
    ok = verify_password(password, _env("ACCESS_PASSWORD_HASH"))
    if ok and _env("ACCESS_TOTP_SECRET"):
        ok = verify_totp(_env("ACCESS_TOTP_SECRET"), code, now)
    if not ok:
        record_failure(ip, now)
        return False, "Wrong password or code."
    record_success(ip)
    return True, None


LOGIN_PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow"><title>CRAWLMEME · sign in</title>
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<style>
:root{{color-scheme:dark}}
body{{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#07090b;
color:#dfe5e8;font-family:'JetBrains Mono',ui-monospace,Menlo,monospace}}
form{{width:min(360px,calc(100vw - 32px));display:flex;flex-direction:column;gap:14px;border:1px solid #141b20;
border-radius:14px;padding:28px 24px;background:#090c0f}}
h1{{margin:0 0 6px;font-size:15px;letter-spacing:.12em;color:#00c805}}
label{{display:flex;flex-direction:column;gap:6px;font-size:12px;color:#8a959c}}
input{{height:40px;border:1px solid #1c252b;border-radius:8px;background:#0b1013;color:#eef1f3;padding:0 12px;
font:inherit;font-size:14px}}
input:focus{{outline:2px solid #00c805;outline-offset:1px}}
button{{height:42px;border:0;border-radius:8px;background:#00c805;color:#04140a;font:inherit;font-weight:600;
cursor:pointer}}
.err{{margin:0;font-size:12px;color:#ff4d4d}}
.note{{margin:0;font-size:11px;color:#5f6b72}}
</style></head><body>
<form method="post" action="/login" autocomplete="on">
<h1>CRAWLMEME</h1>
{error}
<label>password<input type="password" name="password" autocomplete="current-password" required autofocus></label>
{totp}
<input type="hidden" name="next" value="{next}">
<button type="submit">sign in</button>
<p class="note">Private instance. Read-only analysis; no wallet or key is ever asked for.</p>
</form></body></html>"""


def login_page(next_path="/", error=None):
    import html
    totp_field = ('<label>authenticator code<input name="code" inputmode="numeric" autocomplete="one-time-code" '
                  'pattern="[0-9 ]*" required></label>' if _env("ACCESS_TOTP_SECRET") else "")
    return LOGIN_PAGE.format(error=f'<p class="err" role="alert">{html.escape(error)}</p>' if error else "",
                             totp=totp_field, next=html.escape(safe_next(next_path), quote=True)).encode()

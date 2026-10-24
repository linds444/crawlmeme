"""Phase 16: last line of defence against leaking secrets to the browser.

Provider modules already keep RPC URLs and keys out of their errors; this scrubs any secret value that might still
slip into text the server sends (JSON responses, stream frames). Secret values are the environment variables whose
names mark them as secrets (…_KEY, …_SECRET, …_TOKEN, …_PASSWORD, …_HASH) and every RPC endpoint variable (their
URLs often carry an API key in the path or query). Only values long enough to be secrets are matched, so ordinary
words never get replaced.
"""
import os, re

SECRET_NAME = re.compile(r"(_KEY|_SECRET|_TOKEN|_PASSWORD|_HASH|_RPC|_RPC_URLS|RPC_URL)$|^(CRAWLER_RPC|SOLANA_RPC)$")
MIN_LEN = 12
MASK = "<redacted>"
_cache = {"env": None, "values": ()}


def _values():
    """Secret values from the environment, longest first (a URL is replaced before the key inside it)."""
    env = tuple(sorted((k, v) for k, v in os.environ.items() if SECRET_NAME.search(k)))
    if env != _cache["env"]:
        vals = set()
        for _, v in env:
            for part in re.split(r"[\s,]+", v.strip()):      # *_RPC_URLS hold several URLs
                if len(part) >= MIN_LEN:
                    vals.add(part)
                    m = re.match(r"^https?://[^/]+(/.*)$", part)   # a key-carrying path also leaks alone
                    if m and len(m.group(1)) >= MIN_LEN:
                        vals.add(m.group(1))
        _cache["env"], _cache["values"] = env, tuple(sorted(vals, key=len, reverse=True))
    return _cache["values"]


def scrub(text):
    """text with every secret value replaced by MASK."""
    if not text:
        return text
    for v in _values():
        if v in text:
            text = text.replace(v, MASK)
    return text


def scrub_bytes(b):
    vals = _values()
    if not b or not vals:
        return b
    s = b.decode("utf-8", "surrogateescape")
    out = scrub(s)
    return b if out is s else out.encode("utf-8", "surrogateescape")

"""Generate the values for CrawlMeme's private login (Phase 16). Run it on your own computer:

  python3 scripts/hash_password.py            # prompts for the password twice (never echoed, never stored)
  python3 scripts/hash_password.py --totp     # also a second-factor secret for an authenticator app

It prints ACCESS_PASSWORD_HASH (a salted PBKDF2 hash: the password cannot be recovered from it), a fresh random
SESSION_SECRET, and with --totp an ACCESS_TOTP_SECRET plus the otpauth:// line to add to your authenticator app.
Paste them into your hosting provider's environment settings (Vercel → Settings → Environment Variables) or your
private .env — not into chats, issues or commits.
"""
import argparse, base64, getpass, os, secrets, sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from crawler import access  # noqa: E402

MIN_LEN = 12


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--totp", action="store_true", help="also create an authenticator (TOTP) secret")
    ap.add_argument("--account", default="owner", help="label shown in the authenticator app")
    a = ap.parse_args()
    pw = getpass.getpass("New password: ")
    if len(pw) < MIN_LEN:
        sys.exit(f"Use at least {MIN_LEN} characters (a passphrase of several words is best).")
    if getpass.getpass("Repeat it: ") != pw:
        sys.exit("The two entries differ.")
    print()
    print(f"ACCESS_PASSWORD_HASH={access.hash_password(pw)}")
    print(f"SESSION_SECRET={secrets.token_urlsafe(48)}")
    if a.totp:
        secret = base64.b32encode(secrets.token_bytes(20)).decode().rstrip("=")
        print(f"ACCESS_TOTP_SECRET={secret}")
        print()
        print("Add to your authenticator app (paste or turn into a QR code locally):")
        print(f"otpauth://totp/CrawlMeme:{quote(a.account)}?secret={secret}&issuer=CrawlMeme&digits=6&period=30")
    print()
    print("Also set ACCESS_REQUIRE_LOGIN=true so a missing value fails closed instead of opening the site.")


if __name__ == "__main__":
    main()

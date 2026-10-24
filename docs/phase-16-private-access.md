# Phase 16 — private access

CrawlMeme belongs to one owner. This phase adds a personal login and an optional private-network-only mode. It also
confirms, and enforces in tests, that nothing is paywalled, token-gated, wallet-gated or able to sign transactions.

## What changed

| Area | Change | Where |
|---|---|---|
| Personal login | Password (salted PBKDF2-SHA256, 600 000 iterations, hash only in the environment), optional TOTP second factor, signed session cookie (`HttpOnly`, `Secure`, `SameSite=Strict`, 7 days) | `crawler/access.py`, `/login`, `/logout` |
| Fail closed | `ACCESS_REQUIRE_LOGIN=true`: an incomplete login configuration answers 503 instead of opening the site | `access.misconfigured` |
| Private network | `ACCESS_ALLOWED_NETS` (CIDRs): every other client gets 403 first. Forwarding headers are believed only from `ACCESS_TRUSTED_PROXIES` (or Vercel's edge) | `access.network_ok`, `access.client_ip` |
| Private deployment | Hardened Docker image and compose file: loopback-only port, unprivileged user, read-only root, no capabilities, a scheduler for the crons. Tailscale or LAN instructions; the polling Telegram bot | `deploy/private/` |
| CSRF | POST requests behind the login must come from this origin, the login form included; the cookie is `SameSite=Strict` | `access.same_origin` |
| Caching | Behind the login, `public` cache headers become `private`, and pages are `private, no-cache`, so no CDN or proxy keeps them | `server._private_cache` |
| Security headers | Every response gets `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, a restrictive `Permissions-Policy` and `X-Robots-Tag: noindex` | `server.SECURITY_HEADERS` |
| Secret redaction | Every JSON response and stream frame is scrubbed of the value of every secret environment variable and every RPC URL (and its key-bearing path) before it leaves the server | `crawler/redact.py` |
| Financial code | The original draw, burn and holder-reward client code (pollers, countdowns, draw verifier, payout formatters) is removed from the page. The build stops if any of it reappears | `scripts/build_frontend.py` |
| Setup tool | Prompts for the password (never echoed) and prints the hash, a fresh session secret and an optional TOTP secret with its `otpauth://` link | `scripts/hash_password.py` |

## Unlocked by design

- **No payment, token or premium tier exists.** Every analysis (scan, forensics, graph, bundles, memory, radar,
  proof, Telegram) is available to the signed-in owner.
- **No wallet connection.** The bot and the site never ask for an address of yours, a seed or a key.
- **No CrawlScan token is involved.** The project token page, chart and links were removed in Phase 1. The draw,
  burns and rewards backend went then too, and this phase removed the client code that remained.
- **No trading or signing.** Nothing calls `eth_sendTransaction`, `personal_sign`, `window.ethereum` or a Solana
  wallet adapter. *Trade on Axiom* is a plain outbound link that opens Axiom.
- **No private keys for scanning.** Scans read public chain data through RPC providers (read-only). The only
  credentials are provider API keys, the Supabase service key and the bot token, all server-side.
- **Scorekeeping is local.** The useful analytic part of the original "Gem Hunter" (did a token called early go up?)
  is the Phase 13 Gem Replay. It is computed from CrawlMeme's own scans and public market data, with no payouts.

`tests/test_access.py::TestFrontendAudit` fails if the shipped pages ever contain draw / reward / payout endpoints,
wallet-signing calls, secret environment variable names or provider URLs carrying keys.

## Deployment modes

| Mode | Settings | Use |
|---|---|---|
| Vercel (current) | Vercel Authentication (on) + `ACCESS_PASSWORD_HASH`, `SESSION_SECRET`, `ACCESS_REQUIRE_LOGIN=true` (optional `ACCESS_TOTP_SECRET`) | Internet-hosted; two independent locks |
| Private machine | `deploy/private/compose.yml`: loopback port, `ACCESS_ALLOWED_NETS`, login required | Nothing exposed; reach it over Tailscale |
| Local development | No `ACCESS_*`: open | Your own computer only |

Telegram and the crons keep working behind the login: `/api/telegram` checks Telegram's secret header and
`/api/cron/*` the `CRON_SECRET` bearer, both in constant time. On a private network there is no public webhook, so
the polling runner (`bot/main.py`) and the compose scheduler take over.

## Security review

**Password storage.**
- Only a salted PBKDF2-SHA256 hash at 600 000 iterations (the OWASP figure) is configured. The password never
  reaches the repository, the database or a log.
- Hashes under 100 000 iterations are refused, and comparison is constant-time.

**Sessions.**
- HMAC-SHA256 over the expiry and a random nonce. The key is derived from `SESSION_SECRET`, a fingerprint of the
  password hash and `ACCESS_SESSION_VERSION`.
- Changing the password, the secret or the version revokes every session.
- A `SESSION_SECRET` under 32 characters does not enable the login.

**Brute force.**
- Each guess costs roughly 0.3–0.5 s of PBKDF2.
- Five failures per address per 15 minutes, and thirty in total, lock the login.
- The counters live in process memory. On Vercel each instance counts on its own, so a strong passphrase (the setup
  tool requires 12+ characters) and the second factor matter. Vercel Authentication or the private network add an
  outer lock.

**Open redirects.** `next` accepts same-site relative paths only, so `//host`, `https://…` and backslash tricks fall
back to `/`.

**CSRF.** The cookie is `SameSite=Strict`, and every POST behind the login (sign-in included) must carry this
site's `Origin` or `Referer`.

**Address spoofing.** `X-Forwarded-For` is ignored unless the socket peer is a listed trusted proxy. On Vercel the
platform's `x-real-ip` is used.

**Secrets to the browser.**
- No secret is ever placed in a page or an API body by design. `crawler/redact.py` is a final scrub of JSON
  responses and SSE frames.
- The frontend audit test checks the shipped files.
- `/api/config` exposes chain names and launchpads only, never provider settings.

**Not done, deliberately.**
- *A content-security-policy header.* The bundled page relies on inline and blob scripts, so a strict CSP would
  break it. A nonce-based CSP needs a different bundling step.
- *Accounts or roles.* There is a single owner, so a user database would only add attack surface.

## Tests

- `tests/test_access.py`, 16 tests:
  - Password hashing and malformed hashes.
  - TOTP against the RFC 6238 vectors.
  - Session signing, expiry, tampering and revocation.
  - `next` sanitising, same-origin checks, trusted-proxy handling and login throttling.
  - The redaction of URLs and keys.
  - The full HTTP flow: redirect to login, 401 for APIs, login CSRF, cookie flags, private cache headers, the POST
    origin check, logout, fail-closed 503, private-network 403, and cron and webhook keeping their own auth.
  - The frontend audit.
- A browser run (Chromium) followed the whole journey: a deep link to a scan, the login page, a wrong password, a
  correct one (back to the scan, which completed), radar, landing and logout, with no page errors.
- The rebuilt page (financial code removed) loads and scans without JavaScript errors.

## Setup on Vercel (owner)

1. On your own computer, run `python3 scripts/hash_password.py --totp` and add the `otpauth://` line to your
   authenticator app.
2. In Vercel, under Settings → Environment Variables → Production, add `ACCESS_PASSWORD_HASH`, `SESSION_SECRET`,
   `ACCESS_TOTP_SECRET` and `ACCESS_REQUIRE_LOGIN=true`.
3. Redeploy, then open the site: after Vercel's own check you'll see the CrawlMeme sign-in.
4. To sign out everywhere later, change `ACCESS_SESSION_VERSION` (or the password) and redeploy.

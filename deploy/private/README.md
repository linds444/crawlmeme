# CrawlMeme on a private network

Run CrawlMeme on your own machine and reach it from your own devices only. Nothing is exposed to the internet: the
container listens on your machine's loopback address, and the server refuses any client outside
`ACCESS_ALLOWED_NETS` (Phase 16, `crawler/access.py`).

## 1. Configure

```sh
cp .env.example .env                 # then fill in your RPC keys and (optionally) Supabase
python3 scripts/hash_password.py --totp
```

Paste the printed `ACCESS_PASSWORD_HASH`, `SESSION_SECRET` and `ACCESS_TOTP_SECRET` into `.env`, then add the
`otpauth://` line to your authenticator app. Add a `CRON_SECRET` for the scheduler (32+ random characters, for example
`python3 -c "import secrets; print(secrets.token_urlsafe(32))"`).

`.env` stays on your machine: it is git-ignored and never copied into the image.

## 2. Start

```sh
docker compose -f deploy/private/compose.yml up -d --build
```

Open http://127.0.0.1:8000. The session cookie is only marked `Secure` on HTTPS or a non-localhost host, so plain
localhost works.

The compose file runs two containers:

- **crawlmeme** runs as an unprivileged user with a read-only root filesystem, all Linux capabilities dropped and
  no privilege escalation. Its data lives on the `crawlmeme-data` volume.
- **scheduler** calls the radar, the market tracker, the alert run and (daily) the outcome worker every 15 minutes,
  through their `CRON_SECRET`-protected endpoints.

## 3. Reach it from your other devices (Tailscale)

Do not publish the port on `0.0.0.0` or forward it on your router. Use a private overlay network instead:

```sh
tailscale serve --bg --https=443 http://127.0.0.1:8000
```

This gives `https://<machine>.<tailnet>.ts.net`, reachable only by devices signed in to your tailnet, with HTTPS.
The proxy runs on the host, so inside the container the client appears as the Docker gateway (`172.16.0.0/12`,
allowed in `compose.yml`). Keep the login on regardless: the network layer and the password protect against
different mistakes.

Without Tailscale, on a home LAN, change `ACCESS_ALLOWED_NETS` to your LAN range (for example `192.168.1.0/24`) and
publish `"<your LAN IP>:8000:8000"` instead of the loopback binding. Anyone on that network can then reach the login
page.

## 4. Telegram without a public URL

Telegram webhooks need a public HTTPS address. On a private network, run the polling bot next to the server instead:

```sh
docker compose -f deploy/private/compose.yml run -d --name crawlmeme-bot crawlmeme python bot/main.py
```

Only one consumer is allowed per bot: if a webhook is still registered (from the Vercel deployment), the runner stops
with a 409 message. Remove the webhook first:

```sh
curl "https://api.telegram.org/bot<token>/deleteWebhook"
```

Run that from your own shell; the token belongs in `.env`, not in files you share.

## Layers, in order of evaluation

1. **Network** (`ACCESS_ALLOWED_NETS`): anything else gets 403. Forwarded-for headers are ignored unless the
   immediate peer is listed in `ACCESS_TRUSTED_PROXIES`.
2. **Public paths**, each with its own authentication or no data: `/health`, the icons, `/login`,
   `/api/telegram` (Telegram secret header), `/api/cron/*` (`CRON_SECRET`).
3. **Fail closed**: with `ACCESS_REQUIRE_LOGIN=true` and the login incomplete, every other path answers 503.
4. **Session**: a signed `HttpOnly`, `SameSite=Strict` cookie. POST requests must also come from this origin.

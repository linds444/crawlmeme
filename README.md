<div align="center">

<img src="crawler/web_v1/static/favicon.svg" width="96" alt="CRAWLSCAN">

# CRAWLSCAN

**Crawlers that catch one wallet wearing many.**

Terminal access: https://crawlscan.fun/

Telegram bot: [@CrawlScanBot](https://t.me/CrawlScanBot)

[![live](https://img.shields.io/badge/live-crawlscan.fun-00c805?style=flat-square\&labelColor=07090b)](https://crawlscan.fun)
![chains](https://img.shields.io/badge/chains-Robinhood_%C2%B7_Solana-9fd9ff?style=flat-square\&labelColor=07090b)
![launchpads](https://img.shields.io/badge/launchpads-Pons_%C2%B7_Flap_%C2%B7_pump.fun-9fd9ff?style=flat-square\&labelColor=07090b)
![Robinhood Chain](https://img.shields.io/badge/Robinhood_Chain-4663-9fd9ff?style=flat-square\&labelColor=07090b)
![read-only](https://img.shields.io/badge/read--only-no_keys-00c805?style=flat-square\&labelColor=07090b)
![python](https://img.shields.io/badge/python-3.12-9fd9ff?style=flat-square\&labelColor=07090b)
![runtime deps](https://img.shields.io/badge/runtime_deps-0-00c805?style=flat-square\&labelColor=07090b)
[![license](https://img.shields.io/badge/license-MIT-9fd9ff?style=flat-square\&labelColor=07090b)](LICENSE)
[![tests](https://img.shields.io/github/actions/workflow/status/0xPunisher/crawlscan/tests.yml?branch=main\&style=flat-square\&labelColor=07090b\&label=tests)](https://github.com/0xPunisher/crawlscan/actions/workflows/tests.yml)

![crawlscan](docs/img/banner12.jpg)

</div>

> [!NOTE]
> **This is a private, self-hosted fork of CrawlScan V1 (MIT, original copyright retained in [LICENSE](LICENSE)),
> being extended phase by phase.** Progress, verified support and measurements:
> [Phase 1 audit](docs/phase-1-audit.md) · [Phase 2 chains](docs/phase-2-chains.md) · [Phase 3 holders](docs/phase-3-holders.md) · [Phase 4 event stream](docs/events.md) · [Phase 5 forensics](docs/phase-5-forensics.md) · [Phase 6 graph](docs/phase-6-graph.md) · [Phase 7 memory](docs/phase-7-memory.md) · [Phase 8 scoring](docs/phase-8-scoring.md) · [Phase 9 sell impact](docs/phase-9-sell-impact.md) · [Phase 10 launch bundles](docs/phase-10-bundles.md) · [Phase 11 memory brain](docs/phase-11-memory.md) · [Phase 12 launch radar](docs/phase-12-radar.md) · [Phase 13 historical proof](docs/phase-13-proof.md) · [Phase 14 terminal UI](docs/phase-14-ui.md) · [Phase 15 Telegram bot](docs/phase-15-telegram.md) · [Phase 16 private access](docs/phase-16-private-access.md).
> Run: `python -m crawler.server` · tests: `python -m unittest discover -s tests` · mainnet checks:
> `CRAWLER_LIVE=1 python -m unittest tests/test_live_launchpads.py`. The text below describes upstream V1.
> **CrawlMeme has no token, no burns, no holder rewards, no Gem Hunter payouts and no premium tier**: every analysis
> is unlocked, no wallet connection or token holding is needed, and nothing signs transactions. Access is a
> personal login and optionally a private network ([Phase 16](docs/phase-16-private-access.md),
> [deploy/private](deploy/private/README.md)).

> [!IMPORTANT]
> ## THIS IS CRAWLSCAN V1, THE FIRST PUBLIC VERSION
>
> **This repository is a snapshot of CrawlScan as of October 9, 2026.** The live product at [crawlscan.fun](https://crawlscan.fun) has moved far beyond it.
>
> Shortly after this code went public, people started copying it to launch their own projects and monetize them. So from October 10 the development continues in a **private repository**, and new versions will be published here **with a delay**, not on the day they ship.
>
> Nothing is hidden. **Every update is announced publicly on X:** [@CrawlScan_](https://x.com/CrawlScan_) and [@0x_Punisher](https://x.com/0x_Punisher). You can also follow the full history on the [timeline at crawlscan.fun](https://crawlscan.fun/#timeline) and check every call on the [Proof of Work page](https://crawlscan.fun/proof).
>
> The table below shows what is in this repository and what is already live on the site.

## V1 (this repo) vs what is live now

| Area | V1 in this repo (Oct 9) | Live on crawlscan.fun (private version) |
| --- | --- | --- |
| **Chains** | Robinhood Chain, Solana | Robinhood Chain, Solana, BNB Chain, Base |
| **Launchpads** | Pons, Flap, pump.fun (Bankr in progress) | Pons, Flap, Bankr, Pools, Clanker on Robinhood Chain · pump.fun (including Custom Pairs with tokenized stocks), StonkFun, Bonk.fun on Solana · four.meme, Flap, Clanker on BNB Chain · Clanker on Base |
| **Operator memory** | Records scans only, not used in verdicts | 200,000+ scans in one shared memory: repeat snipers, rug teams and serial devs are recognized across tokens and chains |
| **Wallet groups** | Operators and packs inside one token | Plus cabals and smart crews tracked across many tokens |
| **Launch bundles** | Bundle detection in the current top holders | Plus launch bundles that already split their supply into hundreds of wallets, measured from launch history |
| **Proof** | Rug Replay | Rug Replay, Gem Replay and a public Proof of Work page with accuracy stats |
| **Discovery** | none | Launch Radar: a live screen of fresh tokens whose latest scan came out clean, with dumped tokens removed automatically |
| **Premium for holders** | none | Full wallet check (trades, profit, hold time, sell multiple; Robinhood Chain now, Solana in progress), dev history, cabals and smart crews, priority and unlimited scans |
| **Holder rewards** | Daily random draw | Gem Hunter: a daily game where 33% of creator fees go to the best token hunters, plus regular burns |
| **Sharing** | none | Share cards for every scan in random styles, with link previews on X and Telegram |
| **Telegram bot** | Scans and watchlist alerts | Plus premium inside the bot, wallet cards and share cards |
| **Languages** | English | 8 languages: English, Chinese, Spanish, French, German, Indonesian, Filipino, Vietnamese |
| **Accuracy fixes** | none | Smart wallets on Base, Meteora DLMM, vesting streams (Streamflow), live price cross-checks between data sources, correct supply for pump.fun Mayhem tokens, and many more |
| **Fair use** | Per-address scan limit | Daily free limits, bot protection and priority for real users |

Everything below describes **V1**, the code in this repository.

## What is CRAWLSCAN?

**CRAWLSCAN is an on-chain token intelligence engine built to detect hidden wallet concentration, coordinated buying and suspicious holder behaviour in seconds.**

Instead of simply showing how many holders a token has, CRAWLSCAN tries to answer the question that actually matters:

> **How many real participants are behind those wallets?**

A token can show hundreds of holders while a surprisingly large portion of its supply is controlled by the same person, the same group, or a network of connected wallets.

CRAWLSCAN crawls the token's on-chain activity, analyses its top holders, follows transfers and trading behaviour, identifies wallet relationships, and turns the result into a simple **0-100 score**.

The goal is to make a complex on-chain investigation understandable in seconds, without requiring users to manually inspect hundreds of transactions.

![crawlscan](docs/img/screen1.jpg)

### The core idea

Paste a token address. CRAWLSCAN detects the chain and the launchpad automatically and returns a verdict such as:

> **20 wallets -> 4 operators, biggest holds 38% of float (9% of supply), could move price -45% if sold**

What normally requires manual blockchain analysis is reduced to a few seconds.

### Supported chains and launchpads

| Chain               | Launchpads | Explorer links |
| ------------------- | ---------- | -------------- |
| **Robinhood Chain** | **Pons V2** (bonding curve and Uniswap V4 pools)<br>**Flap** (bonding curve, then Uniswap V2 after graduation, with optional buy and sell tax) | Robinhood explorer |
| **Solana**          | **pump.fun** (bonding curve, PumpSwap and Raydium after migration) | Solscan |

For **Flap** tokens the result also shows the bonding curve progress or the pool, the buy and sell tax and whether it goes to the dev, a price read from the curve while GeckoTerminal doesn't list the token yet, and early buyers through the curve and the pair.

**Bankr** on Robinhood Chain is in progress (see the roadmap).

## Why CRAWLSCAN is different

Most token scanners answer questions like:

* How many holders does this token have?
* How much liquidity is available?
* Is the contract verified?
* What is the current price?

Those metrics are useful, but they don't tell you **who actually controls the supply**.

CRAWLSCAN looks deeper. It analyses wallets as a network rather than treating every address as an independent holder.

```text
top holders
      |
wallet behaviour + transfers + trading history
      |
wallet relationships
      |
operator clustering
      |
real concentration + price impact
      |
0-100 verdict
```

This makes it possible to distinguish between:

**20 genuinely independent holders**

and

**20 wallets that may actually represent 4 operators.**

That distinction can completely change how a token's distribution should be read.

## How the crawlers work

The crawlers start by building the token's real holder picture directly from on-chain data.

* **Robinhood Chain**: the token's transfer history since launch is read and the holder balances are reconstructed from it. Very large histories are read in windows plus per-holder transfers, and repeat scans of the same token only read the new transfers since the last scan.
* **Solana**: the top holders are read directly from the chain, then each holder's own history is crawled up to the moment it entered the token.

In both cases bonding curves, liquidity pools, lockers, routers, tax processors and other infrastructure addresses are excluded, so the analysis focuses on actual wallets. Ownership is measured against the **real circulating float**, not against raw supply that sits locked in a curve or pool.

![crawlscan](docs/img/screen4.jpg)

### What CRAWLSCAN checks

Each top holder is analysed across several behavioural dimensions.

* **Bought vs received**: did the wallet buy on the market, or receive tokens through a transfer? Buys are recognised at the transaction level, even when they go through third-party trading bots and routers.
* **Virgin wallets**: wallets that never traded a single token before entering this one.
* **History depth**: how much trading activity a wallet had before entry.
* **Snipers**: wallets entering in the first seconds after launch, and how much of their position they still hold.
* **Deployer**: what the creator still holds and how it affects concentration.
* **Locked tokens**: tokens sent to a known locker are shown as locked, not as moved.

The biggest holders are read first, so the wallets that matter most for the verdict are always covered. If a wallet's entry cannot be read reliably, it is marked as **unread** and left out of the signals instead of being guessed.

![crawlscan](docs/img/screen2.jpg)

### How wallets are linked

Counting wallets individually is not enough. CRAWLSCAN looks for evidence that multiple addresses belong to the same operator.

**Proven links**

Observable on-chain connections:

* wallets taking part in the same buy transaction;
* tokens distributed from the same ordinary wallet;
* direct transfers between holders.

Wallets connected by proven links are merged into a single **operator**.

**Behavioural packs**

Groups of fresh wallets that:

* enter together: the same block on Robinhood Chain, neighbouring slots on Solana;
* buy near-identical amounts;
* have no trading history before the launch.

Packs are treated as **behavioural signals**, not proof of common ownership, so they carry a lower weight than proven links.

Exchanges, bridges, routers and other high-traffic addresses are never used to link wallets, so unrelated users are not glued together.

![crawlscan](docs/img/screen5.jpg)

## Verdict

All signals are combined into a single score from **0 to 100**.

**100 = cleanest distribution.**

| Signal            | What it measures |
| ----------------- | ---------------- |
| **Operator**      | How far the price could fall if the largest detected operator sold everything into the liquidity (adjusted for sell tax on tax tokens) |
| **Virgin**        | The share of virgin wallets among the top holders |
| **Transfer**      | How much of the float was received rather than bought |
| **Sniper**        | How much float early snipers still hold |
| **Concentration** | How much of the float sits with the top holders |

Hard rules cover cases where a weighted score alone would be misleading:

* an operator of **linked wallets** able to crash the price by 50% or more forces `DANGER`;
* the same applies when that holder is the **deployer**, a **fresh wallet**, or received its tokens **by transfer**;
* a **single independent holder** who bought with a trading history can still move the price in a thin pool, but on its own this caps the result at `RISKY` with the reason *one holder could move price -X% (thin liquidity)*, because one honest whale is a risk, not a rug;
* a holder that couldn't be read is never treated as evidence: the result is capped at `RISKY` and marked as such;
* detected multi-wallet operators or suspicious packs cap the result at `RISKY`;
* thin liquidity caps the result at `RISKY`;
* too few holders returns `TOO EARLY`.

> **Complex on-chain investigation -> one understandable verdict.**

<div align="center">
<img src="docs/img/scan.png" alt="CRAWLSCAN scan result" width="74%">
<img src="docs/img/mobile.jpg" alt="CRAWLSCAN scan result on mobile" width="21%">
</div>

## Price chart and probably rug

Every scan result has a price chart from GeckoTerminal, with DexScreener as a fallback. It loads separately after the verdict, so it never slows a scan down. The timeframe follows the token's age, and for pump.fun tokens that have migrated, the bonding curve history and the pool are joined into one chart. Liquidity in the header is the sum across all of the token's pools.

When the verdict is `DANGER` **and** it comes from a behavioural signal (linked wallets, fresh wallets or transfer supply), CRAWLSCAN also projects a **probably rug** level. It collects the suspicious supply held by the top holders:

* fresh wallets with no trading history;
* wallets linked into one operator;
* tokens received by transfer instead of bought;
* the launch bundle and snipers that have not sold.

Each wallet is counted once. CRAWLSCAN then estimates how far the price would fall if all of that supply were sold into the current liquidity. If the drop is 40% or more, the chart shows a red dashed arrow from the current price down to that level, labelled `probably rug -X%`, with the reasons and their share of the float below the chart.

How to read it: the arrow is not a prediction of when or whether a dump will happen. It shows how much damage the suspicious holders *could* do right now. A token that is only risky because of thin liquidity and independent whales does not get a probably rug label. The score and the verdict are not affected by the projection. The Telegram bot shows the same projection as one line.

## Early buyers

Every result also shows the first 20 buyers after launch: how many seconds after launch each one bought, how much, and what they did since (holding all, added, sold part, sold all, moved, locked or burned). Early buyers that sent their tokens to the same wallet are grouped and highlighted.

## Burns and holder rewards

The $CrawlScan token pays its holders back:

* **Burns**: every 12 hours the developer burns tokens from his own supply, sent to the dead address.
* **Daily holder reward**: once a day one holder wins 10% of the day's creator fees, **paid in ETH**. Every token is a ticket, and the chance is based on the average balance over the whole day, so buying one minute before the draw does nothing.
* **Verifiable**: the winner is derived from a Robinhood Chain block hash nobody can know in advance. Every draw, payout and burn is listed on the site with a Verify link: [crawlscan.fun/#burns](https://crawlscan.fun/#burns) and [crawlscan.fun/#winners](https://crawlscan.fun/#winners).

## Built for speed and traffic

Analysing wallets one by one would take minutes. CRAWLSCAN runs multiple wallet crawlers in parallel under a hard time budget, so a full verdict arrives in seconds while the interface streams the crawl live.

```text
Token
  |
Top holders
  |
Wallet history
  |
Trades & transfers
  |
Wallet relationships
  |
Operator detection
  |
Risk scoring
  |
Verdict
```

Every crawler move you see on the page is a real step of the scan, not a loading animation.

Under heavy traffic the scanner protects itself instead of falling over:

* a scan queue with a clear *Scanner is busy, try again in a few seconds* when it's full;
* a per-address limit on new scans, so one script can't take the scanner from everyone else;
* bounded caches and a memory guard tied to the container limit;
* the daily draw and payouts run with their own priority and are never slowed down by live scans;
* page polling for the feed and rewards is cached and paused while the tab is hidden.

## Technical architecture

CRAWLSCAN is intentionally lightweight.

* **Python 3.12** with the **standard library only**: zero runtime dependencies.
* **One adapter per chain and launchpad**: Robinhood Chain (Pons, Flap) and Solana each turn on-chain data into the same set of facts. The detectors and the scoring are shared and chain-agnostic.
* **Alchemy RPC**: read-only access to Robinhood Chain and Solana.
* **GeckoTerminal and DexScreener**: market data for the token header, with a short timeout so it never blocks a scan.
* **Transaction-level trade classification**: real buys are recognised even through bot routers and aggregators.
* **Parallel crawling** under a hard time budget, biggest holders first.
* **Transfer history cache** between scans of the same token.
* **Live event stream** from the engine to the page.
* **Automated tests** on every push.
* **No private keys**: CRAWLSCAN never signs transactions or touches funds.

> **Read the chain. Understand the wallets. Never touch the user's funds.**

## Where this is going

Today every scan is evaluated by a fixed, transparent set of rules: you can read every one of them in this repository.

The next step is to make the crawler learn from what actually happens to tokens:

* **Track record**: record every verdict and compare it with how the token played out afterwards, to measure which signals really predict a rug.
* **Operator memory**: remember operator clusters across launches, so the same wallets are recognised the next time they appear.
* **Calibration**: tune the weights and thresholds against that real-world data instead of intuition.

The long-term goal is to move from a scanner that reads blockchain data to an intelligence layer that recognises patterns across launches.

## Why this matters

A holder count is not the same thing as decentralisation.

A wallet address is not necessarily an independent participant.

A token with many holders is not automatically a token with a healthy distribution.

Instead of asking only:

> **"How many holders does this token have?"**

CRAWLSCAN asks:

> **"How many independent participants actually control the supply?"**

## Run locally

```sh
cp .env.example .env
# CRAWLER_RPC=https://robinhood-mainnet.g.alchemy.com/v2/<your-key>
# SOLANA_RPC=https://solana-mainnet.g.alchemy.com/v2/<your-key>
# SOLANA_ENABLED=true          # Solana scans are off unless this is true
# FLAP_ENABLED=true            # Flap tokens on Robinhood Chain are off unless this is true
python3 -m crawler.server
```

Open `http://localhost:8000`, or go straight to:

`http://localhost:8000/?ca=0x...` (Robinhood Chain) or `http://localhost:8000/?ca=<mint>` (Solana)

Run the tests:

```sh
python3 -m unittest discover -s tests -v
```

## Telegram bot

A private Telegram bot (Phase 15, [docs/phase-15-telegram.md](docs/phase-15-telegram.md)) runs as a webhook on the
site: no separate server. Only the Telegram user ids in `TG_ALLOWED_USERS` are served.

* Paste a token address, or `/scan <address>`: compact risk score, main warning, largest operator with wallet links,
  top holder and deployer links, and the full report link. `/watch`, `/watchlist`, `/unwatch`, `/wallet <address>`,
  `/radar`, `/status`, `/help`.
* **Alerts** on watched tokens: verdict worse, probably-rug changes, largest operator selling, early buyers exiting,
  coordinated wallets, the token reaching the radar. For fresh launches: a known suspicious deployer launching again,
  a smart crew entering. Deduplicated, with cooldowns, priorities and a per-chat hourly cap.

Setup: create a bot with @BotFather, set `TG_BOT_TOKEN`, `TG_ALLOWED_USERS` and `TG_WEBHOOK_SECRET` in Vercel,
redeploy, then call `GET /api/cron/telegram` once with the cron secret to register the webhook. For local
development without a public URL, `python3 bot/main.py` polls Telegram with the same bot code.

## Roadmap

### ✅ Shipped

* [x] **Live crawler scanner with operator clustering**

Paste any token and parallel crawlers read every top holder onchain in seconds. Wallets linked by the same buy transaction, a shared distributor or direct transfers are merged into real operators, fresh-wallet packs are flagged, and the biggest operator's dump impact on the price is turned into one clear 0-100 verdict.

* [x] **Two chains, three launchpads**

Robinhood Chain with **Pons** and **Flap**, and Solana with **pump.fun**. The chain and the launchpad are detected automatically from the address. Flap support goes further than a holder check: bonding curve progress, buy and sell tax and whether the tax goes to the dev, all before you buy.

* [x] **Probably rug early warning**

When a setup looks like a rug, the price chart shows how deep the drop could go if the suspicious supply were sold, with the exact wallets and reasons behind it.

* [x] **Early buyers**

The first 20 buyers after launch: how fast they got in, how much they bought, and whether they are still holding, already out, or quietly sending tokens to the same wallet.

* [x] **Telegram bot with live alerts**

[@CrawlScanBot](https://t.me/CrawlScanBot) scans any token in seconds. Add tokens to your Watchlist and the crawlers keep watching them for you: you get a message the moment the verdict turns `DANGER`, a rug warning appears, the biggest operator starts selling or the early buyers exit.

* [x] **$CrawlScan burns and daily holder rewards**

The developer burns tokens from his own supply every 12 hours, and every day one holder wins 10% of the creator fees, paid in ETH. Every burn, draw and payout is verifiable onchain, with the full history on the site.

* [x] **Operator memory: recording**

Every scan is now remembered: linked wallets, packs, snipers, devs and early buyers, across every token anyone scans. The scanner builds its own history of the people behind the wallets and gets smarter every day.

### 🟢 In progress

* [ ] **Bankr launchpad**
  Bankr tokens on Robinhood Chain: real price impact read from the pool itself, dev vesting shown as the dev's position, and full holder history even for the busiest tokens.

* [ ] **Premium for $CrawlScan holders**
  Priority scans when the scanner is busy, bigger watchlists with no time limit and faster alerts, unlocked by holding the token. Verification is a simple onchain action, no wallet connection required.

### 🔜 Next

* [ ] **Repeat operator detection**
  Use the operator memory in every verdict: see when the wallets in front of you were linked, bundled or dumping on previous launches.

* [ ] **Partner API**
  Let other terminals and bots plug CRAWLSCAN verdicts into their products, with keys and limits.

* [ ] **Wallet profiler**
  Paste a wallet and see its history across launches, its behaviour and the operators it belongs to.

* [ ] **More chains and launchpads**
  The same methodology, adapted to each chain's infrastructure.

* [ ] **Browser extension**
  Check a token without leaving the page where you trade it.

### 🧠 Intelligence layer

* [ ] **Track record**
  A public log of verdicts compared with what happened to each token afterwards.

### 🌐 Expansion

* [ ] **Launch radar**
  Scan new launches automatically and surface tokens with unusual or dangerous holder behaviour.

## Vision

> **A blockchain shows you wallets. It doesn't always show you the people behind them.**

CRAWLSCAN is built to close that gap: from a fast token crawler today to a network of wallet, operator and token intelligence tomorrow.

## License

[MIT](LICENSE)

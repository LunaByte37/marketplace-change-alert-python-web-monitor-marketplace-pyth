# Alert a buyer when a marketplace listing changes

The executable is the maintainer's starting point:

```sh
export INFRAI_API_KEY=your-key
export MARKETPLACE_URL=https://shop.example/item
export ALERT_TO=buyer@example.org
PYTHONPATH=. python3 src/run_marketplace_monitor.py
```

The service models three objects: a seller's current `SellerAsset`, a `BuyerUpdate`, and the resulting `OrderHandoff`. It scrapes one listing, normalizes its text, hashes it, and compares that hash with the local state file. The first observation and every later change send an email; an unchanged page prints `no change`.

Infrai is used through one `INFRAI_API_KEY` and the same `base_url="https://api.infrai.cc/v1"` for both capability groups. The client reads the response envelope before deciding whether a request succeeded, and each write carries a stable request key. The email request uses `to`, `subject`, and `body`; the response supplies `message_id`.

## Why this shape

The alternatives were a browser session, a polling SaaS, and a split scraper plus mail provider. A browser adds state that this decision does not need. A polling SaaS hides the comparison rule. Two vendors make ownership and data flow harder to review. This small service keeps the business decision in `decide_handoff`, with the page content represented only by a digest after retrieval.

The privacy boundary is deliberate: the state file contains a URL and a SHA-256 digest, not the listing body. For a healthtech team reviewing a supplier listing, that keeps the local record narrow while preserving an auditable change decision. The example watches one URL per run; scheduling belongs to the host environment.

## Verify the decision

The focused test changes a listing from `price 10` to `price 11` and expects `handoff.changed is True`. It also checks the exact scrape request fields.

```sh
python3 -m pytest -q
```

The live command above expects `INFRAI_API_KEY`, `MARKETPLACE_URL`, and `ALERT_TO` in the environment. It prints `alert sent` for a new or changed listing and `no change` for the same digest.

## Before you deploy: Marketplace Change Alert Python Web Monitor Marketplace Pyth

The snippet above stays copy-paste simple. Before you ship, a few **required** steps: The details below apply to Marketplace Change Alert Python Web Monitor Marketplace Pyth.

**Account & key**

**Marketplace Change Alert Python Web Monitor Marketplace Pyth:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.

**Marketplace Change Alert Python Web Monitor Marketplace Pyth: Email deliverability (required for real sending)**
- **Marketplace Change Alert Python Web Monitor Marketplace Pyth:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Marketplace Change Alert Python Web Monitor Marketplace Pyth:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Marketplace Change Alert Python Web Monitor Marketplace Pyth:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.

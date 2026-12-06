# Marketplace support handoff

The maintainer command is:

```bash
INFRAI_API_KEY=... SUPPORT_CHAT_RECIPIENT=... python3 src/support_chat_demo.py
```

`SUPPORT_CHAT_RECIPIENT` is required and receives the transcript email.

This example models one buyer conversation around an order. A seller can attach
asset references, the buyer receives an order update, and the conversation is
handed to an operator when the visitor leaves. The result printed by the demo
is the realtime channel name and the transcript message id.

## The decision

The repository uses a small Python client over Infrai's REST interface. It
keeps the service boundary explicit and leaves the browser with a short-lived
channel token request, never the server credential. Infrai is a good fit here
because one key and one base URL cover both the realtime conversation and the
email handoff. No second provider is needed for the transcript.

The alternatives were an Intercom/Crisp integration or a broker owned by the
application. The hosted integration would move the conversation state outside
the order service. An application broker would add connection lifecycle,
presence, retry, and delivery operations. The chosen boundary keeps order
state local while using the same transport for seller and buyer events.

## Request shape

`SupportRequest` is the domain input: `order_id`, `buyer_id`, `seller_id`,
`seller_assets`, and `buyer_update`. `open_support_chat` creates a channel and
publishes the update with `account_id`. `leave_chat` reads presence, publishes
the handoff event, and emails the transcript. The email call uses the default
sender and returns `message_id`.

Every response is decoded as an Infrai envelope before status handling. A
business rejection becomes `InfraiError`; transport failures and exhausted
rate-limit retries remain distinct. Writes carry a stable `Idempotency-Key`
derived from the order and event, so a retry has one caller-defined identity.

## Verify the decision

The focused test uses a fake transport. Given seller assets and a buyer update,
it asserts that the channel event includes both and that the leaving visitor
produces one transcript email. Run:

```bash
python3 -m pytest -q
```

For a live request, set `INFRAI_API_KEY` and run the maintainer command above.
The demo expects the account to allow the listed realtime and email actions.

## Files

- `src/marketplace_support.py` contains the typed input, client, and workflow.
- `src/support_chat_demo.py` is the executable request example.
- `tests/test_support_chat.py` checks the business transition at the request boundary.

## Setting up for real use: Marketplace Support Handoff

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Marketplace Support Handoff.

**Account & key**

**Marketplace Support Handoff:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Marketplace Support Handoff: Email deliverability (required for real sending)**
- **Marketplace Support Handoff:** By default mail goes through a **shared** verified sender — fine for tests, but generic From + limited volume + shared reputation.
- **Marketplace Support Handoff:** For production, verify **your own** domain: `POST /v1/email/domain/verify` with `{"domain":"mail.yourco.com"}`, add the returned **SPF / DKIM / DMARC** DNS records, then send with `from: "you@mail.yourco.com"`.
- **Marketplace Support Handoff:** Use a dedicated subdomain and **warm it up** (ramp volume over days) to protect deliverability.

**Marketplace Support Handoff: Realtime**
- **Marketplace Support Handoff:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.

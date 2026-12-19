# Purchases & returns

Phase 1, development branch, 2026-12-18. Lives in Shopping.

## The one rule

A return deadline is never invented. A date is stored only when it arrives with the exact words that state it (`returnByQuote`), or when she types it herself. The rule is enforced in three places: the prompt (`PURCHASE_RULES`), the server cleaner (`cleanPurchase` in `api/ai.js`) and the client (`normPurchase` in `index.html`).

## One record, whatever the source

Every source produces the same raw record, which goes through the same cleaner and the same way in.

| Field | Meaning |
|---|---|
| `merchant`, `item` | Store and what was bought. At least one is required. |
| `total`, `currency` | Amount paid as a plain number string, and the symbol or code as written. |
| `bought` | Purchase date, `YYYY-MM-DD`, or empty. |
| `order` | Order or confirmation number. Anything that looks like a card number is dropped. |
| `returnBy`, `returnByQuote` | Return date and the words that state it. Both or neither. |
| `status` | `kept`, `to_return`, `sent_back`, `refunded`. |
| `refund` | Refund amount, or empty. |

The client adds: `id`, `src` (`said`, `receipt`, later `email`), `srcRef` (a source's own id, for example a message id), `added`, `review`, `returnBySrc` (`said`, `receipt`, `email` or `you`), `remind` (`7`, `3`, `1`, `0` or `none`), `remId`, `errand`, `receipt` (true when she chose to keep a copy on her phone).

## Sources today

| Source | Path | Shape |
|---|---|---|
| Her words in Shopping (typed or spoken) | `POST /api/ai` task `purchase` | `{purchases:[record]}` |
| Her words on Today | `POST /api/ai` task `sort` | `purchases:[record]` beside the usual lists |
| A receipt, screenshot or PDF | `POST /api/document` | `purchase: record or null` |

All three end in `ingestPurchases(list, source, extra)` on the client. It cleans each record, merges a record for the same order into the existing one (filling gaps only, never overwriting what she checked), and opens a review card.

## Adding inbound email later (not built)

Nothing in phase 1 talks to Postmark and there is no account or subscription.

When it is added, an inbound webhook would:

1. Receive the email and identify the member.
2. Build a prompt from `PURCHASE_JSON` and `PURCHASE_RULES` (exported from `api/ai.js`) and the email text.
3. Clean the result with `cleanPurchase`.
4. Hand the record to the member's app with `source: 'email'` and `srcRef` set to the message id.

The client already accepts `src: 'email'`, labels the date as "from the email", and merges an emailed order confirmation with a receipt for the same order. Open questions for that phase: where records wait before the app picks them up, whether email content is stored at all, and consent wording.

## What is kept where

- Purchase records: with her other app data on her device.
- Receipt images and PDFs: read once by the document function and not stored by the server. A copy is kept only if she ticks the box, in the browser's on-device storage (`feralina-receipts`), and is removed with the purchase.

# Staging configuration checklist

Staging is every Vercel **Preview** deployment of `release/heritage-refinement`. Production is untouched by anything here.
No secret value belongs in chat, in this file or in the repository. Each value is typed straight into Vercel by the owner.

## How staging is kept apart from production (in the code)

On a Preview deployment the server:

- ignores `DATABASE_URL` and `POSTGRES_URL` (the Neon integration shares the production address with previews) and reads only `STAGING_DATABASE_URL`;
- ignores `SESSION_SECRET`, `QSTASH_TOKEN`, the two `QSTASH_*_SIGNING_KEY`s, both `VAPID_*` keys, `CRON_SECRET` and `STAN_HOOK_SECRET`, and reads only their `STAGING_` versions;
- refuses any Stripe key that does not start with `sk_test_`;
- writes its own address into links and emails, never the production address.

A missing staging value switches that feature off on staging. It never falls back to production. `tests/staging.test.mjs` proves each line above.

## Settings to add in Vercel

Vercel → project `feralina-executive-assistant` → Settings → Environment Variables. For every row choose **Preview** only, and under "Git branch" choose `release/heritage-refinement`. Never tick Production.

| Name | Needed for | Where the value comes from | Must be staging-only | New subscription |
|---|---|---|---|---|
| `STAGING_DATABASE_URL` | sign-in, trial, payments, reminders, usage limits | Neon console → New Project (name it `feralina-staging`) → Connection string, pooled | Yes. A new empty project, not a branch of production (a branch copies production data) | No. Neon free plan |
| `STAGING_SESSION_SECRET` | sign-in sessions | Any password generator: 48 or more random characters | Yes. Must differ from production | No |
| `OPENAI_API_KEY` | all AI, receipts | OpenAI platform → API keys → Create new secret key, named `feralina-staging` | A separate key is best, so it can be revoked alone. Same account | No. Usage is billed to the existing account |
| `RESEND_API_KEY` | sign-in code emails | Resend → API Keys → Create, permission "Sending access" | A separate key. Same account and sending domain | No |
| `STRIPE_SECRET_KEY` | checkout | Stripe dashboard in **Test mode** (or a Sandbox) → Developers → API keys → Secret key. Starts `sk_test_` | Yes. Test mode only; a live key is refused | No |
| `STRIPE_PRICE_ID` | checkout | Stripe Test mode → Product catalog → create the same product and price → copy the price ID (`price_...`) | Yes. A test-mode price | No |
| `STRIPE_WEBHOOK_SECRET` | payment status | Stripe Test mode → Developers → Webhooks → Add endpoint `https://<staging address>/api/billing?hook=1` → Signing secret (`whsec_...`) | Yes | No |
| `STRIPE_PORTAL_CONFIG` | manage-subscription link (optional) | Stripe Test mode → Settings → Billing → Customer portal → configuration ID | Yes | No |
| `STAGING_CRON_SECRET` | daily clean-up jobs (optional) | Any password generator | Yes | No |
| `ADMIN_EMAILS` | owner access on staging (optional) | Your own email address | No | No |

Leave these **unset** on staging for now:

- `STAGING_QSTASH_TOKEN` and signing keys: timed reminder delivery stays off on staging. Upstash issues one token per account, so a separate one means a second Upstash account (free). Reminders still save and cancel.
- `STAGING_VAPID_PUBLIC_KEY`, `STAGING_VAPID_PRIVATE_KEY`: push notifications stay off.
- `STAGING_STAN_HOOK_SECRET`: the Stan sign-up hook stays off, so no real Stan sale can reach staging.
- `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `INBOX_OPEN`: the inbox is closed and is not part of this release.

## Vercel steps for the release branch

1. Add the rows above (Preview, branch `release/heritage-refinement`).
2. Deployments → newest deployment of `release/heritage-refinement` → Redeploy, so it picks the new settings up.
3. The stable staging address is the branch address shown on that deployment (it contains `git-release-heritage-refinement`). Use that address for the Stripe webhook.
4. Settings → Deployment Protection: previews are protected by Vercel sign-in. Stripe cannot reach a protected address, so add a "Protection Bypass for Automation" secret there and append it to the webhook address as Vercel describes. Claude confirms the webhook arrives before payment testing starts.
5. Do not change the Production Branch (it stays `main`) and do not promote any preview.

## How to verify isolation before any test

1. Open `https://<staging address>/api/ai?env=1`. Expect: `"staging": true`, `"env": "preview"`, `"branch": "release/heritage-refinement"`, `"stripe": "test"`, `"sessions": "staging only"`, `"database"` a 10-character fingerprint, `"app"` the staging address.
2. In the Neon console, `feralina-staging` shows zero tables before the first staging sign-in, and the production project shows no new rows after it.
3. After release, the same address on production shows a different `"database"` fingerprint. Until then, the guarantee is the code rule above: a preview cannot read the production address at all.
4. In Stripe, every staging payment appears under Test mode only.
5. Claude checks the Vercel setting names (never the values) and reports any staging row that is also ticked for Production.

## Synthetic data only

Staging accounts use invented addresses the owner controls (for example plus-addresses of her own mailbox). Payments use Stripe's published test cards. Receipts used for AI tests are invented or the owner's own with nothing private in them. No customer record is copied into staging.

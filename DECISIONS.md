# Founder decisions

April Kensington is the final authority. This file records what she decided in her own words or by explicit yes, with the date. Design standards and their approval log stay in `DESIGN_SYSTEM.md`; this file does not repeat them.

## 2026-12-17

| Decision | Source |
|---|---|
| The velvet front page is published. | "Yes publish the velvet front page" |
| The gold key button and the rendered tile vision board are rejected. Do not use. | "I hate the 2027 life design vision board you rendered and the key. Do not use" |
| The designer card reads "Meet The Designer" with "April Kensington" below, using her real portrait (blue blazer, glasses). | Owner direction |
| The velvet sign-in waits for the last card or a tap. No timer. | "Yes wait for the last card" |
| Feature cards slide in as she scrolls, each with an app screenshot under the description. | Owner direction |
| The "For your life this week" card is removed from Today. | "This section does not make sense... remove it" |
| Nothing sits crooked on the page. No design flourishes she did not ask for. | Owner direction |
| Disclaimers live on a separate page, not on every card. In-app notes go unless legally required. | Owner direction |
| The Vision Board button goes to its $24 Stan listing. | Owner supplied the link |
| The operating directive in `docs/OPERATING_DIRECTIVE.md` is adopted. | Owner supplied it |

| The app's ground is Garden green (#E6EADB) in place of whisper blue, which felt cold after the velvet. Blue stays as a theme she can pick. This overrides the blue ground in `DESIGN_SYSTEM.md` until her new color guidance arrives. | "Please replace the whisper blue background with the green and publish that" |
| Inbox is an upgrade that is still coming. It is executive assistant work and needs Google verification first. Public and in-app wording must not promise it as part of membership. | Owner, 2026-12-17 |
| Tagline: "Less Apps. More Living." Core line: "Say it once, FERALINA handles it." Colors to come. | Owner, 2026-12-17 |
| "Yap" is retired from FERALINA's vocabulary. Voice: warm, quietly confident, intelligent, reassuring. | Owner, 2026-12-17 |

## 2026-12-18

| Decision | Source |
|---|---|
| The "Yap" replacements are published. | "1. Yes" |
| "Say it once, FERALINA handles it." and "Less Apps. More Living." go into the app and its front page, replacing "Say it once. It's handled." | "2. Yes" |
| There are no current members, so the Inbox tab is closed. Its card reads "Coming soon with subscription upgrade" for now; the CEO name is not shown until she has checked it (owner, 2026-12-18). | "No current members - so coming soon with upgrade to CEO." |
| The aprilkensington.com branch (green, new name, $24, canonical line, no "yap") is published. | "4. Yes" |

## Open conflicts waiting for her decision

| Topic | The conflict |
|---|---|
| Palette | Partly settled: the ground is green for now. The directive lists whisper blue as a core color. On 2026-12-17 she said she prefers the green for her site and finds the blue cold, and asked to see a dark direction. The app's approved palette in `DESIGN_SYSTEM.md` is unchanged. |
| Life Designer access | Whether women on the free trial get the $24 Vision Board free. A held change gives it to every signed-in client. |

## 2026-12-18, later

| Decision | Source |
|---|---|
| The Inbox card reads "Coming soon with subscription upgrade." | Owner |
| Perplexity's design pass is published for the front page only (flat card stock, hairline labels, square buttons, image slots for real textures). The Today screen part is held because app design upgrades are coming from her ChatGPT guidance. | "You can publish the website fixes sent from Perplexity. The app is getting some design upgrades" |

## 2026-12-18, heritage refinement (development branch, not published)

| Decision | Source |
|---|---|
| Phase 1 of the master implementation directive is built on `dev/heritage-refinement`: central tokens, velvet header and bottom bar, paper surfaces, typography roles, Natural Cotton ground. Nothing is published. Rollback point: `rollback/2026-12-18-before-refinement`. | "Implement the centralized design tokens, approved textures, typography, exact logo asset, velvet header, bottom navigation and reusable paper components. Work in a development branch. Preserve existing functionality." |

Open on this branch: the new tokens replace two Approved colors (sort-group "today" card and the primary button), so two checks in `tests/e2e.py` fail by design until the owner approves or rejects the new palette. Textures are stand-ins. The hare still has whiskers. Fonts are still Cormorant Garamond and Inter.

Phase 2, Today screen (same branch, not published): compact North Star banner, briefing without counts, voice capture through the browser, labeled attach row, Send protected against double taps, first three priorities with the rest one tap away. Source: "Implement the approved Today screen rendering. Prioritize the compact North Star, recessed porcelain-ivory thought capture, voice control, attachment button, Send action and prioritized daily tasks. Connect everything to existing real application data and functions." Not built: attachment previews with remove before sending, and AI-ranked priorities (the three shown are her own first three).

## 2026-12-18, approvals and asset package

| Decision | Source |
|---|---|
| The application palette (eight colors) is approved and supersedes the 2026-12-09 and 2026-12-11 application color standards. It does not replace the broader Kensington House brand palette. | "I approve the updated FERALINA application palette and compact North Star design, superseding the December 9 and December 11 application color standards." |
| The compact, expandable North Star replaces the large photo block on Today. Visions, photos and photo management are preserved. | Owner, same message |
| Priorities keep her own task order for now. AI-assisted prioritization is separate, later work and must respect her authority over her schedule. | Owner, same message |
| Attachments are previewed and removable before sending; nothing is processed before she intentionally sends. | Owner, same message |
| Voice must be tested on a physical iPhone and in Chrome before production approval. Simulated microphone tests are not sufficient evidence. Text entry must always remain. | Owner, same message |
| No production publish until she has reviewed the visuals and the open privacy and function questions. | Owner, same message |

## 2026-12-18, concierge review (development branch, not published)

Changed: the "Needs your reply" tile on Today is hidden while the inbox is closed to customers; the photo instruction shows only when a photo is waiting without a note; the AI no longer asks what her context or her own words already answer, and keeps the two most consequential questions. The 2026-12-17 decision that she asks follow-up questions is unchanged. Proposed only, not built: remembering her answers between sessions, fewer counts on Today, shorter empty states, category control on Shopping behind one tap.

## 2026-12-18, Purchases & returns, phase 1 (development branch, not published)

Built on owner direction. No Postmark account, subscription or code. The record shape and the single way in are described in `docs/PURCHASES.md` so inbound email can feed the same workflow later. Not built in phase 1: email intake, refund reminders, editing the refund amount, undo after Remove, sync of purchases between devices.

## 2026-12-18, release preparation (owner, in chat)

| Decision | Source |
|---|---|
| Do not deploy to production. | "Do not deploy to production." |
| The Life Designer entitlement change and the leftover-code cleanup are isolated on `hold/life-designer-access-and-cleanup` for later review, not discarded. The release is on `release/heritage-refinement`. | "Remove or isolate the unapproved Life Designer entitlement change and unrelated leftover-code cleanup. Preserve both in a separate branch for later review." |
| "Send" is both the visible label and the accessible name of the submission button. The paper plane stays. | "Approve \"Send\" as both the visible label and accessible name of the submission button. Retain the paper-plane icon." |
| Security response headers are to be reviewed before production. Added on the release branch and tested locally; live integrations still to be checked on staging. | Owner, same message |
| Cross-device sync of purchases is not built. Storage is documented in `docs/DATA-PURCHASES.md` with a recommendation. | Owner, same message (the message was cut off after "Do not silently") |

## 2026-12-18, device safety and data architecture (owner, in chat)

| Decision | Source |
|---|---|
| Do not deploy to production yet. | Owner |
| Start fresh also cancels her server-side reminders. | "Start fresh must also cancel the user's applicable server-side reminders." |
| Sign-out offers a clearly explained choice to clear personal information from the device. | Owner, same message |
| A signed-out visitor or a different account on the same browser must not reach the previous person's workspace. | Owner, same message |
| No silent deletion of beta tester information; destructive actions need explicit confirmation; failed deletion or reminder cancellation is reported accurately. | Owner, same message |
| No new paid infrastructure, no migration of existing data and no sensitive personal information on servers without explicit approval. | Owner, same message |
| The app must not imply that information is backed up or synchronized when it is only on the device. | Owner, same message |

Built on `release/heritage-refinement`, not published: workspace lock per account on the device, sign-out lock or clear, clear-device flow with reminder cancellation and failure reporting, truthful device-only wording. The lock hides a workspace through the app; it is not encryption. The audit and the phased proposal are in the Claude Doc "FERALINA data architecture audit and persistence proposal". Nothing from the proposal is built.


## 2026-12-18: device safety approved for release; unowned history; staging; inbox errors

| Decision | Source |
|---|---|
| The device-safety improvements are approved for inclusion in the release, subject to final testing. | "I approve the device-safety improvements for inclusion in the release, subject to final testing." |
| Historical information with no owner recorded is never assigned to the next person who signs in. It is preserved and released only on proof of ownership. | "Do not automatically assign historical personal information to the next person who signs in." |
| Phase 1 opt-in account backup and synchronization: detailed design approved, implementation not approved. | Owner, same message |
| No existing customer information is transmitted, migrated or stored in any new system without approval. | Owner, same message |
| Staging never runs against the production database. It uses a separate environment with synthetic data. | "Do not run staging tests against the production database." |
| The Gmail problem stays outside this release while the inbox is closed, and the closed feature must not keep producing errors. | Owner, same message |
| No production deployment until final founder approval. | Owner |

Built on `release/heritage-refinement`, not published:

- Unowned history is set aside on the device, locked. It opens only for a verified sign-in that matches an email saved inside it, or whose account holds its reminders on the server. Anyone else sees that it exists and nothing more. Proposed: a support release for the cases neither proof covers.
- Someone's locked information can be removed only by its owner. The earlier "Remove it from this device" control for signed-out visitors is gone, because it let anyone delete another person's information.
- Staging (Vercel preview deployments) ignores the production database address, session secret, scheduler, notification, cron and Stan secrets, and refuses a live Stripe key, even if those are shared with previews. It reads `STAGING_*` settings instead. `GET /api/ai?env=1` reports what a deployment is wired to, with nothing secret in it.
- While the inbox is closed (`INBOX_OPEN` is not `1`), a mail sync request reads no mail and logs nothing, and the app does not send one.

Open: the inbox cannot reopen until the Gmail API is enabled in the Google Cloud project that owns the sign-in client, and `INBOX_OPEN=1` is set on purpose.

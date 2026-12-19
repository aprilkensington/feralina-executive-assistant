# Where purchases and receipts are kept

Written 2026-12-19 from the code on `release/heritage-refinement`. Facts first, recommendation last.

## Why they do not sync between devices

Nothing in FERALINA's own app data syncs. Her to-dos, shopping list, people, Galaxy, wins and purchases are all saved in the browser on the device she is using. The server has no table for any of them. Purchases follow the same pattern as everything else; they were not left out by mistake.

The server stores only: membership and billing status, AI usage counts, reminders (so a notification can be sent), notification subscriptions, and inbox and mail-link data.

## Where each thing lives

| Data | Where | Tied to her account? |
|---|---|---|
| Purchase records (store, item, total, dates, status, refund) | Browser storage on the device, inside the app's main saved data (`feralina.dash.v2`) | No. Tied to the browser on that device |
| Kept receipt image or PDF | Browser database on the device (`feralina-receipts`), only if she ticked the box | No. Tied to the browser on that device |
| A receipt she sends but does not keep | Sent once to the document function to be read, held in memory until she saves the review card, then dropped | Sent with her member session; not stored by FERALINA |
| Return reminder | On the device, and on the server in the `reminders` table: reminder id, member, text, time | Yes. The text names the item, the store and the return date |
| Words she types or speaks about a purchase | Sent once to the AI function to be read | Sent with her member session; not stored by FERALINA |

The AI provider processes the receipt image and her words to read them. What the provider retains is governed by the provider's terms, not by this code.

## What happens when

| Event | Purchases | Kept receipts | Server reminder |
|---|---|---|---|
| She signs out | Stay on the device and stay visible in that browser | Stay on the device | Stays until removed or sent |
| She signs in on another device | Not there | Not there | Reminders are listed from the server, so the reminder text can appear without the purchase |
| She clears browser data, or the browser evicts storage | Gone | Gone | Stays; the notification still arrives |
| She removes a purchase | Removed | Removed | Removed |
| She changes status to Sent back or Refunded | Kept | Kept | Removed |
| She taps Start fresh in Settings | Removed | Removed (fixed 2026-12-19; before the fix the copies were left behind) | Not removed by Start fresh |
| She saves a backup file | Included in the file, unencrypted | Not included | Not included |
| She restores a backup | Restored | Not restored; the Receipt button retires itself the first time it is tapped | Unchanged |
| Her account is deleted on the server | Device copy is untouched | Device copy is untouched | All her reminders and notification subscriptions are deleted |

## How access is restricted

- On the device: by possession of the unlocked device and browser. There is no app lock, and data is not encrypted beyond what the phone itself does. Anyone using the same browser profile can read it, signed in or not.
- On the server: reminders can be added, listed or removed only with a valid member session, and every query is limited to that member.
- Across sites: other websites cannot read this storage. With the new response headers, outside scripts cannot load and the app cannot be framed.

## Known gaps

1. Signing out does not hide or clear purchases (or any other app data) on a shared device.
2. A cleared browser loses purchases silently. iPhone Safari can evict website storage after a period without use unless the app is on the Home Screen.
3. Return reminder text on the server can outlive the purchase it came from (after Start fresh or cleared data).
4. The backup file is plain text and contains purchases.
5. A phone change loses kept receipts even with a backup.

## Recommendation for cross-device sync

Do not add sync inside this release. It changes what FERALINA stores about a person, so it needs a decision and wording first. Ship phase 1 as device-only, described accurately as "on this phone", which is how the screen and the privacy line already describe it.

When it is built, the recommended design is:

1. **Opt-in.** Off by default. She turns on "Keep my purchases across my devices" and can turn it off, which deletes the server copy.
2. **Records in the existing database.** One `purchases` table: member, record id, the record, updated time, deleted flag. Every read and write limited to the signed-in member, like reminders today.
3. **Receipts in private file storage.** Never public links. Served only through a member-checked function. Deleted with the purchase.
4. **Encrypted at rest, with the option of encrypting on her device first.** Device-side encryption means FERALINA cannot read receipts at all, at the cost of losing them if she loses her passphrase. That trade-off is an owner decision.
5. **Simple merge rule.** Newest change wins per purchase; a removal is remembered so it does not come back from another device.
6. **Deletion that is complete.** Removing a purchase, turning sync off, or deleting the account removes records and files from the server, with a short documented backup-retention window.
7. **Before launch:** privacy policy update, a retention period, and legal review, since receipts can show addresses and partial card numbers.

Two smaller steps are worth doing before sync, because they close real gaps cheaply:

- Clear return reminders on the server when Start fresh is used.
- Offer "Clear this phone" at sign-out, for shared devices.

Neither has been built. Both need the owner's yes.

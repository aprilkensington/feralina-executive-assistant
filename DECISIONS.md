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

## 2026-12-18: visual release separated from new functionality

Owner: "I want to separate the approved heritage visual refinement from the new account-backup architecture and any unverified new functionality." "Prepare a minimal-risk visual release based on the current production version." "Do not deploy without my final approval."

Branch `release/visual-heritage` (not deployed) is production `483d095` plus the heritage look only:

- Included: tokens and palette, velvet header and navigation, paper surfaces, gold hare, typography, compact North Star, Today layout and hierarchy, section accents across Shopping, Inbox, Body and My Galaxy, the "Send" label, and the attachment tray (files wait for Send).
- Server functions, `vercel.json` and the privacy page are byte-for-byte production. No security headers, no purchase processing, no new AI rules.
- Switched off in the page (`REL` flags): Purchases & returns (section hidden, nothing ingested) and browser voice capture (microphone stays hidden, as in production today).
- Not included: device safety, staging guards, closed-inbox server guard, account backup. They stay on `release/heritage-refinement` (checkpoint `rollback/2026-12-18-full-candidate`) and `feature/account-backup`.

Rollback: `rollback/2026-12-18-before-refinement` is production as it stands.

Also recorded: Option A approved as the Phase 1 direction; North Star and other personal free text need separate consent; 90-day recovery period approved in principle, subject to privacy review; owner-only removal of locked workspaces approved; an email inside historical information is not proof of ownership.

## 2026-12-18: visual release approvals

| Decision | Source |
|---|---|
| The attachment preview tray stays in the visual release, subject to confirming that real file and photo submission works. | "I approve keeping the attachment preview tray, subject to confirming that actual file and photo submission works correctly." |
| The visual heritage direction is approved for release, pending the owner's physical-device review and release-readiness checks. | Owner, same message |
| Purchases & Returns, voice capture, account backup and other unverified functionality stay disabled in the visual release. | Owner, same message |
| The support-assisted recovery process is not to be built yet. A claim code and an account that predates the update do not establish ownership on their own. Locked information stays protected while options are investigated. | Owner, same message |
| Device safety ships immediately after the visual update, once live sign-in and migration behavior are verified. | Owner, same message |
| The production rollback checkpoint is preserved. No deployment without final approval. | Owner |

Review build: branch `staging/visual-heritage` (never for release) is this candidate plus the guard that cuts previews off from the production database and sessions, and `review.html` with invented sample data. `index.html` is identical on both branches.

## 2026-12-19: final corrections to the visual release

Owner approved the heritage direction after the device review, with two corrections: workouts within Body, and photography on the My Galaxy vision board. "Do not introduce unrelated functionality or redesign other sections."

- Body, Move your body: she chooses her workouts in place (the same seven as before), they are saved in `S.fit` (the store Settings and the welcome questions already use), every chosen workout keeps its links in Body, and "Change my workouts" edits them. No new tab. Members who chose before see their workouts as before.
- My Galaxy vision board: places her own pictures do not fill now show eight different photographs, never a repeat. The photographs are crops of lifestyle photographs already published on aprilkensington.com (crop only). Her own photos can be added in My Galaxy (kept in her Galaxy store on the device, up to eight) and take the first places. Pictures from her Life Designer are untouched. The Life Designer's own drawing is unchanged.
- The board is drawn only when My Galaxy is open, so its pictures do not load at app start.

Open for the owner: only eight suitable photographs exist in the published set. More, or one per Life Designer theme, needs new photography or her approval of another source.

## 2026-12-19: owner's own photographs on the vision board

Owner supplied nine images "straight from my life design" to insert. Six are on the board, crop only: door tag (caption cropped away), drive (number plate cropped away), easel, pool, portrait, shopfront. The two middle places, mostly behind the title card, keep two earlier crops (table, study). Six earlier crops were removed from the board.

Held, not used, pending the owner's answer on who holds the rights: the reading-in-bed image (appears to be a screenshot of someone else's photograph), the paper-flower pendant light (appears to be a maker's product photograph), and the "FERALINA AI Personal Assistant" graphic (shows a person other than the owner, and carries a title).

## 2026-12-19: final refinements before the visual release

Owner's eight points, recorded: (1) Shopping add field and Add button at the top, never needing a scroll. (2) All chosen workout links always in Body, with the daily rotating suggestion kept. (3) Photographic placeholders approved if varied; personal photographs and Life Designer selections preserved; placeholders are not goals. (4) Purchases & Returns stays on its development branch; when released it sits immediately beneath the Shopping add control. (5) Attachments tested on isolated staging before release, or production's behavior restored and the tray deferred. (6) Customer information survives deployment and rollback, including the cotton background. (7) Full tests and accessibility on the exact final commit, with an iPhone preview. (8) Rollback checkpoint preserved; no deployment without explicit approval of the final commit. "No additional design changes, new features or infrastructure changes are authorized for this release."

Done on `release/visual-heritage`:

- Shopping: the add form is the first thing in the list card.
- Body: every chosen workout keeps its links; one is marked "Today's suggestion" by the same day-of-month rotation production uses, and is listed first.
- Attachments: staging has no AI key, so the test could not be run. Production's behavior is restored (a chosen file or photo is read straight away, with production's hint line). The preview tray is switched off (`REL.tray`) and deferred.
- Placeholders: never saved, never counted as her pictures or goals, never sent to the AI (tested).
- `tests/rollback_check.py` opens one saved workspace in production, the candidate, production again and the candidate again.

## 2026-12-20: P1, Today capture box states (branch `fix/today-capture-states`, not deployed)

Owner's report: on her iPhone the live app answered a Send with "Your words are back in the box. Tap the plane when you're ready." Root cause on her phone is not yet confirmed (production could not be reached from the build environment, and no server errors were logged). That one line covered six different outcomes, so it could not tell her which had happened.

Owner's instruction, recorded: Ready (placeholder), Processing ("Handling it…" inside the box), Success (clear the box, brief acknowledgment, clean screen), Failure (only then give her words back, with a clear explanation), Clarification only when needed, no duplicate submissions, never report success before it is confirmed, no extra panels.

Done on the branch:

- Processing shows inside the box; the box is locked and her words stay saved underneath until the sort is saved.
- "Handled." shows in the box only after the sort has been saved on the phone, then the box returns to its placeholder. The old line with "See your updates" under the box is gone.
- Each failure says what happened and what to do: sign-in ended, daily limit, nothing to act on, the phone could not save, an error on the phone. If saving or the screen update fails, the workspace is put back exactly as it was, so nothing is half-added.
- A second tap while she is being answered sends nothing.

Open for the owner:

- When Feralina cannot be reached, production sorts on the phone and says so with a Retry. That is kept as is. Removing it (words back in the box instead) is a separate decision.
- The "Your last sort" receipt and Feralina's question cards are unchanged.
- Not verified on a real iPhone or in Safari. Tested in Chromium at phone size only.

## 2026-12-20 (later): P1 cause found from the owner's live test

Owner's screenshot gave the exact words: "Remember this hilarious pick up line my friend came up with…". The server logged no error. Replaying those words against the production build, with the AI answering that it found no tasks, gives the exact screen she saw. Cause: the sort instructions only let Feralina remember birthdays, appointments, names, numbers, addresses, dates and codes, so a note that is not a task came back empty, and the app treated an empty answer as nothing to act on and handed her words back. The same code is in the earlier production build, so this did not come from the heritage release. The AI's actual reply on her phone was not observed (successful requests are not logged, and production cannot be reached from the build environment).

Owner's instructions, recorded: no production deployment yet; keep on-phone sorting as a fallback; distinguish saved from awaiting AI; rollback must cover server-side actions such as reminders; "remember this" must be supported.

Done on `fix/today-capture-states`:

- "Remember this…" (also make a note, save this, keep this, don't let me forget) is kept whole as a note when nothing else is found in it, with or without the AI. "Remember to…" stays a task. A password, PIN, card or account number is never kept. The box says "Remembered."; a repeat says "Already remembered."
- The server's sort instructions now tell the AI to keep such a note whole and not turn it into tasks (`api/ai.js`, kind `note`).
- On-phone sort kept. When it is used the box says "Saved on this phone.", never "Handled.", and the existing quick-sort note with Retry sits with the results. There is no automatic re-send to the AI; she taps Retry.
- Reminders are sent to the server only after her sort is saved on the phone. If the sort is then rolled back, the reminder is cancelled on the server; if that cancel fails she is told, and it stays in her reminders so she can remove it.

Not covered by rollback: nothing else in a sort writes to the server (calendar links are made on the phone; purchases are switched off).

## 2026-12-20 (evening): Thought Capture & Sorting Experience brief

Owner's brief recorded in full in the conversation; built on `fix/today-capture-states`. It replaces the earlier approval of a brief "Handled." inside the box: the box now returns to its placeholder at once and the confirmation sits under the capture controls, in the same paper card.

Done:

- "Handled, [name]." with one row per real result of this submission: tasks, shopping items, reminders, dates added to Coming up, notes remembered, ideas to look at, answers. Each row opens the place and shows the new items themselves. Dismiss control. Replaced by the next send. Held in memory only, never saved, never a history.
- "Saved on this phone, [name]." when the quick sort on the phone was used, with a plain line that Feralina has not handled it yet, and Retry. Retry undoes the quick sort first and sends her words again, so nothing is saved twice; if she has changed her lists since, the old Retry is used instead.
- "Partly handled, [name]." when a reminder is saved on the phone but its notification could not be set. The app already re-sends such reminders by the same id.
- Undoing a sort now also stops the saved copy from bringing its tasks back (the save step merges tasks from the stored copy; found by the retry test).
- `tests/e2e_capture.py` holds the brief's acceptance tests and is added to the required list in `CLAUDE.md`.

Open for the owner:

- Preferences: the sort has no preferences destination. A preference she states is kept as a note and is called a note. It does not change how Feralina sorts later. A real preferences store would be a new feature.
- Ideas are shown in "Your last sort" for her to add to her Galaxy; they are not saved anywhere else, so the row says "to look at".
- A clarifying question still appears as Feralina's question card directly under the capture card, not inside the box.
- Real AI answers and a physical iPhone were not available for testing. Every AI answer in the tests is canned.

## 2026-12-20 (night): production hotfix, owner's two safeguards

Owner approved `4e3035f` for production, then added two safeguards while the build was in progress. Production was put back on `e990159` (deployment `dpl_7NMp8nozab2jUjceyoMZz4JzhgwW`) before the new build took traffic decisions further, and held there.

- Safeguard 1, notes survive rollback: passed. A note written by the candidate is still there, and still found by "Ask what you told her", after going back to the production build, sorting there, and returning.
- Safeguard 2, no false Handled when part was missed: failed on `4e3035f`. "Remember this: … Call the dentist and buy stamps", with the AI returning the tasks and ignoring the note, showed Handled with the note lost. Fixed: an explicit "remember this" is now always kept whole as a note when the AI returns none, and shown as "1 note remembered". Test added.
- Limit, stated plainly: if the AI silently drops an ordinary task that she did not ask it to remember, the app cannot know. Her words remain in her sort history ("Your last sort" and Ask what you told her).

## 2026-12-21: Core functional and UX correction (branch `fix/shopping-voice-schedule`, not deployed)

Owner's directive, recorded in the conversation: Shopping thought capture, voice capture, schedule versus tasks versus reminders, verification. Live app only; the Kensington House site is untouched.

Shopping:

- "What do you need?" capture box above the list, full width, multiline, same box, Send button, Handling state, confirmation and failure lines as Today. It uses the same sort (one system), told the words came from Shopping (`ctx.from`), so a bare list of items is shopping. Mixed words still go where they belong; their rows open Today.
- Duplicated instructions removed (the lede and the empty-state line). Empty state: "Nothing on your list yet." Affiliate note and existing list items unchanged.
- Adding one item by hand stays first in the list card, behind "Add an item yourself", category optional. This replaces the earlier decision that the plain add field sits at the top: the capture box now holds that place.
- Attachments are not offered in Shopping: the document reader returns tasks, bookings and receipts (receipts only with Purchases & returns, still off), not shopping items.

Voice:

- Still off for members (`REL.voice`). It can be switched on only away from assistant.aprilkensington.com, with `?voice=1` on a preview link (`?voice=0` turns it off again), so it can be tried on a physical iPhone without reaching members.
- Fixed on the branch: words are kept as they arrive, so Send never loses the last ones; Send while listening stops and sends exactly what is in the box, and late words never come back; leaving a screen or pressing Escape stops listening; a microphone in Shopping; a one-time line saying the phone or browser (Apple, Google) turns speech into text and nothing goes to Feralina until Send; the Purchases microphone stays hidden while Purchases is off.
- Copy corrected now: the front page said "Type or speak whatever is on your mind." It now says "Type whatever is on your mind, or use your phone keyboard's microphone." (keyboard dictation works in any text box).
- Not done: physical iPhone Safari and Home Screen app testing. Tests use a stand-in for speech recognition. Draft privacy wording is in `docs/VOICE_PRIVACY_DRAFT.md` for legal review; the live privacy policy is unchanged.

Schedule, tasks, reminders (investigation):

- A schedule destination exists: Coming up on Today (her appointments, sorted by day and time, with Add to iPhone and Google). No new section was built.
- Causes found in the code (her live AI answers were not observed):
  1. The sort instructions covered "calendar" but not "schedule". "Put jiu-jitsu on my schedule" could come back as a to-do, and the app's own clean-up only removed to-dos that mentioned a calendar or diary. So the event could land in to-dos, or in both places.
  2. The app's "today" was fixed when it opened. An installed app left open overnight sent yesterday's date with today's time, so "5 PM today" was dated yesterday and dropped out of Coming up as already past.
  3. Two different appointments with the same name on one day were treated as one (the memory check ignored the time).
  4. When Feralina could not be reached, the phone's quick sort never made appointments.
  5. "Remind me 30 minutes before jiu-jitsu": the AI is not given her schedule, so it could not know the time; nothing tied the reminder to the event.
  6. An appointment given in answer to Feralina's question ("what time?") was not saved.
- Fixed: schedule wording in the sort instructions (event, never also a to-do; ask when there is no day or time); event-tied reminders return minutes before and the event, and the phone works out the time from Coming up; a reminder whose event is not on her schedule, or whose time has passed, is not set and she is told ("Partly handled"); "today" follows the clock; dedupe keeps the same event once and different events separately; the phone's quick sort makes appointments only from clear schedule words ("call Mom at 5" stays a to-do); answers to a question can add the appointment (not covered by a test yet).
- Correction (2026-12-21, later): Coming up is open by default (`SEC_DEFAULT`); it stays folded only if she folds it. The earlier note here said it was collapsed by default, which was wrong.

Also: appointments showed "From your yap"; now "From what you told her" (existing ones too, at display). One other "yap" string remains in People editing, not touched.

Tests: `tests/e2e_shop_schedule.py` (58 checks) added to the required list. All AI answers in it are canned; none were run against the real AI or a physical iPhone.

## 2026-12-21 (later): refinements approved in principle

Owner's follow-up, same branch, not deployed:

- **Your schedule today**: today's appointments always show on Today, in time order, under "Your schedule today", above her to-dos, with the same cards as Coming up. Hidden when nothing is booked today. Coming up keeps later appointments and stays collapsible; today's are not repeated there. The confirmation says "appointment added to your schedule today" or "date added to Coming up" and each row opens the right place.
- **"Add an item yourself"** approved as optional manual entry; it stays first in the list card, one tap away.
- **Timed to-dos keep their day and time** ("call Mom at 5 PM" stays a to-do, saved with today and 17:00, the time shown beside it unless her words already say it). The AI returns `due` and `time` for tasks; when it leaves them out, the phone reads them from the task's words. Works on the phone's quick sort too.
- **Clarifying questions**: an answer that only asks a question ("what time is the dentist?") used to be treated as nothing to act on, so the question never showed. It now shows, and her answer puts the appointment on her schedule.
- **Test server**: the old local test server was not in the repo. `tests/mock/` now holds a reconstructed one: the app, the real `api/*.js`, a local Postgres (PGlite) answering the Neon HTTP protocol, the pretend iCloud server from `tests/mail.test.mjs`, and a heuristic stand-in for the AI with canned answers for the suites' fixed inputs. With it, production (cc11202) passes every browser suite with no failures, so the earlier 10 failures were the test server, not the app.
- **Vercel previews**: every preview build fails in about a second with "Resource provisioning failed", including an unchanged copy of production's code, so it is account or platform side, not this branch. Previous previews (fix/today-capture-states) built normally. Production was not redeployed. To check in the Vercel dashboard: team usage and billing limits, the project's build and deployment settings, and Vercel status.
- **Voice**: physical iPhone testing not done (no iPhone available to Claude). Voice stays off for members; the preview-only switch remains for her testing. The Shopping and schedule repairs do not depend on voice and can ship without it.

## 2026-12-19: organic search and link previews

Owner's directive and approvals, recorded: product name "FERALINA AI Assistant"; positioning "Your AI personal assistant for women"; official tagline "Less apps. More life." (supersedes "Less Apps. More Living." of 2026-12-17, including on the front page); "executive assistant" retired from public metadata and copy, with URLs and repository names kept; the champagne-gold recolor of the exact whisker-free hare approved for the share card (no regeneration or reinterpretation); canonical, sitemap, Open Graph and structured data changes approved; Google Analytics for public marketing pages only, never transmitting customer thoughts, personal or health information, tasks, receipts, photographs or workspace data. SEO work is kept apart from application engineering and deploys only with her approval.

On branch `seo/metadata` (not deployed): page-head metadata, `feralina-share-v3.jpg`, structured data, web app name, canonicals on the Life Designer and legal pages, and the front-page tagline in its two places. Nothing else in the interface is changed. No analytics code is added to this application.

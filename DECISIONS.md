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

## 2026-12-19: organic search and link previews

Owner's directive and approvals, recorded: product name "FERALINA AI Assistant"; positioning "Your AI personal assistant for women"; official tagline "Less apps. More life." (supersedes "Less Apps. More Living." of 2026-12-17, including on the front page); "executive assistant" retired from public metadata and copy, with URLs and repository names kept; the champagne-gold recolor of the exact whisker-free hare approved for the share card (no regeneration or reinterpretation); canonical, sitemap, Open Graph and structured data changes approved; Google Analytics for public marketing pages only, never transmitting customer thoughts, personal or health information, tasks, receipts, photographs or workspace data. SEO work is kept apart from application engineering and deploys only with her approval.

On branch `seo/metadata` (not deployed): page-head metadata, `feralina-share-v3.jpg`, structured data, web app name, canonicals on the Life Designer and legal pages, and the front-page tagline in its two places. Nothing else in the interface is changed. No analytics code is added to this application.

## 2026-12-22: Vision Board, Your time refinement (owner directive, development branch, not deployed)

Your time keeps its rating rows that feed her Galaxy, then adds two optional multi-select reflections, "What are you making room for?" (16 options) and "What are you ready to leave behind?" (16 options), each with her own answers, and one optional question, "What is one boundary or choice that would make more room for the life you want?". Nothing is preselected. Her choices go only into her letter (AI and offline), the envelope letter, a "Your intentions" card on the final page and the PDF. They are not sent to the Assistant hand-off, the Galaxy link or the focus list. The letter prompt treats them as data and forbids framing her as powerless, diagnosing her or telling her what to do about any relationship.

Found while verifying: the Galaxy image, lock screen and PDF downloads failed in production (an unclosed group in the Galaxy drawing broke the image). Fixed on the same branch.

## 2026-12-22 (later): Life Designer decisions and release

| Decision | Source |
|---|---|
| The Welcome (making room), Release and Boundary reflections are approved. | Owner |
| Download and Galaxy reveal repair released to production alone: `1d16080` (rollback `rollback/2026-12-22-before-life-designer-repair` at `9446353`). | Owner: "Proceed with the isolated download repair" |
| Welcome and Release are two short screens in the Your time chapter; Boundary sits with Release. | Owner |
| The six ideal-day sections become three chapters (Morning & home; Midday & evening; Love, friends & escape), each keeping both parts' prompts and writing spaces. Saved answers keep their keys; women mid-journey land on the same screen. | Owner |
| The letter is aspirational and never invents accomplishments or experiences. | Owner |
| The printable PDF is redesigned in the heritage palette with Cormorant Garamond embedded (OFL, `design/fonts/OFL.txt`), a full-width Galaxy, the whole letter and her intentions. | Owner |
| The standalone product carries "Life Designer by April Kensington" (masthead, footer, letter signature, images, PDF, vision board line, email header, page title). FERALINA's own vision board line is unchanged. | Owner |

## 2026-12-26: Life Designer 2027 wallpaper collection (owner directive; branch `dev/wallpaper-collection`, not deployed)

Built on the Cotton Cream branch. The color step offers Heritage (12), Modern (9) and Solids (24, including her original six with their ids unchanged, plus a custom main color with up to two accents and a quiet, pattern-free option). Choices are saved in her browser alongside her other answers (`look`); an earlier `color` is honored as it was and never rewritten, and `color` still travels to FERALINA exactly as before. Pattern files were cut from the two approved sheets (labels removed, about 250 to 330 px per pattern, not stretched); none are used as repeating tiles. Her palette appears as the envelope lining, a swatch on the PDF cover, a border on the vision board and lock screen, a tint on the Galaxy's sun and a ribbon on the final page.

## 2026-12-26 (later): Photographic vision board and picture meanings (owner directives; branch `dev/editorial-vision-board`, not deployed)

The Life Designer draws its own vision board (FERALINA's shared drawing is untouched): her title above, her photographs in an editorial collage with narrow gutters (1 full, 2 diptych, 3 one large and two, 4 a two-by-two grid, 5 to 8 arranged rows), her North Star and any words she confirmed below, and her palette only as a narrow surround. No tape, clips, title card, repeats or empty spaces; with no pictures the final page invites her to add some instead. Picture meanings are optional, on the Now imagine screen: she taps a picture and chooses words; library pictures may offer suggestions from their own descriptions, which count only when she taps them, and her own photographs get no suggestions because nothing looks inside them. Confirmed words are offered (never added) on the What matters most screen and go to the AI focus list and letter as her own words, not to FERALINA. No new image analysis was added. Open: the approved library has no photographs (109 illustrations); a photographic library needs supplied or licensed photography.

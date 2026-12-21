# FERALINA AI

## Creative direction: read DESIGN_SYSTEM.md first

`DESIGN_SYSTEM.md` governs every feature, interface, copy change and refinement in this repository: the Life Designer (`design/`), the Executive Assistant (`index.html`), the legal pages (`legal/`) and anything added later. Read it before starting any change, and follow it so the brand stays one coherent universe instead of slowly diluting.

- Only items marked **Approved** in `DESIGN_SYSTEM.md` are binding. Items marked **Proposed** are under evaluation. Don't apply them as rules until the owner approves them.
- If a request conflicts with an Approved standard, say so and ask the owner before proceeding. Never weaken a standard to fit a feature.
- New standards are added to `DESIGN_SYSTEM.md` as Proposed and move to Approved only with the owner's explicit approval, recorded in its approval log.

The ultimate test: a woman should find FERALINA beautiful enough to desire, intuitive enough to use without instruction, and intelligent enough that she doesn't need to spend much time using it at all.

The design rules (summary; the full table is in `DESIGN_SYSTEM.md`): quality over ornamentation; material realism over decorative effects; sophistication over stereotypes; anticipation over administration; editorial elegance without sacrificing readability; intuition over novelty; recognition over intrusion; grace over spectacle; distinctiveness over imitation; cognitive ease over feature density; immediate recognition over excessive detail; one brand universe, not multiple visual personalities.

## Working in this repo

- Run before every commit: `node tests/syntax.mjs`, `node tests/api.test.mjs`, `node tests/calendar.test.mjs`, `node tests/inbox.test.mjs`, `node tests/document.test.mjs`, `node tests/trial.test.mjs`, and the browser suites `python3 tests/e2e.py` and `python3 tests/e2e_guest_crisis.py` and `python3 tests/e2e_answers.py` and `python3 tests/e2e_trial.py` and `python3 tests/e2e_body_galaxy.py` and `python3 tests/e2e_capture.py` and `python3 tests/e2e_shop_schedule.py` against a local server. The local server is `tests/mock/server.mjs` (install once with `cd tests/mock && npm install`); `tests/mock/run.sh` runs every browser suite, each against a fresh server.
- Inspect rendered screens at phone size after any visual change; source code looking right is not enough.

## Operating directive and records

- `docs/OPERATING_DIRECTIVE.md` is the owner's operating directive (2026-12-17). Read it at the start of a session. Its roles are structured reviews, never a claim that separate people did the work.
- `DECISIONS.md` records founder decisions and open conflicts. If a request conflicts with a recorded decision, say so and ask before changing it.
- `BETA-FEEDBACK.md` holds feedback from real people only.
- Report to the owner in the directive's executive format, with severity P0 to P3, and never report a test as passed unless it was run.

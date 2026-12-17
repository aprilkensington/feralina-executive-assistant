FERALINA, your AI personal assistant (v3)

DEPLOY ON VERCEL
1. Put this folder in a GitHub repo (or drag it into a new Vercel project).
2. In Vercel > Settings > Environment Variables add:
   OPENAI_API_KEY = your OpenAI key
   RESEND_API_KEY = sends the sign-in links (without it, sign-in says it can't send)
   SESSION_SECRET = a long random string
   DATABASE_URL   = the Neon database (members, and the daily AI count)
   Optional: AI_DAILY_LIMIT (AI calls per member per UTC day, default 80),
   MEMBER_CODES with ALLOW_MEMBER_CODES=1 (backup codes; off by default).
3. Deploy. Members sign in under You > Membership with the email they joined with.
   Feralina's instructions to the AI live in api/ai.js; the app sends only her words.

JOIN_URL / PRICE_LINE (top of the script in index.html and design/index.html)
Set these to your live Stan Store product and price.

TESTS
   node tests/api.test.mjs          (API, no network)
   python3 tests/e2e.py [base_url]  (Playwright, against a local server that
                                     mocks OpenAI and Resend; also runs the
                                     contrast and target-size checks in
                                     tests/a11y.js)
   node tests/syntax.mjs            (every inline script parses)
   GitHub Actions runs syntax.mjs and api.test.mjs on every push and PR.

GMAIL REPLIES THROUGH ZAPIER (each member sets up her own)
1. In Zapier, make a new Zap.
2. Trigger: Webhooks by Zapier > Catch Hook. Copy the webhook URL.
3. In the app: You > Gmail, paste the URL, tap "Send a test".
4. In Zapier tap Test trigger, then add the action Gmail > Send Email.
   To = to, Subject = subject, Body = body. Publish.
5. Every drafted reply in Inbox now has "Send from Gmail". She shows To, Subject
   and the first lines and asks before sending. The address comes from the From
   line you pasted, and you can change it.
Full emails are never stored in the app: only sender, subject, the reason it
matters and the reply she chooses.

WHAT'S NEW IN v3
- Yap is a bubble at the top of Today with the prompt inside.
- "I don't have anything in my head" no longer breaks sorting. Filler is
  ignored, and a truly blank yap gets sentence starters to tap.
- Sorted items carry links: recipes, Pinterest, shopping, Amazon, workouts,
  maps, trip ideas. Food and fitness links are tailored to her age group
  (You > Your age group).
- "How are you, really?" check-in on Today (Overwhelmed, Frustrated, Sad,
  Anxious, Flat, Fine, actually), with small practical things to try. It also appears
  automatically when a yap sounds overwhelmed, frustrated, sad, anxious or flat.
- Galaxy: her name at the center, nine parts of life around it (Work, Money,
  Love, Friends, Family, Body, Travel, Joy, Future). Tap one to see and edit it.

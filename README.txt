FERALINA Executive Assistant (v3)

DEPLOY ON VERCEL
1. Put this folder in a GitHub repo (or drag it into a new Vercel project).
2. In Vercel > Settings > Environment Variables add:
   OPENAI_API_KEY = your OpenAI key
   MEMBER_CODES   = the member codes you send in welcome emails, comma separated
3. Deploy. Members enter their code under You > Membership to unlock sorting.
   Without a code the app still works, using simpler on-device sorting.

IN TRIAL_URL / PRICE_LINE (top of the script in index.html)
Set these to your live Stan Store product and price.

GMAIL REPLIES THROUGH ZAPIER (each member sets up her own)
1. In Zapier, make a new Zap.
2. Trigger: Webhooks by Zapier > Catch Hook. Copy the webhook URL.
3. In the app: You > Gmail, paste the URL, tap "Send a test".
4. In Zapier tap Test trigger, then add the action Gmail > Send Email.
   To = to, Subject = subject, Body = body. Publish.
5. Every drafted reply in Inbox now has "Send from Gmail" (tap twice to send).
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
  Anxious, Flat, Fine, actually), aware of her cycle phase. It also appears
  automatically when a yap sounds overwhelmed, frustrated, sad, anxious or flat.
- Galaxy: her name at the center, nine parts of life around it (Work, Money,
  Love, Friends, Family, Body, Travel, Joy, Future). Tap one to see and edit it.

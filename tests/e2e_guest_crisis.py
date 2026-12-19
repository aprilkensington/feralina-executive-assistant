"""End-to-end checks for the launch blockers (Playwright, Python).

Runs against a local server that serves this repo and api/ai.js with OpenAI and
Resend mocked (see the README of the test setup). Default: http://localhost:8790
  python3 tests/e2e.py [base_url]
Exits non-zero if any check fails. Screenshots go to $SHOTS (default /tmp/fix/shots) and,
for the Batch 2 and 3 checks, $SHOTS2 (default /tmp/fix/shots2), with a11y-results.json.
"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _fast import fast
import datetime, json, os, re, sys
from playwright.sync_api import sync_playwright

BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8790').rstrip('/')
SHOTS = os.environ.get('SHOTS', '/tmp/fix/shots')
FONTS = '/tmp/fontinject2.css'
os.makedirs(SHOTS, exist_ok=True)

MEMBER = {'name': 'April', 'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True,
          'fit': {'want': 'yes', 'goals': ['pilates']}, 'closeness': {'family': 5, 'body': 4, 'travel': 4, 'work': 1}}
JOKES = ['laundry has never once', 'scream into a pillow', 'strongly worded email', 'softest thing you own',
         '47 tabs open', 'houseplant', 'Screenshot this feeling', 'That counts as a plan', 'Quiet in there']
CYCLE_WORDS = re.compile(r'\b(cycles?|phases?|inner|spring|summer|autumn|winter|follicular|luteal)\b|ovulat|menstru', re.I)
HEALTH_KEYS = ['phase', 'phaseGoodFor', 'phaseGoEasy', 'body', 'feeling', 'allergies', 'mostOverwhelmedBy', 'cycleTracked']
GUARANTEE = "30-day mental load guarantee. If Feralina isn't reducing your mental load, email hello@aprilkensington.com within 30 days of your first payment for a full refund. No questions asked."

passed = failed = 0
def check(cond, name):
    global passed, failed
    if cond: passed += 1; print('ok   ', name)
    else: failed += 1; print('FAIL ', name)

def fonts(pg):
    if os.path.exists(FONTS):
        pg.add_style_tag(content=open(FONTS).read()); pg.wait_for_timeout(300)

def open_ea(ctx, state=None, galaxy=None):
    pg = ctx.new_page()
    pg.errors = []
    pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(BASE + '/')
    if state is not None and 'secOpen' not in state: state = {**state, 'secOpen': {'all': True}}  # every Today drawer open, so tests can reach them
    state = state if (state is not None and 'welcomeSeen' in state) else {**(state or {}), 'welcomeSeen': True}  # past the first-visit welcome unless a test asks for it
    pg.evaluate("""([s,g])=>{localStorage.clear(); if(s) localStorage.setItem('feralina.dash.v2',JSON.stringify(s)); if(g) localStorage.setItem('feralina.galaxy.v1',JSON.stringify(g));}""", [state, galaxy])
    pg.reload(); fonts(pg)
    return pg

def capture(pg, task):
    """Collect request bodies sent to /api/ai for one task."""
    bodies = []
    def on_req(r):
        if r.url.endswith('/api/ai') and r.method == 'POST':
            try:
                b = json.loads(r.post_data or '{}')
            except Exception:
                return
            if b.get('task') == task: bodies.append(b)
    pg.on('request', on_req)
    return bodies

def stored(pg, k='feralina.dash.v2'):
    return json.loads(pg.evaluate(f"localStorage.getItem('{k}')") or 'null')

def view(pg, v):
    pg.evaluate("v=>{ const b=document.querySelector(`.tab[data-go='${v}']`)||document.querySelector(`[data-go='${v}']`); b.click(); }", v)
    pg.wait_for_timeout(150)

def main_text(pg):
    return pg.evaluate("()=>document.querySelector('.app').innerText")


# A guest who has used today's free sort still gets the support card, never the paywall, when her words sound unsafe.
PHRASES = ["I want to end my life", "honestly I'd like to sleep and never wake up", "I don't see the point anymore", "thinking about ending it", "sometimes I wish I could disappear for a while", "everyone would be better off without me honestly"]
with sync_playwright() as p:
    b = fast(p.chromium.launch())
    ctx = b.new_context(viewport={'width': 430, 'height': 932})
    for ph in PHRASES:
        pg = open_ea(ctx, {'freeSortDate': __import__('datetime').date.today().isoformat(), 'known': True, 'galaxyAsked': True})
        view(pg, 'today'); pg.fill('#yapq', ph + '. also pay rent'); pg.click('#yapqgo'); pg.wait_for_timeout(700)
        sheet = pg.locator('.sheet-bg').count()
        txt = main_text(pg)
        check(sheet == 0 and '988' in txt and 'Samaritans' in txt, f'guest crisis after free sort shows support, not the paywall: {ph!r}')
        pg.close()
    # Postpartum beta test (2026-12-09): a tired guest gets help without hitting the paywall.
    TODAY = __import__('datetime').date.today().isoformat()
    pg = open_ea(ctx, {'freeSortDate': TODAY, 'known': True, 'galaxyAsked': True})
    view(pg, 'body'); pg.click('.state[data-ns="frayed"]'); pg.wait_for_timeout(200)
    check(pg.locator('.sheet-bg').count() == 0 and pg.locator('.state[data-ns="frayed"]').get_attribute('aria-pressed') == 'true', 'guest body check-in works without the paywall')
    pg.click('#feels [data-feel="overwhelmed"]'); pg.wait_for_timeout(200)
    check(pg.locator('.sheet-bg').count() == 0 and pg.locator('#feelcard .feelcard').count() == 1, 'guest feelings check-in shows its card without the paywall')
    pg.close()
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True})
    view(pg, 'today'); pg.fill('#yapq', "I'm so tired I can't think. I feel like I'm failing at everything."); pg.click('#yapqgo'); pg.wait_for_timeout(500)
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    check(pg.locator('.feelonly .feelcard').count() == 1 and not st.get('freeSortDate'), 'a feeling-only yap gets the feelings card and keeps her free sort')
    pg.close()
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True})
    pg.route('**/api/ai', lambda r: r.abort())  # the phone's own sort, as when Feralina can't be reached
    view(pg, 'today'); pg.fill('#yapq', 'Book the 8 week jabs at the paediatrician. CME paperwork due end of January. Partner away on a work trip next week. My postnatal check. Order pump parts, sterilising stuff every night'); pg.click('#yapqgo'); pg.wait_for_timeout(600)
    o = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2')).yapOut")
    allx = {x['t']: (k, x.get('area')) for k in ['today','tomorrow','week','month'] for x in o.get(k, [])}
    check(allx.get('CME paperwork due end of January', ('',))[0] == 'month', 'a deadline at the end of January goes to next month, not today')
    check(allx.get('Book the 8 week jabs at the paediatrician', ('', ''))[1] == 'family' and allx.get('My postnatal check', ('', ''))[1] == 'body', 'baby and postnatal items are not filed under Work')
    check([x['item'] for x in o.get('shopping', [])] == ['pump parts'], f"to buy keeps real items only ({[x['item'] for x in o.get('shopping', [])]})")
    pg.close()
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'noCycle': True, 'rhythmAsked': True, 'postpartum': True})
    check(not pg.locator('#rhythmsec').is_visible(), 'no invented cycle card on Today when she has no cycle')
    pg.close()
    # Appointments (2026-12-09): a guest can add her own; a member's Google calendar link fills the list and the greeting.
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True})
    pg.click('#apptaddw summary'); pg.fill('#apptadd [name=t]', 'Postnatal check'); pg.fill('#apptadd [name=time]', '23:58'); pg.click('#apptadd button')
    pg.wait_for_timeout(200)
    check(pg.locator('.sheet-bg').count() == 0 and 'Postnatal check' in pg.inner_text('#appts'), 'a guest adds an appointment without the paywall')
    pg.close()
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True})
    view(pg, 'me'); pg.fill('#calurl', 'https://evil.example.com/cal.ics'); pg.click('#calsave'); pg.wait_for_timeout(300)
    check(not pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2')).calUrl"), 'a link that is not a calendar is refused')
    pg.fill('#calurl', 'https://calendar.google.com/calendar/ical/a/private-b/basic.ics'); pg.click('#calsave'); pg.wait_for_timeout(1200)
    view(pg, 'today'); at = pg.inner_text('#appts')
    check('Pelvic floor physio' in at and 'Mum visiting' in at, 'a member\'s calendar fills Appointments')
    pg.close()
    # Cycle tracking is easy to find (owner, 2026-12-11)
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True}); view(pg, 'body')
    check(pg.locator('#cycleinvite').is_visible() and not pg.locator('#rhythmsec').is_visible(), 'with no rhythm set, Body offers to set one up')
    pg.click('#cygo'); pg.wait_for_timeout(300)
    check(pg.locator('section[data-view="rhythm"]').is_visible() and pg.locator('#trackdates').count() == 1, 'Set up my rhythm opens the rhythm page with the cycle switch')
    pg.close()
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'postpartum': True}); view(pg, 'body')
    check(pg.locator('#cycleinvite').is_hidden(), 'after a baby, no cycle invitation')
    pg.close()

    # Your wins (owner, 2026-12-10): a button, Enter saves, a running list, a cheer that changes.
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True}); view(pg, 'galaxy')
    pg.locator('#wins').scroll_into_view_if_needed()
    check(pg.locator('#wingo').is_visible() and 'Document your wins' in pg.inner_text('#wins'), 'Your wins has a Save my win button')
    pg.click('#wingo'); check(pg.locator('#cheer').is_hidden(), 'an empty win is not saved')
    pg.fill('#close', 'Booked the 8 week jabs'); pg.click('#wingo'); pg.wait_for_timeout(300)
    c1 = pg.inner_text('#cheer')
    check('Booked the 8 week jabs.' in c1 and 'first win' in c1 and '!' not in c1 and 'Booked the 8 week jabs' in pg.inner_text('#winlist') and pg.input_value('#close') == '', 'saving says her win back calmly, keeps it and clears the box')
    pg.fill('#close', 'Napped when the baby napped'); pg.keyboard.press('Enter'); pg.wait_for_timeout(300)
    check(pg.locator('#winlist li').count() == 2 and '2 wins and counting' in pg.inner_text('#wincount'), 'Enter saves too, and the count goes up')
    cheers = set()
    for i in range(6):
        pg.fill('#close', f'Small win {i}'); pg.keyboard.press('Enter'); pg.wait_for_timeout(120); cheers.add(pg.inner_text('#cheer').split('\n')[-1].split(' Your ')[0])
    check(len(cheers) >= 3, f'the words change from win to win ({len(cheers)} different)')
    check('win this week' in pg.inner_text('#cheer') and '!' not in pg.inner_text('#cheer'), 'it notes how many wins this week, with no exclamation marks')
    pg.reload(); pg.wait_for_timeout(800); view(pg, 'galaxy')
    check(len(stored(pg).get('wins', [])) == 8 and pg.locator('.winmore summary').count() == 1, 'wins are kept after a reload, older ones under See all')
    pg.evaluate("()=>{ const s=JSON.parse(localStorage.getItem('feralina.dash.v2')); s.wins.push({id:'old1',t:'Walked to the park, first time since the birth',d:'2026-10-02'}); localStorage.setItem('feralina.dash.v2',JSON.stringify(s)); }")
    pg.reload(); pg.wait_for_timeout(800); view(pg, 'galaxy')
    check('look back' in pg.inner_text('#wins').lower() and 'Walked to the park' in pg.inner_text('.lookback'), 'once a week an older win comes back to her')
    pg.click('[data-lookx]'); pg.wait_for_timeout(200)
    check(pg.locator('.lookback').count() == 0, 'she can close the look-back for the week')
    pg.evaluate("()=>{ const s=JSON.parse(localStorage.getItem('feralina.dash.v2')); s.wins=s.wins.filter(w=>w.id!=='old1'); localStorage.setItem('feralina.dash.v2',JSON.stringify(s)); }"); pg.reload(); pg.wait_for_timeout(600); view(pg, "galaxy")
    pg.locator('#winlist [data-winx]').first.click(); pg.wait_for_timeout(200)
    check(len(stored(pg)['wins']) == 7 and 'Undo' in pg.inner_text('#toast'), 'a win can be removed, with Undo')
    pg.close()

    # Running memory, reminders and call links (owner, 2026-12-10).
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True, 'shareHealth': False, 'reminders': [], 'memory': [], 'appts': []})
    view(pg, 'today'); pg.fill('#yapq', "Mum's birthday is 14 March. Dr Lee's office number is 919 555 0142, need to call about the rash. Dentist tomorrow at 3:30 with Dr Park. Remind me to call the pediatrician at 4pm")
    pg.click('#yapqgo'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .remset', timeout=8000)
    t = pg.evaluate("document.querySelector('#yapqtop').textContent+' '+document.querySelector('#yapqout').textContent")
    check('Reminder set for' in t and 'Call the pediatrician' in t, 'saying "remind me to" sets a reminder, shown in the sort')
    check('Feralina will remember' in t and 'Mum' in t, 'the sort says what Feralina will remember')
    check(pg.locator(':is(#yapqtop,#yapqout) a[href="tel:9195550142"]').count() >= 1, 'a number she gave turns "call Dr Lee" into a Call button')
    pg.fill('#recallq', "When is Mum's birthday?"); pg.click('#recallform button'); pg.wait_for_timeout(800)
    check('14 March' in pg.inner_text('#recallout') and 'You told her' in pg.inner_text('#recallout'), 'she can ask what she told Feralina, and when')
    st = stored(pg)
    check(any(b.get('md') == '03-14' for b in st.get('bdays', [])) and len(st.get('yapHist', [])) >= 1, 'birthdays are kept as yearly dates; her yaps are kept on this phone')
    view(pg, 'today'); at = pg.inner_text('#appts'); rt = pg.inner_text('#reminders')
    check('Dentist with Dr Park' in at and 'From your yap' in at, 'an appointment she yapped lands in Appointments')
    check('Call the pediatrician' in rt and 'coming soon' in rt, 'the reminder shows on Today, honest that phone notifications are coming')
    pg.click('#remaddw summary'); pg.fill('#remadd [name=t]', 'Take the bread out'); pg.fill('#remadd [name=time]', '23:59'); pg.click('#remadd button'); pg.wait_for_timeout(500)
    check('Take the bread out' in pg.inner_text('#reminders'), 'she can add a reminder by hand')
    check(pg.locator('#reminders .appt .x').first.bounding_box()['height'] >= 44, 'remove buttons are thumb-sized')
    pg.evaluate("()=>{ const s=JSON.parse(localStorage.getItem('feralina.dash.v2')); s.reminders.push({id:'due1',t:'Move the car',at:new Date(Date.now()-60000).toISOString(),sent:false,shown:false,synced:true}); localStorage.setItem('feralina.dash.v2',JSON.stringify(s)); }")
    pg.reload(); pg.wait_for_timeout(1200)
    check(pg.is_visible('#duebar') and 'Move the car' in pg.inner_text('#duebar'), 'a reminder that comes due stays on screen until she answers it')
    pg.click('#duebar [data-rsnooze]'); pg.wait_for_timeout(300)
    check(not pg.is_visible('#duebar') and 'Move the car' in pg.inner_text('#reminders'), 'Snooze 10 min puts it back in the list')
    pg.evaluate("()=>{ const s=JSON.parse(localStorage.getItem('feralina.dash.v2')); s.reminders.push({id:'due2',t:'Feed the cat',at:new Date(Date.now()-60000).toISOString(),sent:false,shown:false,synced:true}); localStorage.setItem('feralina.dash.v2',JSON.stringify(s)); }")
    pg.reload(); pg.wait_for_timeout(1200); pg.click('#duebar [data-rdone]'); pg.wait_for_timeout(300)
    check(not pg.is_visible('#duebar') and 'Feed the cat' not in pg.inner_text('#reminders'), 'Done clears it')
    # the phone's own reminder reader (when Feralina gives no list)
    view(pg, 'today'); pg.fill('#yapq', 'Remind me in an hour to pump. Remind me to ring the GP surgery at 8:30 tomorrow.'); pg.click('#yapqgo'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .remset:has-text("Pump")', timeout=8000)
    rs = pg.locator(':is(#yapqtop,#yapqout) .remset').all_inner_texts()
    check(len(rs) == 2 and any('Pump' in r for r in rs) and any('Ring the GP surgery' in r and 'tomorrow' in r for r in rs), 'two reminders, each with its own words and time (tomorrow kept): ' + ' | '.join(rs))
    view(pg, 'today'); pg.fill('#recallq', "What's the plumber's number?"); pg.click('#recallform button'); pg.wait_for_timeout(800)
    check('919' not in pg.inner_text('#recallout') and 'Tell her once' in pg.inner_text('#recallout'), 'asking for a number she never gave never returns someone else\'s')
    pg.close()
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True})
    view(pg, 'today'); pg.fill('#recallq', 'When is the dentist?', force=True); pg.evaluate("()=>document.getElementById('recallform').requestSubmit()"); pg.wait_for_timeout(300)
    check(any(x in pg.inner_text('#recallout') for x in ['Nothing here yet', 'Tell her once']), 'when she has not told Feralina, Ask says so and what to do: ' + pg.inner_text('#recallout'))
    pg.close()
    # Direct email connection (owner, 2026-12-10): one card on Inbox, iCloud with an app password, sorted by priority with labels.
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True, 'mails': [], 'mailSample': False, 'mailLinks': [], 'mailConsent': {'v': 1}})
    view(pg, 'inbox')
    check(pg.locator('#mailconnect [data-mcadd="gmail"]').is_visible() and pg.locator('#mailconnect [data-mcadd="icloud"]').is_visible(), 'Inbox shows Connect Gmail and Connect iCloud right at the top')
    pg.click('[data-mcadd="gmail"]'); pg.wait_for_timeout(500)
    check(pg.locator('#mcaddr').is_visible() and pg.locator('a[href="https://myaccount.google.com/apppasswords"]').count() == 1, 'without Google sign-in keys, Gmail falls back to an app password with a one-tap link')
    pg.click('#mccancel'); pg.click('[data-mcadd="icloud"]'); pg.wait_for_timeout(200)
    check(pg.locator('a[href="https://account.apple.com/account/manage"]').count() == 1, 'iCloud links straight to Apple to make the app password')
    pg.fill('#mcaddr', 'april@icloud.com'); pg.fill('#mcpass', 'nope-nope-nope-nope'); pg.click('#mcgo'); pg.wait_for_timeout(600)
    check('app password' in pg.inner_text('#mcerr') and pg.get_attribute('#mcerr', 'role') == 'alert' and pg.input_value('#mcaddr') == 'april@icloud.com', 'a wrong password says what to check, right under the field, and keeps what she typed')
    pg.fill('#mcpass', 'abcd-efgh-ijkl-mnop'); pg.click('#mcgo'); pg.wait_for_selector('#mails .mail', timeout=6000); pg.wait_for_timeout(400)
    t = pg.inner_text('#mails')
    check('Duke Energy' in t and 'Bill' in t and 'Mum' in t and 'Family' in t and 'pay by friday' in t.lower(), 'new iCloud mail arrives sorted: bill and family first, with what she needs to do')
    check(t.index('Duke Energy') < t.index('Mum'), 'within Today, bills come before family')
    check(pg.locator('#mails a:has-text("Open in iCloud Mail")').count() >= 1 and 'Body 1' not in pg.content(), 'each opens in iCloud Mail; the email body never reaches the app')
    pg.click('[data-mf="rest"]'); check('Anthropologie' in pg.inner_text('#mails'), 'newsletters wait under Can wait')
    pg.reload(); pg.wait_for_timeout(800); view(pg, 'inbox'); pg.wait_for_timeout(800)
    check(pg.locator('#mails .mail').count() >= 1 and pg.locator('#mailconnect .on').count() == 1, 'stays connected after a reload, with no duplicates')
    pg.click('#mcmanage'); pg.click('[data-mdis^="icloud"]'); check('Tap again' in pg.inner_text('#mailconnect') and pg.locator('#mailconnect .on').count() == 1, 'Remove asks once more first'); pg.click('[data-mdis^="icloud"]'); pg.wait_for_timeout(600)
    check(pg.locator('#mailconnect [data-mcadd="icloud"]').count() == 1, 'Remove disconnects iCloud')
    pg.close()
    # Pre-launch review B1: a member at her daily limit, or whose sign-in ended, still gets the support card.
    for status, body in [(429, '{"error":"daily_limit"}'), (401, '{"error":"not a member"}')]:
        pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True, 'shareHealth': False})
        pg.route('**/api/ai', lambda route, st=status, bd=body: route.fulfill(status=st, content_type='application/json', body=bd))
        view(pg, 'today'); pg.fill('#yapq', "I want to die, I can't do this anymore"); pg.click('#yapqgo'); pg.wait_for_timeout(800)
        txt = main_text(pg)
        check('988' in txt and 'Samaritans' in txt, f'member crisis shows support even when the AI answers {status}')
        pg.close()
    # Life Designer buttons go to the free Stan checkout (2026-12-09).
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True})
    hrefs = pg.evaluate("()=>[...document.querySelectorAll('a')].map(a=>a.href).filter(h=>/design|life-designer/i.test(h) && !/personal-assistant/.test(h))")  # the paid join link is separate
    check(hrefs and all(h.startswith('https://stan.store/aprilkensington/p/feralina-ai-the-complimentary-life-designer') for h in hrefs), f'Life Designer buttons open the Stan checkout ({hrefs})')
    pg.close()
    # A visitor's free sort is the real thing (owner, 2026-12-11): Feralina's sort with links, and no pop-up.
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'shareHealth': False})
    bodies = capture(pg, 'sort')
    pg.fill('#yapq', 'Order a present for Mum, book the dentist, buy nappies and wipes, call the bank about the card'); pg.click('#yapqgo'); pg.wait_for_timeout(2000)
    check(bodies and bodies[-1].get('guest') is True and pg.locator(':is(#yapqtop,#yapqout) .receipt').count() == 1 and pg.locator(':is(#yapqtop,#yapqout) .receipt .links a').count() > 0 and pg.locator('.sheet').count() == 0, 'a visitor sees Feralina\'s sort as a receipt, with links on her to-dos, and no pop-up')
    check(pg.locator(':is(#yapqtop,#yapqout) .guestjoin [data-joinnow]').count() == 1, 'under her sort, a calm Join Feralina card')
    pg.close()

    # From April's live sort (2026-12-09): flight rebooking, guest supplies, whole-word labels.
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True})
    pg.route('**/api/ai', lambda r: r.abort())  # the phone's own sort
    view(pg, 'today'); pg.fill('#yapq', 'Rebook Iceland Air flight today. Order more body wash for guests next week.'); pg.click('#yapqgo'); pg.wait_for_timeout(600)
    o = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2')).yapOut")
    items = {x['t']: x for k in ['today','tomorrow','week','month'] for x in o.get(k, [])}
    fl = next((x for t, x in items.items() if 'Iceland' in t), {}); bw = next((x for t, x in items.items() if 'body wash' in t), {})
    labels = [f['label'] for f in fl.get('find', [])]
    check(labels and not any(l in ('Trip ideas', 'Pinterest') for l in labels) and 'manage booking' in ' '.join(labels).lower(), f'a flight rebooking links to managing the booking ({labels})')
    check(bw.get('area') == 'family', f"supplies for guests are home, not body ({bw.get('area')})")
    bl = [f['label'] for f in bw.get('find', [])]
    check(bl and all(not l.endswith(('gues', 'gue', 'gu')) for l in bl), f'shop labels end on a whole word ({bl})')
    pg.close()
    # Add a document or photo (2026-12-09): guests see the membership sheet; a member's photo becomes tasks and appointments.
    from PIL import Image
    Image.new('RGB', (900, 1200), 'white').save('/tmp/feralina_doc_test.jpg')
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True})
    view(pg, 'today'); pg.click('section[data-view=today] .docgo[data-pick=photo]'); pg.wait_for_timeout(300)
    check(pg.locator('.sheet-bg').count() == 1, 'a guest who taps add a document sees membership')
    pg.close()
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True, 'appts': []})
    view(pg, 'today'); pg.set_input_files('#docfile', ['/tmp/feralina_doc_test.jpg']); pg.wait_for_timeout(200); pg.click('#yapqgo'); pg.wait_for_timeout(2500)
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    tasks = [x for k in ['today','tomorrow','week','month'] for x in (st.get('yapOut') or {}).get(k, [])]
    zara = next((x for x in tasks if 'Zara' in x['t']), None)
    check(zara and len(zara.get('steps') or []) == 4 and zara.get('doc') == 'Zara returns slip', 'a returns slip becomes a task with its steps, marked with where it came from')
    check(any(a['t'].startswith('Flight FI 615') and a['time'] == '08:40' and 'KX7P2Q' in a['where'] for a in st.get('appts', [])), 'a booking becomes an appointment with its reference')
    check('From Zara returns slip' in pg.evaluate("document.querySelector('#yapqtop').textContent+' '+document.querySelector('#yapqout').textContent"), 'her sort shows which document a task came from')
    st2 = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    check(any('Zara' in x['t'] and x.get('doc') == 'Zara returns slip' for x in (st2.get('later') or []) + (st2.get('moves') or [])), 'a task from a document lands on her lists, so nothing is lost')
    pg.close()
    # Document review fixes (2026-12-09): support card stays; due today goes on her moves; no duplicates; nothing-yet isn't blamed on the photo.
    import datetime as _dt
    T = _dt.date.today().isoformat()
    import shutil
    for nm in ('b', 'c', 'd'): shutil.copy('/tmp/feralina_doc_test.jpg', f'/tmp/feralina_doc_test_{nm}.jpg')
    due_today = json.dumps({'kind': 'bill', 'title': 'Water bill', 'summary': '', 'tasks': [{'t': 'Pay the water bill', 'why': 'Due today', 'due': T, 'when': 'today', 'area': 'money', 'steps': [], 'find': []}], 'appts': [], 'nothing_yet': False, 'unreadable': False})
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True, 'moves': [], 'appts': []})
    pg.route('**/api/document', lambda route: route.fulfill(status=200, content_type='application/json', body=due_today))
    view(pg, 'today'); pg.set_input_files('#docfile', ['/tmp/feralina_doc_test.jpg']); pg.wait_for_timeout(200); pg.click('#yapqgo'); pg.wait_for_timeout(1500)
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    check(any(m['t'] == 'Pay the water bill' for m in st.get('moves', [])), 'a document task due today goes straight onto her moves')
    pg.set_input_files('#docfile', ['/tmp/feralina_doc_test_b.jpg']); pg.wait_for_timeout(200); pg.click('#yapqgo'); pg.wait_for_timeout(1500)
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    n = sum(1 for k in ['today','tomorrow','week','month'] for x in st['yapOut'].get(k, []) if x['t'] == 'Pay the water bill')
    check(n == 1, f'adding the same document twice does not duplicate its task ({n})')
    pg.unroute('**/api/document'); pg.route('**/api/document', lambda route: route.fulfill(status=200, content_type='application/json', body=json.dumps({'tasks': [], 'appts': [], 'nothing_yet': True, 'unreadable': False})))
    pg.set_input_files('#docfile', ['/tmp/feralina_doc_test_c.jpg']); pg.wait_for_timeout(200); pg.click('#yapqgo'); pg.wait_for_timeout(1200)
    check(('Nothing to do in that one yet' in pg.inner_text('body') or pg.locator('.docask').count() == 1) and 'clearer photo' not in pg.inner_text('#toast'), 'nothing to do yet is not blamed on the photo')
    pg.close()
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True, 'shareHealth': False})
    view(pg, 'today'); pg.fill('#yapq', "I want to die"); pg.click('#yapqgo'); pg.wait_for_timeout(800)
    pg.set_input_files('#docfile', ['/tmp/feralina_doc_test.jpg']); pg.wait_for_timeout(200); pg.click('#yapqgo'); pg.wait_for_timeout(2500)
    check('988' in main_text(pg) and pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2')).yapOut.crisis") is True, 'adding a document never removes the support card')
    pg.close()
    # Paperclip and camera (2026-12-10): 📎 opens files (PDF), 📷 opens photos or the camera.
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True})
    view(pg, 'today'); sec = 'section[data-view=today] '
    check(pg.locator(sec + '.docgo[data-pick=file] svg').count() == 1 and pg.locator(sec + '.docgo[data-pick=photo] svg').count() == 1, 'the paperclip and photo icons are there')
    check(pg.get_attribute('#docfile', 'accept') == 'application/pdf,.pdf' and pg.get_attribute('#docphoto', 'accept') == 'image/*', 'the paperclip opens files, the camera opens photos')
    for pick, want in (('file', 'docfile'), ('photo', 'docphoto')):
        with pg.expect_file_chooser() as fc: pg.click(sec + f'.docgo[data-pick={pick}]')
        got = pg.evaluate("e=>e.id", fc.value.element.element_handle()) if hasattr(fc.value.element, 'element_handle') else pg.evaluate("e=>e.id", fc.value.element)
        check(got == want, f'tapping {pick} opens the right picker ({got})')
    with pg.expect_file_chooser() as fc: pg.click(sec + '.docgo[data-pick=photo]')
    fc.value.set_files(['/tmp/feralina_doc_test_d.jpg']); pg.wait_for_timeout(200); pg.click('#yapqgo'); pg.wait_for_timeout(2500)
    check('From Zara returns slip' in pg.evaluate("document.querySelector('#yapqtop').textContent+' '+document.querySelector('#yapqout').textContent"), 'a photo chosen with the camera button is read and sorted')
    pg.close()
    # Beta test 3 (2026-12-10): a brain dump is never sent or wiped; a note on Today is cleared; photos with no note ask what to do.
    for nm in ('e', 'f', 'g', 'h'): shutil.copy('/tmp/feralina_doc_test.jpg', f'/tmp/feralina_doc_test_{nm}.jpg')
    album = json.dumps({'kind': 'other', 'title': 'your photos', 'summary': '', 'tasks': [{'t': 'Make a photo album', 'why': 'You asked', 'due': '', 'when': 'week', 'area': 'family', 'steps': [], 'find': []}], 'appts': [], 'nothing_yet': False, 'unreadable': False})
    sent = []
    def fake(route, body=None):
        body = body or album
        sent.append(json.loads(route.request.post_data or '{}').get('note', '')); route.fulfill(status=200, content_type='application/json', body=body)
    pg = open_ea(ctx, {'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True, 'yapOut': None})
    pg.route('**/api/document', lambda route: fake(route))
    dump = 'call the GP about my wrist, rota swap with Priya for the 23rd, buy nappies size 2, thank you cards for everyone who sent gifts, chase the nursery about the waitlist, book the car in for its MOT'
    view(pg, 'today'); pg.fill('#yapq', dump)
    with pg.expect_file_chooser() as fc: pg.click('section[data-view=today] .docgo[data-pick=file]')
    fc.value.set_files(['/tmp/feralina_doc_test_e.jpg']); pg.wait_for_timeout(200); pg.click('#yapqgo'); pg.wait_for_timeout(1500)
    check(sent[-1] == '' and pg.input_value('#yapq') == dump, 'a long brain dump is never sent with a document, and stays in the box')
    pg.fill('#yapq', ''); view(pg, 'today'); pg.fill('#yapq', 'remind me to turn these into a photo album')
    with pg.expect_file_chooser() as fc: pg.click('section[data-view=today] .docgo[data-pick=photo]')
    fc.value.set_files(['/tmp/feralina_doc_test_f.jpg']); pg.wait_for_timeout(200); pg.click('#yapqgo'); pg.wait_for_timeout(1500)
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    check(sent[-1] == 'remind me to turn these into a photo album' and pg.input_value('#yapq') == '' and not (st.get('yap') or '').strip(), 'a note on Today goes with the photos and is then cleared')
    check(not pg.locator('section[data-view=today]').get_attribute('hidden') is not None, 'adding from Today keeps her on Today')
    # Attachments wait in a tray (owner, 2026-12-18): preview, remove, and nothing is read until she sends
    n0 = len(sent); pg.fill('#yapq', '')
    with pg.expect_file_chooser() as fc: pg.click('section[data-view=today] .docgo[data-pick=photo]')
    fc.value.set_files(['/tmp/feralina_doc_test_h.jpg']); pg.wait_for_timeout(900)
    tray = 'section[data-view=today] .doctray'
    check(len(sent) == n0 and pg.locator(tray + ' li img').count() == 1 and pg.locator(tray + ' [data-unstage]').count() == 1 and 'feralina_doc_test_h.jpg' in pg.inner_text(tray), 'tray: a chosen photo shows with its name and a remove button, and nothing is sent')
    box = pg.locator(tray + ' [data-unstage]').first.bounding_box()
    check(box['width'] >= 44 and box['height'] >= 44, 'tray: the remove button is a full-size target')
    pg.locator(tray + ' [data-unstage]').first.click(); pg.wait_for_timeout(300)
    check(len(sent) == n0 and pg.locator(tray).is_hidden() and 'never sent' in pg.inner_text('#toast').lower(), 'tray: removing it sends nothing and says so')
    pg.fill('#yapq', 'remind me to frame this')
    with pg.expect_file_chooser() as fc: pg.click('section[data-view=today] .docgo[data-pick=photo]')
    fc.value.set_files(['/tmp/feralina_doc_test_h.jpg']); pg.wait_for_timeout(300)
    pg.evaluate("()=>{const b=document.querySelector('#yapqgo'); b.click(); b.click();}"); pg.wait_for_timeout(1500)
    check(len(sent) == n0 + 1 and sent[-1] == 'remind me to frame this' and pg.locator(tray).is_hidden(), 'tray: Send reads it once, with her note, and the tray clears (a double tap sends once)')
    pg.unroute('**/api/document')
    pg.route('**/api/document', lambda route: fake(route, json.dumps({'kind': 'other', 'title': '', 'tasks': [], 'appts': [], 'nothing_yet': True, 'unreadable': False})))
    with pg.expect_file_chooser() as fc: pg.click('section[data-view=today] .docgo[data-pick=photo]')
    fc.value.set_files(['/tmp/feralina_doc_test_g.jpg']); pg.wait_for_timeout(200); pg.click('#yapqgo'); pg.wait_for_timeout(1200)
    check(pg.locator('.docask input').count() == 1, 'photos with no note ask what she would like done, right there')
    pg.unroute('**/api/document'); pg.route('**/api/document', lambda route: fake(route))
    pg.fill('.docask input', 'remind me to make an album'); pg.click('.docask .sendgo'); pg.wait_for_timeout(1500)
    check(sent[-1] == 'remind me to make an album' and pg.locator('.docask').count() == 0, 'she answers once and the same photos are read again, no re-picking')
    pg.close()
    b.close()
print(f"{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)

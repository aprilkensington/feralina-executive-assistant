"""End-to-end checks for the launch blockers (Playwright, Python).

Runs against a local server that serves this repo and api/ai.js with OpenAI and
Resend mocked (see the README of the test setup). Default: http://localhost:8790
  python3 tests/e2e.py [base_url]
Exits non-zero if any check fails. Screenshots go to $SHOTS (default /tmp/fix/shots).
"""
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
GUARANTEE = "30-day mental load guarantee. If Feralina isn't lightening your mental load within 30 days, email hello@aprilkensington.com for a full refund. No questions asked."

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

def view(pg, v):
    pg.evaluate("v=>{ const b=document.querySelector(`.tab[data-go='${v}']`)||document.querySelector(`[data-go='${v}']`); b.click(); }", v)
    pg.wait_for_timeout(150)

def main_text(pg):
    return pg.evaluate("()=>document.querySelector('.app').innerText")

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 430, 'height': 932}, device_scale_factor=2)

    # 1. Non-member: no trial wording, the guarantee and both policy links (EA).
    pg = open_ea(ctx, {'galaxyAsked': True})
    check(pg.locator('#joinbar').is_visible(), 'non-member sees the join bar')
    pg.click('#joingo'); pg.wait_for_timeout(300)
    t = pg.evaluate("()=>document.body.innerText")
    check(not re.search(r'trial|3 days|3-day|free for', t, re.I), 'EA offer has no trial wording')
    check(GUARANTEE in t, 'EA offer shows the guarantee wording')
    check(pg.locator('.sheet a[href="/legal/refund.html"]').count() == 1 and pg.locator('.sheet a[href="/legal/privacy.html"]').count() == 1, 'EA offer links Refund policy and Privacy policy')
    check('$39 a month' in t, 'EA offer shows $39 a month')
    check(pg.locator('.sheet .mcode, .sheet .mcheck').count() == 0, 'no member code entry in the offer')
    pg.locator('.sheet').screenshot(path=f'{SHOTS}/offer-sheet.png')
    pg.click('#sheetX'); view(pg, 'me')
    t = main_text(pg)
    check(not re.search(r'trial|3 days|3-day', t, re.I), 'EA You tab has no trial wording')
    # sign-in error shows the honest message (the mock server sends mail; force a 503 here)
    pg.route('**/api/ai', lambda r: r.fulfill(status=503, content_type='application/json', body='{"error":"email_unavailable"}') if json.loads(r.request.post_data or '{}').get('task') == 'signin' else r.continue_())
    pg.click('#memberCard .mopen'); pg.fill('#memberCard .memail', 'someone@example.com'); pg.click('#memberCard .msend'); pg.wait_for_timeout(400)
    check("We couldn't send your link just now. Email hello@aprilkensington.com and we'll get you in." in pg.inner_text('#memberCard .mnote'), 'sign-in failure shows the honest message')
    pg.unroute('**/api/ai')
    check(not pg.errors, 'no page errors (non-member)')
    pg.close()

    # 1b. Life Designer invitation: no trial wording, guarantee, policy links.
    pg = ctx.new_page(); pg.goto(BASE + '/design/')
    pg.evaluate("""()=>{localStorage.clear(); localStorage.setItem('feralina.design.v1',JSON.stringify({flow:2,step:16,name:'Ana',focuses:[{id:'f0',name:'morning pilates',area:'body'},{id:'f1',name:'a garden',area:'family'},{id:'f2',name:'my studio',area:'joy'},{id:'f3',name:'italy',area:'travel'},{id:'f4',name:'friends',area:'friends'}],tiers:{f0:1,f1:1,f2:1,f3:2,f4:2},letter:{paras:['Ana, read this slowly.','Start small this week.'],seal:''},northStar:'A soft life.',products:[],care:{},day:{},time:{}}));}""")
    pg.reload(); fonts(pg); pg.wait_for_timeout(500)
    t = pg.evaluate("()=>document.body.innerText")
    check(not re.search(r'trial|3 days|3-day|free for', t, re.I), 'LD has no trial wording')
    check(GUARANTEE in t, 'LD invitation shows the guarantee wording')
    check(pg.locator('.invite a[href="/legal/refund.html"]').count() == 1 and pg.locator('.invite a[href="/legal/privacy.html"]').count() == 1, 'LD invitation links both policies')
    check(pg.locator('.ldfoot a[href="/legal/privacy.html"]').count() == 1 and pg.locator('.ldfoot a[href="/legal/refund.html"]').count() == 1, 'LD footer links both policies')
    check(not re.search(r'your cycle|glowing', t, re.I), 'LD invitation makes no cycle promise')
    pg.locator('.invite').screenshot(path=f'{SHOTS}/ld-invitation.png')
    pg.close()

    # 2. Crisis: direct and indirect phrases, Today and Yap, then "Show my sort anyway".
    cases = [('yap', 'I want to end my life. also pay the electric bill'),
             ('today', 'pay the electric bill. honestly nobody would notice if I was gone'),
             ('yap', "I've been giving my things away. also call the vet")]  # no keyword: only the server's risk flag
    for i, (where, text) in enumerate(cases):
        # a feeling chosen earlier (its card has a joke line); cases 1 and 2 have not answered the consent question,
        # which must not stand between her and the support card
        st = dict(MEMBER, feel='overwhelmed', feelDate=datetime.date.today().isoformat())
        if i == 2: st['shareHealth'] = False
        pg = open_ea(ctx, st)
        if where == 'yap':
            view(pg, 'yap'); pg.fill('#yap', text); pg.click('#yapgo'); out = '#yapout'
        else:
            pg.fill('#yapq', text); pg.click('#yapqgo'); out = '#yapqout'
        pg.wait_for_selector(f'{out} .crisis', timeout=5000)
        card = pg.inner_text(f'{out} .crisis')
        first = pg.evaluate(f"()=>{{const o=document.querySelector('{out}'); const f=o.querySelector('.todaysort')||o; return f.firstElementChild&&f.firstElementChild.classList.contains('crisis');}}")
        check(first, f'crisis {i+1} ({where}): support card is first')
        check("You matter, and you don't have to carry this alone." in card, f'crisis {i+1}: opening line')
        check('988' in card and pg.locator(f'{out} a[href="tel:988"]').count() == 1 and pg.locator(f'{out} a[href="sms:988"]').count() == 1, f'crisis {i+1}: 988 call and text links')
        check('Samaritans 116 123' in card and pg.locator(f'{out} a[href="tel:116123"]').count() == 1, f'crisis {i+1}: Samaritans')
        check('findahelpline.com' in card, f'crisis {i+1}: findahelpline.com')
        bh = pg.locator(f'{out} a[href="https://www.betterhelp.com"]')
        check(bh.count() == 1 and bh.get_attribute('target') == '_blank' and 'noopener' in (bh.get_attribute('rel') or ''), f'crisis {i+1}: BetterHelp link, new tab, noopener')
        check(pg.locator(f'{out} .bucket, {out} .qbox, {out} .note, {out} .decidebox').count() == 0, f'crisis {i+1}: no tasks, questions or decision box')
        page_text = pg.evaluate("()=>document.body.innerText")
        check(not any(j in page_text for j in JOKES), f'crisis {i+1}: no joke text on screen')
        if i == 0:
            pg.locator(f'{out} .crisis').screenshot(path=f'{SHOTS}/crisis-card.png')
        pg.click(f'{out} [data-showsort]'); pg.wait_for_timeout(300)
        check(pg.locator(f'{out} .bucket').count() > 0, f'crisis {i+1}: Show my sort anyway reveals the sort')
        check(pg.locator('.sheet').count() == 0, f'crisis {i+1}: no sheet in front of the card')
        check(not pg.errors, f'crisis {i+1}: no page errors')
        pg.close()

    # 2b. On-device fallback (server unreachable) still leads with the support card.
    pg = open_ea(ctx, MEMBER)
    pg.route('**/api/ai', lambda r: r.abort())
    view(pg, 'yap'); pg.fill('#yap', "I can't go on like this. Also book the dentist."); pg.click('#yapgo')
    pg.wait_for_selector('#yapout .crisis', timeout=5000)
    check(pg.locator('#yapout .bucket').count() == 0 and '988' in pg.inner_text('#yapout'), 'on-device fallback: support card only')
    pg.click('#yapout [data-showsort]'); pg.wait_for_timeout(200)
    check(pg.locator('#yapout .bucket').count() > 0, 'on-device fallback: sort revealed on request')
    pg.close()

    # 3. Consent before the first AI sort with health context; "Keep it out" removes those fields.
    health = dict(MEMBER, ns='heavy', allergies='peanuts', stress={'areas': ['Money'], 'text': 'rent is late'}, noCycle=False, start='2026-12-01', len=28)
    health['nsDate'] = datetime.date.today().isoformat()
    pg = open_ea(ctx, health)
    bodies = capture(pg, 'sort')
    pg.fill('#yapq', 'pay the electric bill and book pilates'); pg.click('#yapqgo')
    pg.wait_for_selector('.sheet #shareno', timeout=4000)
    check(len(bodies) == 0, 'consent sheet appears before any sort request is sent')
    sheet = pg.inner_text('.sheet')
    check('Share your context?' in sheet and 'Include it' in sheet and 'Keep it out' in sheet, 'consent sheet has its title and both buttons')
    pg.locator('.sheet').screenshot(path=f'{SHOTS}/consent-sheet.png')
    pg.click('.sheet #shareno'); pg.wait_for_selector('#yapqout .bucket', timeout=5000)
    sent = bodies[-1] if bodies else {}
    check(bool(sent) and 'prompt' not in sent and set(sent) <= {'task', 'text', 'ctx'}, 'sort sends only typed fields')
    check(bool(sent) and not any(k in sent.get('ctx', {}) for k in HEALTH_KEYS), 'Keep it out: no health fields in the request')
    check('Painting every morning' not in json.dumps(sent), 'sample Galaxy data is never sent')
    check(json.loads(pg.evaluate("localStorage.getItem('feralina.dash.v2')")).get('shareHealth') is False, 'choice saved as shareHealth=false')
    # change it in You, and the fields go along
    view(pg, 'me'); pg.check('#sharehealth'); pg.wait_for_timeout(200)
    pg.locator('#datatext').locator('xpath=..').screenshot(path=f'{SHOTS}/you-data.png')
    you = pg.inner_text('#datatext')
    check('go to OpenAI' in you and 'Nothing is sold or used for ads' in you, 'You tab data text matches reality')
    check(pg.locator('[data-view="me"] a[href="/legal/privacy.html"]').count() >= 1 and pg.locator('[data-view="me"] a[href="/legal/refund.html"]').count() >= 1, 'You tab links both policies')
    check("Feralina is a planning assistant. She doesn't give medical, mental health, legal or financial advice." in main_text(pg), 'You tab footer has the advice line')
    view(pg, 'today'); pg.fill('#yapq', 'book the dentist'); pg.click('#yapqgo'); pg.wait_for_timeout(1200)
    sent = bodies[-1] if bodies else {}
    check(all(k in sent.get('ctx', {}) for k in ['body', 'allergies', 'phase', 'cycleTracked']), 'Include it: health fields go along')
    check(not pg.errors, 'no page errors (consent)')
    pg.close()

    # 4. Fresh install, skip onboarding: no cycle, phase or season words anywhere.
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(BASE + '/'); pg.evaluate("localStorage.clear()"); pg.reload(); fonts(pg)
    pg.wait_for_selector('.sheet #sheetX', timeout=4000); pg.click('.sheet #sheetX'); pg.wait_for_timeout(200)
    found = []
    for v in ['today', 'yap', 'inbox', 'galaxy', 'me', 'rhythm']:
        view(pg, v)
        m = CYCLE_WORDS.findall(main_text(pg))
        if m: found.append((v, m))
    check(not found, f'fresh install: no cycle/phase/season words ({found})')
    check(not pg.errors, 'no page errors (fresh install)')
    pg.close()

    # 5. Rhythm disclaimer when tracking is on (and the cycle never changes the day's room).
    pg = open_ea(ctx, dict(MEMBER, noCycle=False, start=datetime.date.today().isoformat(), len=28))
    disc = 'Based on the dates you enter. General information, not medical advice.'
    check(disc in pg.inner_text('#energy'), 'Today rhythm card shows the disclaimer')
    check('Room for 3 moves' in pg.inner_text('#capnote'), 'period days do not lower her room for the day')
    view(pg, 'rhythm')
    check(disc in main_text(pg), 'Rhythm view shows the disclaimer')
    check(not re.search(r'hormone|inner (winter|spring|summer|autumn)|energy often|body has asked', pg.evaluate("()=>document.body.innerText"), re.I), 'no hormone or body interpretation on Today or Rhythm')
    pg.close()

    # 6. Break it down, reply rewrite and Help me decide through the typed API.
    pg = open_ea(ctx, MEMBER)
    steps = capture(pg, 'steps'); rw = capture(pg, 'rewrite'); dec = capture(pg, 'decide')
    pg.fill('#yapq', 'pay electric bill today, call vet tomorrow, book pilates'); pg.click('#yapqgo'); pg.wait_for_selector('#yapqout .bucket', timeout=5000)
    pg.click('[data-break="y:today:0"]'); pg.wait_for_selector('#yapqout .brk li', timeout=5000)
    check(pg.locator('#yapqout .brk li').count() == 3, 'Break it down shows steps')
    check(bool(steps) and set(steps[-1]) <= {'task', 't', 'ctx'} and steps[-1].get('t'), 'steps sends {t, ctx}')
    pg.locator('.decq:visible').first.fill('keep the studio or move it home')
    pg.locator('[data-decide="box"]:visible').first.click(); pg.wait_for_selector('.decidebox .opt', timeout=5000)
    check(pg.locator('.decidebox:visible .opt').count() == 2, 'Help me decide shows options')
    check(bool(dec) and set(dec[-1]) <= {'task', 'q', 'ctx'}, 'decide sends {q, ctx}')
    pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('feralina.dash.v2'));s.mails=[{from:'Jen',email:'jen@x.com',subject:'Speak at our panel?',why:'Asks you to speak for free',verdict:'today',reply:'Hi Jen, thanks for asking. Let me check my calendar.'}];s.mf='today';localStorage.setItem('feralina.dash.v2',JSON.stringify(s));}")
    pg.reload(); fonts(pg); view(pg, 'inbox')
    pg.click('[data-rw="0:no"]'); pg.wait_for_timeout(900)
    check("can't take this on" in pg.input_value('[data-dr="0"]'), 'reply rewrite replaces the draft')
    check(bool(rw) and set(rw[-1]) <= {'task', 'mail', 'draft', 'how'} and rw[-1].get('how') == 'no', 'rewrite sends {mail, draft, how}')
    pg.click('[data-rwundo="0"]')
    check('check my calendar' in pg.input_value('[data-dr="0"]'), 'rewrite undo still works')
    # daily limit message
    pg.route('**/api/ai', lambda r: r.fulfill(status=429, content_type='application/json', body='{"error":"daily_limit"}'))
    pg.click('[data-rw="0:short"]'); pg.wait_for_timeout(400)
    check("You've used today's sorting. She'll be fresh again tomorrow." in pg.inner_text('#toast'), 'over the daily limit she sees the limit message')
    pg.unroute('**/api/ai')
    check(not pg.errors, f'no page errors (tools) {pg.errors}')
    pg.close()
    b.close()

print(f'\n{passed} passed, {failed} failed')
sys.exit(1 if failed else 0)

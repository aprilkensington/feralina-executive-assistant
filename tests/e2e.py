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

def view(pg, v):
    pg.evaluate("v=>{ const b=document.querySelector(`.tab[data-go='${v}']`)||document.querySelector(`[data-go='${v}']`); b.click(); }", v)
    pg.wait_for_timeout(150)

def main_text(pg):
    return pg.evaluate("()=>document.querySelector('.app').innerText")

with sync_playwright() as p:
    b = fast(p.chromium.launch())
    ctx = b.new_context(viewport={'width': 430, 'height': 932}, device_scale_factor=2)

    # 1. Non-member: no trial wording, the guarantee and both policy links (EA).
    pg = open_ea(ctx, {'galaxyAsked': True})
    check(pg.locator('#joinbar').is_visible(), 'non-member sees the join bar')
    pg.click('#joingo'); pg.wait_for_timeout(300)
    check(pg.locator('.wsign .wemail').is_visible(), 'Start free opens the one email box (owner, 2026-12-13)')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(150); view(pg, 'me'); pg.wait_for_timeout(200)
    t = pg.inner_text('#memberCard')
    check(not re.search(r'trial|3 days|3-day|free for', t, re.I), 'EA offer has no trial wording')
    check(GUARANTEE in t, 'EA offer shows the guarantee wording')
    check(pg.locator('#memberCard a[href="/legal/refund.html"]').count() == 1 and pg.locator('#memberCard a[href="/legal/privacy.html"]').count() == 1, 'EA offer links Refund policy and Privacy policy')
    check('$29 a month' in t and 'first 100' in t, 'EA offer shows the founding member price')
    check(pg.locator('#memberCard .mcode, #memberCard .mcheck').count() == 0 and pg.locator('#memberCard .mcodebox').is_hidden(), 'no backup member code entry; the sign-in code box only appears after she asks for one')
    pg.locator('#memberCard').screenshot(path=f'{SHOTS}/offer-sheet.png')
    t = main_text(pg)
    check(not re.search(r'trial|3 days|3-day', t, re.I), 'EA You tab has no trial wording')
    # sign-in error shows the honest message (the mock server sends mail; force a 503 here)
    pg.route('**/api/ai', lambda r: r.fulfill(status=503, content_type='application/json', body='{"error":"email_unavailable"}') if json.loads(r.request.post_data or '{}').get('task') == 'signin' else r.continue_())
    pg.click('#memberCard .mopen'); pg.fill('#memberCard .memail', 'someone@example.com'); pg.click('#memberCard .msend'); pg.wait_for_timeout(400)
    check("We couldn't send your code just now. Email hello@aprilkensington.com and we'll get you in." in pg.inner_text('#memberCard .mnote'), 'sign-in failure shows the honest message')
    pg.unroute('**/api/ai'); pg.click('#memberCard .msend'); pg.wait_for_timeout(600)
    check(pg.locator('#memberCard .mcodebox').is_visible() and pg.get_attribute('#memberCard .mpin', 'autocomplete') == 'one-time-code', 'after Send, a box for the 6-digit code appears in the app (owner, 2026-12-10)')
    pg.fill('#memberCard .mpin', '000000'); pg.wait_for_timeout(600)
    check("didn\u2019t work" in pg.inner_text('#memberCard .mnote') or 'Too many' in pg.inner_text('#memberCard .mnote'), 'a wrong code says so')
    pg.unroute('**/api/ai')
    check(not pg.errors, 'no page errors (non-member)')
    pg.close()

    # 1b. Life Designer invitation: no trial wording, guarantee, policy links.
    pg = ctx.new_page(); pg.goto(BASE + '/design/')
    pg.evaluate("""()=>{localStorage.clear(); localStorage.setItem('feralina.design.v1',JSON.stringify({flow:2,step:16,name:'Ana',focuses:[{id:'f0',name:'morning pilates',area:'body'},{id:'f1',name:'a garden',area:'family'},{id:'f2',name:'my studio',area:'joy'},{id:'f3',name:'italy',area:'travel'},{id:'f4',name:'friends',area:'friends'}],tiers:{f0:1,f1:1,f2:1,f3:2,f4:2},letter:{paras:['Ana, read this slowly.','Start small this week.'],seal:''},northStar:'A soft life.',products:[],care:{},day:{},time:{}}));}""")
    pg.reload(); fonts(pg); pg.wait_for_timeout(500)
    t = pg.evaluate("()=>document.body.innerText")
    check(not re.search(r'trial|3 days|3-day', t, re.I), 'LD has no trial wording')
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
            view(pg, 'today'); pg.fill('#yapq', text); pg.click('#yapqgo'); out = ':is(#yapqtop,#yapqout)'
        else:
            pg.fill('#yapq', text); pg.click('#yapqgo'); out = ':is(#yapqtop,#yapqout)'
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
        check(pg.locator(f'{out} .bucket, {out} .qbox, {out} .qcard, {out} .note, {out} .decidebox').count() == 0, f'crisis {i+1}: no tasks, questions or decision box')
        page_text = pg.evaluate("()=>document.body.innerText")
        check(not any(j in page_text for j in JOKES), f'crisis {i+1}: no joke text on screen')
        if i == 0:
            pg.locator(f'{out} .crisis').screenshot(path=f'{SHOTS}/crisis-card.png')
        pg.click(f'{out} [data-showsort]'); pg.wait_for_timeout(300)
        # the full sort shows where she yapped (Today or Yap)
        check(pg.locator(f'{out} .bucket, {out} .rrow').count() > 0, f'crisis {i+1}: Show my sort anyway reveals the sort')
        check(pg.locator('.sheet').count() == 0, f'crisis {i+1}: no sheet in front of the card')
        check(not pg.errors, f'crisis {i+1}: no page errors')
        pg.close()

    # 2b. On-device fallback (server unreachable) still leads with the support card.
    pg = open_ea(ctx, MEMBER)
    pg.route('**/api/ai', lambda r: r.abort())
    view(pg, 'today'); pg.fill('#yapq', "I can't go on like this. Also book the dentist."); pg.click('#yapqgo')
    pg.wait_for_selector(':is(#yapqtop,#yapqout) .crisis', timeout=5000)
    check(pg.locator(':is(#yapqtop,#yapqout) .bucket').count() == 0 and '988' in pg.inner_text(':is(#yapqtop,#yapqout)'), 'on-device fallback: support card only')
    pg.click(':is(#yapqtop,#yapqout) [data-showsort]'); pg.wait_for_timeout(200)
    check(pg.locator(':is(#yapqtop,#yapqout) .rrow').count() > 0 and pg.locator(':is(#yapqtop,#yapqout) .crisis').count() == 1, 'on-device fallback: sort revealed on request, support card stays')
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
    pg.click('.sheet #shareno'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .sortsum', timeout=5000)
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
    pg.wait_for_selector('.wsign .wlook', timeout=4000); pg.keyboard.press('Escape'); pg.wait_for_timeout(200)
    found = []
    for v in ['today', 'shop', 'inbox', 'body', 'galaxy', 'me', 'rhythm']:
        view(pg, v)
        m = CYCLE_WORDS.findall(main_text(pg))
        if m: found.append((v, m))
    check(not found, f'fresh install: no cycle/phase/season words ({found})')
    check(not pg.errors, 'no page errors (fresh install)')
    pg.close()

    # 5. Rhythm notes live on the Good to know page, not on each card (owner, 2026-12-17); the cycle never changes the day's room.
    pg = open_ea(ctx, dict(MEMBER, noCycle=False, start=datetime.date.today().isoformat(), len=28))
    disc = 'Based on the dates you enter. General information, not medical advice.'
    check('medical advice' not in pg.inner_text('#energy') and 'medical advice' in open('legal/good-to-know.html').read(), 'the rhythm note is on the Good to know page, not on the Today card')
    check('start with' not in pg.inner_text('#capnote').lower(), 'period days never shrink or reorder her day')
    view(pg, 'rhythm')
    check('medical advice' not in main_text(pg), 'Rhythm view carries no note either')
    check(not re.search(r'hormone|inner (winter|spring|summer|autumn)|energy often|body has asked', pg.evaluate("()=>document.body.innerText"), re.I), 'no hormone or body interpretation on Today or Rhythm')
    pg.close()

    # 6. Break it down, reply rewrite and Help me decide through the typed API.
    pg = open_ea(ctx, MEMBER)
    steps = capture(pg, 'steps'); rw = capture(pg, 'rewrite'); dec = capture(pg, 'decide')
    pg.fill('#yapq', 'pay electric bill today, call vet tomorrow, book pilates'); pg.click('#yapqgo'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .sortsum', timeout=5000)
    # today's items are on her moves now; Break it down stays on moves
    pg.locator('#moves [data-break^="m:"]').first.click(); pg.wait_for_selector('#moves .brk li', timeout=5000)
    check(pg.locator('#moves .brk li').count() == 3, 'Break it down shows steps')
    check(bool(steps) and set(steps[-1]) <= {'task', 't', 'ctx'} and steps[-1].get('t'), 'steps sends {t, ctx}')
    view(pg, 'today')  # the full sort, with Stuck on a choice, now shows on Today
    check(pg.locator(':is(#yapqtop,#yapqout) details.sortfold').count() == 1 and not pg.evaluate("document.querySelector(':is(#yapqtop,#yapqout) details.sortfold').open") and 'you, at the center' in pg.inner_text(':is(#yapqtop,#yapqout) .sortfold summary').lower() and 'inside:' in pg.inner_text(':is(#yapqtop,#yapqout) .sortfold summary').lower(), 'Today: the extras sit under You, at the center, which says what is inside')
    check(pg.evaluate("(()=>{const f=document.querySelector(':is(#yapqtop,#yapqout) .sortfold').getBoundingClientRect().top, l=document.querySelector('[data-sec=list]').getBoundingClientRect(); return l.top<f && l.bottom<=f+1})()"), 'Today: her to-dos come before the last sort')
    pg.click(':is(#yapqtop,#yapqout) .sortfold summary'); pg.wait_for_timeout(150)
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

    # ======================= Batch 2 and 3 =======================
    SHOTS2 = os.environ.get('SHOTS2', '/tmp/fix/shots2'); os.makedirs(SHOTS2, exist_ok=True)
    A11Y = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'a11y.js')).read()
    FALLBACK = "Feralina couldn't reach her full mind just now, so this is a quick sort on your phone."
    ENDED = 'Your sign-in has ended. Send yourself a fresh link.'
    FULL = "Your phone's storage for Feralina is full. Save a backup, then clear old conversations."
    ZAPMSG = 'Sent to Zapier. Check your Gmail Sent folder to be sure.'
    AMZ = 'Some links are Amazon links. Feralina may earn a small commission.'
    M2 = dict(MEMBER, shareHealth=False, mailSample=False)
    def stored(pg, k='feralina.dash.v2'):
        return json.loads(pg.evaluate(f"localStorage.getItem('{k}')") or 'null')
    def toast_text(pg):
        return pg.inner_text('#toast')
    def route_task(pg, task, status, body='{"error":"x"}'):
        def h(r):
            try: t = json.loads(r.request.post_data or '{}').get('task')
            except Exception: t = None
            if t == task: r.fulfill(status=status, content_type='application/json', body=body)
            else: r.continue_()
        pg.route('**/api/ai', h)

    # B1. Honest failure: fallback banner and Retry; offline; 401 ends the sign-in.
    pg = open_ea(ctx, M2)
    route_task(pg, 'sort', 500)
    view(pg, 'today'); pg.fill('#yapq', 'pay the electric bill today and book pilates'); pg.click('#yapqgo')
    pg.wait_for_selector(':is(#yapqtop,#yapqout) .fallback', timeout=5000)
    check(FALLBACK in pg.inner_text(':is(#yapqtop,#yapqout) .fallback') and pg.locator(':is(#yapqtop,#yapqout) [data-retry]').count() == 1, 'fallback: calm line at the top with Retry')
    check(pg.evaluate("()=>document.querySelector('#yapqtop .todaysort').firstElementChild.classList.contains('fallback')"), 'fallback: banner is first')
    pg.locator(':is(#yapqtop,#yapqout) .fallback').screenshot(path=f'{SHOTS2}/fallback-banner.png')
    pg.unroute('**/api/ai')
    pg.click(':is(#yapqtop,#yapqout) [data-retry]'); pg.wait_for_timeout(1200)
    check(pg.locator(':is(#yapqtop,#yapqout) .fallback').count() == 0 and pg.locator(':is(#yapqtop,#yapqout) :is(.receipt,.sortsum,.qcard)').count() > 0, 'Retry brings the full sort')
    ctx.set_offline(True)
    pg.fill('#yapq', 'call the bank today'); pg.click('#yapqgo'); pg.wait_for_timeout(600)
    check(pg.locator(':is(#yapqtop,#yapqout) .fallback').count() == 1 and stored(pg)['yapOut'].get('reason') == 'offline', 'offline: quick sort with reason offline')
    ctx.set_offline(False)
    # B1a. Capture states (owner, 2026-12-20): Handling it inside the box, Handled only after saving, then a clean box; failures put her words back with one plain line.
    cap = lambda: pg.evaluate("()=>({box:document.querySelector('#yapq').value,hand:document.querySelector('#handq').innerText.trim(),on:!!document.querySelector('#todaybubble .capstate.on'),txt:(document.querySelector('#todaybubble .capstate')||{}).innerText||'',ph:document.querySelector('#yapq').placeholder,ro:document.querySelector('#yapq').readOnly})")
    sorts = []
    pg.route('**/api/ai', lambda r: (sorts.append(1) if json.loads(r.request.post_data or '{}').get('task') == 'sort' else None, pg.wait_for_timeout(1200), r.continue_()))
    pg.fill('#yapq', 'renew the passport today'); pg.click('#yapqgo'); pg.wait_for_timeout(300); c = cap()
    check(c['on'] and c['box'] == '' and c['ro'] and 'Handling it' in c['txt'] and stored(pg).get('yap') == 'renew the passport today', 'processing: Handling it shows inside the box, the box is locked and her words are still saved')
    pg.click('#yapqgo', force=True); pg.wait_for_selector('#capdone:not([hidden]) h3', timeout=8000); c = cap()
    check(pg.inner_text('#capdone h3') == 'Handled, April.' and not stored(pg).get('yap') and len(sorts) == 1, 'success: Handled shows only after the sort is saved, and a second tap adds nothing twice')
    check(not c['on'] and c['box'] == '' and c['hand'] == '' and c['ph'].startswith('Drop in any thought') and not c['ro'], 'success: the box is back to its clean placeholder at once')
    pg.unroute('**/api/ai')
    pg.route('**/api/ai', lambda r: r.fulfill(status=200, content_type='application/json', body='{"note":"","feeling":"none","risk":false,"today":[]}') if json.loads(r.request.post_data or '{}').get('task') == 'sort' else r.continue_())
    pg.fill('#yapq', 'hmm the thing from before'); pg.click('#yapqgo'); pg.wait_for_timeout(700); c = cap()
    check(c['box'] == 'hmm the thing from before' and 'anything to act on' in c['hand'] and not c['on'], 'nothing found: her words stay and she is asked for a little more, never told it was handled')
    pg.unroute('**/api/ai')
    pg.evaluate("()=>{const o=Storage.prototype.setItem; window.__fail=true; Storage.prototype.setItem=function(k,v){ if(window.__fail&&k==='feralina.dash.v2') throw new Error('QuotaExceededError'); return o.call(this,k,v); };}")
    n2 = pg.evaluate("document.querySelectorAll('#moves li.move').length")
    pg.fill('#yapq', 'renew the car registration today'); pg.click('#yapqgo'); pg.wait_for_timeout(1200); c = cap()
    check(c['box'] == 'renew the car registration today' and 'couldn\u2019t save' in c['hand'] and not c['on'] and pg.evaluate("document.querySelectorAll('#moves li.move').length") == n2, 'save failure: her words stay, she is told, and nothing half-added is left on screen')
    pg.locator('#todaybubble').screenshot(path=f'{SHOTS2}/capture-failure.png')
    pg.evaluate("window.__fail=false"); pg.fill('#yapq', '')
    route_task(pg, 'sort', 401, '{"error":"not a member"}')
    pg.fill('#yapq', 'reply to Dana'); pg.click('#yapqgo'); pg.wait_for_timeout(700)
    st = stored(pg)
    check(ENDED in toast_text(pg), '401: she sees the sign-in has ended')
    check(st.get('memberOk') is False and not st.get('session') and pg.locator('#joinbar').is_visible(), '401: membership cleared on this phone')
    view(pg, 'me')
    check(ENDED in pg.inner_text('#memberCard .mnote') and pg.locator('#memberCard .mtile').is_visible(), '401: sign-in tile open with the fresh-link note')
    check(pg.input_value('#yapq') == 'reply to Dana', '401: her words are kept')
    pg.unroute('**/api/ai'); pg.close()

    # B1b. "Remember this..." is kept whole as a note, never handed back as nothing to act on (owner's live test, 2026-12-20).
    LINE = 'Remember this hilarious pick up line my friend came up with to give your number to a fireman as a woman. Run up to the fire \u201coh no there is something on fire\u201d drop a business card sized photo of you with your number....when he picks it up you say \u201coh it was just me\u201d'
    NOTHING = '{"note":"","feeling":"none","risk":false,"today":[],"remember":[],"remind":[]}'
    sort_as = lambda pg, body: pg.route('**/api/ai', lambda r: r.fulfill(status=200, content_type='application/json', body=body) if json.loads(r.request.post_data or '{}').get('task') == 'sort' else r.continue_())
    capt = lambda pg: (pg.inner_text('#capdone h3') if pg.locator('#capdone:not([hidden]) h3').count() else '') + ' | ' + ' / '.join(pg.locator('#capdone .cdrow').all_inner_texts())
    pg = open_ea(ctx, M2); sort_as(pg, NOTHING)
    view(pg, 'today'); pg.fill('#yapq', LINE); pg.click('#yapqgo'); pg.wait_for_timeout(700)
    st = stored(pg); notes = [m for m in st.get('memory', []) if m.get('kind') == 'note']
    check(capt(pg) == 'Handled, April. | 1 note remembered' and pg.input_value('#yapq') == '' and not st.get('yap') and pg.inner_text('#handq').strip() == '', 'remember this: Handled with 1 note remembered, and her words are not handed back')
    check(len(notes) == 1 and notes[0]['t'].startswith('This hilarious pick up line') and notes[0]['t'].endswith('just me\u201d'), 'remember this: her note is kept whole, in her words')
    pg.fill('#yapq', LINE); pg.click('#yapqgo'); pg.wait_for_timeout(700)
    check(capt(pg).startswith('Already remembered, April.') and len([m for m in stored(pg).get('memory', []) if m.get('kind') == 'note']) == 1 and pg.input_value('#yapq') == '', 'remember this, twice: kept once, and she is told it is already remembered')
    pg.fill('#yapq', 'Remember my bank password is hunter2'); pg.click('#yapqgo'); pg.wait_for_timeout(700)
    check(not any('hunter2' in m.get('t', '') for m in stored(pg).get('memory', [])) and pg.input_value('#yapq') != '', 'remember this: a password is never kept in her memory')
    pg.unroute('**/api/ai'); pg.close()
    pg = open_ea(ctx, M2); pg.route('**/api/ai', lambda r: r.abort())
    view(pg, 'today'); pg.fill('#yapq', LINE); pg.click('#yapqgo'); pg.wait_for_timeout(700)
    st = stored(pg)
    check(capt(pg).startswith('Saved on this phone, April.') and 'Handled' not in pg.inner_text('#capdone') and pg.locator(':is(#yapqtop,#yapqout) .fallback').count() == 1 and pg.locator('#capdone [data-retry]').count() == 1, 'unreachable: the box says Saved on this phone, never Handled, and the quick-sort note offers Retry')
    check(len([m for m in st.get('memory', []) if m.get('kind') == 'note']) == 1 and not any('fire' in x.get('t', '').lower() for k in ('moves', 'later') for x in st.get(k, [])), 'unreachable: her note is kept and is not broken into to-dos')
    pg.close()
    # B1b2. A sort that cannot be saved leaves nothing behind on the server either: its reminder is cancelled, and she is told if that fails.
    REMIND = '{"note":"","feeling":"none","risk":false,"today":[{"t":"Call the bank","area":"money","find":[]}],"remember":[],"remind":[{"t":"Call the bank","at":"2031-12-28T15:00"}]}'
    for cancel_ok in (True, False):
        pg = open_ea(ctx, M2); sort_as(pg, REMIND); calls = []
        def remind_h(r, _q=None, cancel_ok=cancel_ok, calls=calls, pg=pg):
            k = json.loads(r.request.post_data or '{}').get('task'); calls.append(k)
            if k == 'add': pg.evaluate("window.__fail=true")
            r.fulfill(status=500 if (k == 'remove' and not cancel_ok) else 200, content_type='application/json', body='{"ok":true}')
        pg.route('**/api/remind', remind_h)
        pg.evaluate("()=>{const o=Storage.prototype.setItem; window.__fail=false; Storage.prototype.setItem=function(k,v){ if(window.__fail&&k==='feralina.dash.v2') throw new Error('QuotaExceededError'); return o.call(this,k,v); };}")
        view(pg, 'today'); calls.clear(); pg.fill('#yapq', 'remind me to call the bank on the 28th at 3pm'); pg.click('#yapqgo'); pg.wait_for_timeout(1500)
        hand = pg.inner_text('#handq')
        check([c for c in calls if c in ('add', 'remove')] == ['add', 'remove'] and pg.input_value('#yapq').startswith('remind me') and 'couldn\u2019t save' in hand, f'rollback: the reminder already on the server is cancelled (cancel {"works" if cancel_ok else "fails"})')
        check(('could not be cancelled' in hand) == (not cancel_ok), 'rollback: she is told only when a reminder could not be cancelled')
        pg.close()
    # B1c. "Add it to my calendar" becomes an appointment with calendar links, never a Today to-do.
    pg = open_ea(ctx, M2)
    view(pg, 'today'); pg.fill('#yapq', "add Ava's party on Sunday at 2pm to my calendar"); pg.click('#yapqgo'); pg.wait_for_timeout(1500)
    st = stored(pg); o = st.get('yapOut') or {}
    check(not any('calendar' in x.get('t', '').lower() for k in ['today', 'tomorrow', 'week'] for x in o.get(k, [])), 'calendar: "add to calendar" is not left as a to-do')
    check(any('party' in a.get('t', '') and a.get('time') == '14:00' for a in st.get('appts', [])), 'calendar: the party is in her appointments at 2pm')
    view(pg, 'today'); pg.wait_for_timeout(300)
    ap = pg.locator('#appts .calto a[data-calto="apple"]').first; gg = pg.locator('#appts .calto a[data-calto="google"]').first
    check(ap.count() and '/api/calendar?ics=1' in ap.get_attribute('href') and 'h=14%3A00' in ap.get_attribute('href'), 'calendar: one tap adds it to the iPhone calendar (with alerts)')
    check(gg.count() and 'calendar.google.com' in gg.get_attribute('href') and 'T140000' in gg.get_attribute('href'), 'calendar: and to Google Calendar')
    pg.close()

    # B1d. Setup after joining: one thing per screen, sourced notes, and she never loses her place.
    pg = open_ea(ctx, {**M2, 'memberSetup': False, 'guestOnboard': True, 'setup': None, 'name': 'Maya'})
    pg.reload(); pg.wait_for_timeout(900)
    check(pg.locator('#sbody #sustart').count() == 1, 'setup: a new member is welcomed into setup once')
    check('less mental load' in pg.inner_text('#sbody') and pg.locator('#sbody .orbit').count() == 1, 'setup: her at the centre, with the orbit note')
    pg.click('#sustart'); pg.wait_for_timeout(200)
    check('Weeks and Ruppanner' in pg.inner_text('#sbody') and pg.locator('[data-sumail="gmail"]').count(), 'setup: email step, with a sourced fact')
    pg.click('#suskip'); pg.wait_for_timeout(200); pg.click('#sulater'); pg.wait_for_timeout(300)
    check(pg.locator('.sheet-bg').count() == 0 and pg.locator('#setupcard').is_visible(), 'setup: Finish later closes it and leaves a card on Today')
    pg.reload(); pg.wait_for_timeout(900)
    check(pg.locator('.sheet-bg').count() == 0 and pg.locator('#setupcard').is_visible(), 'setup: it never pops up again uninvited')
    pg.click('#setupgo'); pg.wait_for_timeout(300)
    check('calendar' in pg.inner_text('#sbody').lower() and pg.locator('[data-sucal="apple"]').count(), 'setup: picks up exactly where she stopped')
    pg.click('[data-sucal="apple"]'); pg.fill('#sucalurl', 'https://example.com/cal.ics'); pg.click('#sucalgo'); pg.wait_for_timeout(200)
    check('webcal' in pg.inner_text('#sucalerr'), 'setup: a wrong calendar link gets a plain fix')
    pg.click('#suskip'); pg.wait_for_timeout(200); pg.click('#suskip, #sunext'); pg.wait_for_timeout(200)  # the phone step counts as done where it can't be done
    pg.click('[data-sustress="Work and email"]'); pg.wait_for_timeout(100); pg.click('#sunext'); pg.wait_for_timeout(200)
    check(stored(pg)['stress']['areas'] == ['Work and email'], 'setup: her overwhelm answer is kept')
    pg.click('#sufinish'); pg.wait_for_timeout(500)
    check(pg.locator('.sheet-bg').count() == 0 and stored(pg)['setup']['done'], 'setup: All set hands her straight to the yap box')
    pg.close()
    pg = open_ea(ctx, {**M2, 'memberSetup': False, 'mailConsent': {'v': 1}, 'setup': {'at': 1, 'done': False, 'offered': True, 'away': ''}})
    pg.click('#setupgo'); pg.wait_for_timeout(300); pg.click('[data-sumail="icloud"]'); pg.wait_for_timeout(400)
    check(pg.locator('#mcaddr').count() == 1 and stored(pg)['setup']['away'] == 'mail', 'setup: email connects in Inbox, and setup waits for her')
    pg.fill('#mcaddr', 'maya@icloud.com'); pg.fill('#mcpass', 'abcd-efgh-ijkl-mnop'); pg.click('#mcgo'); pg.wait_for_timeout(2600)
    check(pg.locator('#sbody').count() == 1 and 'calendar' in pg.inner_text('#sbody').lower(), 'setup: once email is in, she is back on the next step')
    pg.evaluate("fetch('/api/mail',{method:'POST',headers:{'Content-Type':'application/json','X-Member-Code':'TEST'},body:JSON.stringify({task:'disconnect',provider:'icloud'})})"); pg.wait_for_timeout(300)  # leave the test server as it was
    pg.close()

    # B1e. New-mum review (2026-12-11): a comma list that ends "I'm so tired" is still a list, and her words are never wiped.
    pg = open_ea(ctx, M2)
    view(pg, 'today'); pg.fill('#yapq', "baby has 8 week jabs tuesday 10am, pick up formula, call mum back, laundry, pay nursery invoice, I'm so tired"); pg.click('#yapqgo'); pg.wait_for_timeout(1500)
    o = stored(pg).get('yapOut') or {}
    check(not o.get('feelOnly'), 'mum review: a task list with "so tired" in it is sorted, not swapped for a feelings card')
    check(not any(x.get('item') in ('call mum back', 'laundry', 'pay nursery invoice') for x in o.get('shopping', [])), 'mum review: "call mum back" never becomes something to buy')
    pg.close()
    pg = open_ea(ctx, {**M2, 'postpartum': True})
    view(pg, 'today'); pg.fill('#yapq', "I'm so tired"); pg.click('#yapqgo'); pg.wait_for_timeout(800)
    t = pg.inner_text(':is(#yapqtop,#yapqout)') if pg.locator(':is(#yapqtop,#yapqout)').count() else pg.inner_text('body')
    check('BetterHelp' not in t and 'houseplant' not in t.lower() and 'OB, midwife or doctor' in t, 'mom review: after a baby, the feelings card points to her OB, midwife or doctor, with no joke or paid link')
    pg.close()

    # B1f. A drafted reply opens ready to send in Gmail (or her mail app), no copy and paste.
    pg = open_ea(ctx, {**M2, 'mailSample': False, 'mails': [{'from': 'Dana Hill', 'email': 'dana@example.com', 'subject': 'Saturday venue', 'verdict': 'today', 'category': 'work', 'why': 'Needs a yes by Friday', 'needs': 'Confirm Saturday', 'reply': 'Hi Dana, yes, Saturday works. See you at 10.', 'src': 'gmail', 'acct': 'me@gmail.com', 'when': 1}]})
    view(pg, 'inbox'); pg.wait_for_timeout(300)
    a = pg.locator('#mails a[data-replyopen]').first
    href = a.get_attribute('href') if a.count() else ''
    check(a.count() == 1 and 'Gmail' in a.inner_text() and 'mail.google.com/mail/?' in href and 'view=cm' in href and 'dana%40example.com' in href and 'Saturday+works' in href, 'inbox: Reply in Gmail opens her drafted reply ready to send')
    pg.close()

    # B1g. A booking screenshot says plainly what went into Coming up, with one tap into her own calendar.
    import base64 as _b64
    png = '/tmp/booking.png'; open(png, 'wb').write(_b64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='))
    pg = open_ea(ctx, M2)
    pg.set_input_files('#docphoto', png); pg.wait_for_timeout(2500)
    box = pg.locator(':is(#yapqtop,#yapqout) .docadded')
    check(box.count() == 1 and 'added to coming up' in box.inner_text().lower() and 'Flight FI 615' in box.inner_text() and box.locator('a[data-calto="apple"]').count() == 1, 'booking screenshot: a lasting note says it was added to Coming up, with Add to iPhone and Google')
    check(any('Flight FI 615' in a.get('t', '') for a in stored(pg).get('appts', [])), 'booking screenshot: the booking is in Coming up')
    pg.close()
    # B1i. Every task she hands over lands in a to-do list she can see, with a receipt and at most one timing question.
    pg = open_ea(ctx, M2)
    pg.route('**/api/ai', lambda r: r.abort())
    pg.fill('#yapq', 'Order more body wash today. Find a gift for Sarah. Rebook the flight tomorrow. Plan the spring retreat next month.'); pg.click('#yapqgo'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .receipt', timeout=5000)
    rows = pg.locator(':is(#yapqtop,#yapqout) .rrow')
    check(rows.count() == 4 and pg.locator(':is(#yapqtop,#yapqout) select.rwhere').count() == 4, 'receipt: every task she handed over, each with where it went')
    later = stored(pg).get('later', [])
    check(any('gift for Sarah' in x['t'] and x['when'] == 'week' for x in later) and any('retreat' in x['t'] and x['when'] == 'later' for x in later), 'to-dos: this week and later tasks are kept in her lists, not only in the sort')
    check(pg.locator(':is(#yapqtop,#yapqout) .askcard').count() == 1 and 'gift for sarah' in pg.inner_text(':is(#yapqtop,#yapqout) .askcard').lower(), 'timing: one question when timing matters and she did not say when')
    pg.click('[data-askw="today"]'); pg.wait_for_timeout(200)
    check(pg.locator(':is(#yapqtop,#yapqout) .askcard').count() == 0 and any('gift for Sarah' in m['t'] for m in stored(pg)['moves']), 'timing: a tap answer files the task (Today puts it on today)')
    pg.select_option(':is(#yapqtop,#yapqout) select.rwhere >> nth=0', 'later'); pg.wait_for_timeout(200)
    check(any('body wash' in x['t'] and x['when'] == 'later' for x in stored(pg).get('later', [])), 'receipt: changing where a task goes moves it')
    pg.click('[data-tab="week"]'); pg.wait_for_timeout(150)
    check(not pg.locator('#todaypane').is_visible() and pg.locator('#laterpane').is_visible(), 'to-dos: tabs show Tomorrow, This week and Later')
    pg.click('[data-tab="later"]'); pg.wait_for_timeout(150)
    pg.locator('#latermoves [data-totoday]').first.click(); pg.wait_for_timeout(200)
    check(any('body wash' in m['t'] for m in stored(pg)['moves']), 'to-dos: Move to today works')
    check(not pg.errors, f'to-dos: no page errors ({pg.errors[:1]})')
    pg.close()
    pg = open_ea(ctx, M2)
    pg.route('**/api/ai', lambda r: r.abort())
    pg.fill('#yapq', 'Rebook the flight tomorrow. I feel so overwhelmed and tired'); pg.click('#yapqgo'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .receipt', timeout=5000)
    check(pg.locator(':is(#yapqtop,#yapqout) details.feelfold').count() == 1 and pg.locator(':is(#yapqtop,#yapqout) details.feelfold').evaluate('d=>d.compareDocumentPosition(document.querySelector(":is(#yapqtop,#yapqout) .sortfold"))&4') , 'feelings: a small "You sound" card shows above You, at the center')
    pg.click(':is(#yapqtop,#yapqout) .feelfold summary'); pg.wait_for_timeout(150)
    check(pg.locator(':is(#yapqtop,#yapqout) .feelfold .feelcard').is_visible() and 'yap it all out' not in pg.inner_text(':is(#yapqtop,#yapqout) .feelfold').lower(), 'feelings: one tap opens the full card, with tips that fit right after a yap')
    check('feelings' not in pg.inner_text(':is(#yapqtop,#yapqout) .sortfold summary').lower(), 'feelings: not repeated inside You, at the center')
    check('you have a lot going on' in pg.inner_text(':is(#yapqtop,#yapqout) .feelfold summary').lower(), 'feelings: overwhelmed reads "You have a lot going on."')
    pg.close()
    pg = open_ea(ctx, M2)
    pg.route('**/api/ai', lambda r: r.abort())
    pg.fill('#yapq', 'Book the dentist next week. I closed the deal today, I am so proud of myself'); pg.click('#yapqgo'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .posfeel', timeout=5000)
    check('you sound proud' in pg.inner_text(':is(#yapqtop,#yapqout) .posfeel').lower(), 'good feelings: proud gets a warm reply')
    pg.click('[data-savewin]'); pg.wait_for_timeout(200)
    w = stored(pg).get('wins', [])
    check(w and 'proud' in w[0]['t'].lower() and 'saved to your wins' in pg.inner_text(':is(#yapqtop,#yapqout) .posfeel').lower(), 'good feelings: one tap saves her own words to Your wins')
    pg.close()
    # B1h. Today's sections are drawers: list and Coming up open, check-ins folded, and they stay as she leaves them.
    pg = open_ea(ctx, {**M2, 'secOpen': {}})
    o_ = pg.evaluate("Object.fromEntries([...document.querySelectorAll('details.secbox')].map(d=>[d.dataset.sec,d.open]))")
    check(o_.get('list') and o_.get('coming') and 'more' not in o_ and pg.evaluate("!!document.querySelector('[data-view=body] details[data-sec=checkin][open]') && !!document.querySelector('[data-view=galaxy] details[data-sec=wins][open]')"), 'drawers: to-dos and Coming up show on Today; check-in lives open in Body and wins in My world')
    pg.click('[data-sec="list"] summary', force=True); pg.wait_for_timeout(150)
    check(pg.evaluate("document.querySelector('[data-sec=list]').open"), 'drawers: Today\'s list can never be folded away')
    pk = pg.inner_text('#peek-mail').lower()
    check('tap to' in pk or 'connect your email' in pk, 'drawers: each folded tile shows one item and says a tap opens the rest')
    check('coming up' in pg.inner_text('[data-sec="coming"] summary').lower() and pg.locator('#meta-coming').text_content() != '', 'drawers: Appointments is now Coming up, and each drawer shows a one-line summary')
    was = pg.evaluate("document.querySelector('details[data-sec=mail]').open"); pg.click('[data-sec="mail"] summary'); pg.wait_for_timeout(200); pg.reload(); pg.wait_for_timeout(700)
    check(pg.evaluate("document.querySelector('details[data-sec=mail]').open") is (not was), 'drawers: a drawer she opens or folds stays that way next time')
    pg.close()

    # B2. localSort on a messy dump (server unreachable).
    DUMP = ("ok so. the Hartley proposal has to go out by Thursday 5pm and I still haven't done the pricing page. dentist for Kenz is Tuesday at 3:40 and I have the client call at 4 so that won't work, need to move one. "
            "also I'm honestly so anxious about money this month, the Stripe payout is late again and rent is due on the 1st. need to buy dog food, printer ink and a birthday present for mum, her birthday is the 14th. "
            "Jess still hasn't sent the contract back, waiting on her since last week. want to start a podcast someday. book pilates. reply to the venue about the March retreat deposit, it's $1,200 and due Friday. "
            "I feel like I'm failing at everything. every Monday I need to do invoices. um. anyway.")
    gx = {'northStar': 'A soft life', 'source': 'life-design', 'updated': '2026-12-01', 'items': [{'t': 'Saying yes to every collab', 's': 'goes', 'a': 'work'}, {'t': 'Answering email at night', 's': 'goes', 'a': 'work'}]}
    pg = open_ea(ctx, M2, gx)
    pg.route('**/api/ai', lambda r: r.abort())
    view(pg, 'today'); pg.fill('#yapq', DUMP + ' Answering email at night again.'); pg.click('#yapqgo'); pg.wait_for_timeout(900)
    o = stored(pg)['yapOut']
    items = [(k, x['t'], x.get('why', '')) for k in ['today', 'tomorrow', 'week', 'month', 'waiting', 'ideas', 'worries', 'letgo'] for x in o.get(k, [])]
    texts = [t for _, t, _ in items]
    check(any('$1,200' in t for t in texts) and not any(re.fullmatch(r"It's \$1|200.*", t) for t in texts), 'localSort keeps $1,200 in one item')
    check(not any(re.fullmatch(r'(?i)(ok so|um|anyway|ok)\.?', t) for t in texts), 'localSort ignores filler')
    feel = [k for k, t, _ in items if 'failing at everything' in t]
    check(feel == ['worries'], f'a feeling goes to worries, never let go ({feel})')
    check(not any(k == 'letgo' and 'invoices' in t for k, t, _ in items), 'partial word match never lets go of a task')
    check(any(k == 'letgo' and 'Answering email at night' in t and 'You listed this' in w for k, t, w in items), '"You listed this" only for a whole-phrase match')
    check(not any(k == 'letgo' and 'You listed this' in w and 'answering email at night' not in t.lower() for k, t, w in items), 'no other let-go claims')
    check([t for k, t, _ in items if 'anxious about money' in t] and all(k == 'worries' for k, t, _ in items if 'anxious about money' in t), 'worries are checked before let go')
    pg.close()

    # B3. Zapier: recipient from the pasted From line, confirm sheet, honest toast, not marked done.
    pg = open_ea(ctx, dict(M2, zap='https://hooks.zapier.com/hooks/catch/123/abc/'))
    zap_calls = []
    pg.route('https://hooks.zapier.com/**', lambda r: (zap_calls.append(r.request.post_data), r.fulfill(status=200, body='{}')))
    view(pg, 'inbox')
    pg.click('#mailpaste summary')
    pg.fill('#mailin', 'From: Dana Reyes <dana.reyes@realmail.com>\nSubject: Contract\nCan you sign today?')
    pg.click('#mailgo'); pg.wait_for_selector('[data-zsend]', timeout=5000)
    try: pg.wait_for_function("()=>{const e=document.querySelector('[data-to=\"0\"]'); return e&&e.value.includes('@realmail.com')}", timeout=4000)
    except Exception: pass
    _to = [pg.input_value(f'[data-to="{i}"]') for i in range(pg.locator('[data-to]').count())]
    check('dana.reyes@realmail.com' in _to[:1], f'recipient comes from the pasted From line, not the model ({_to})')
    pg.fill('[data-to="0"]', 'dana@studio.com'); pg.click('[data-zsend="0"]'); pg.wait_for_selector('.sheet .confirm', timeout=3000)
    sh = pg.inner_text('.sheet')
    check('Send from Gmail?' in sh and 'dana@studio.com' in sh and 'Re: Contract' in sh and 'signing it now' in sh, 'confirm sheet shows To, Subject and the first lines')
    pg.locator('.sheet').screenshot(path=f'{SHOTS2}/zapier-confirm.png')
    pg.click('.sheet [data-pick="cancel"]'); pg.wait_for_timeout(200)
    check(not zap_calls and pg.locator('.sheet').count() == 0, 'Cancel sends nothing')
    pg.click('[data-zsend="0"]'); pg.click('.sheet [data-pick="send"]'); pg.wait_for_timeout(600)
    check(len(zap_calls) == 1 and 'to=dana%40studio.com' in (zap_calls[0] or ''), 'Send posts to the edited address')
    check(ZAPMSG in toast_text(pg), 'toast never claims it arrived')
    check(len(stored(pg)['mails']) >= 1 and pg.locator('[data-mdone="0"]').count() == 1, 'email is not marked done automatically')
    pg.close()

    # B4. Inbox hierarchy.
    pg = open_ea(ctx, dict(M2, mf='today', mails=[{'from': 'Jen', 'email': 'jen@x.com', 'subject': 'Panel', 'why': 'Asks you to speak', 'verdict': 'today', 'reply': 'Hi Jen, thank you.'}]))
    view(pg, 'inbox'); t = main_text(pg)
    check('Firmer' in t and 'More sure' not in t, 'rewrite chip renamed Firmer')
    check(pg.locator('.mail a.btn.solid[data-replyopen]').count() == 1 and pg.locator('.mail [data-copy]').count() == 1, 'Reply in Mail is the primary button, Copy is second')
    check(pg.locator('.mail .link[data-mdone]').count() == 1, 'Done is a quiet text button')
    check(pg.locator('.mail .tag').count() == 0, 'verdict badge hidden when its filter is selected')
    check(pg.locator('.rwrow .rwl').inner_text().strip().lower() == 'rewrite' and pg.evaluate("getComputedStyle(document.querySelector('.rwrow .rw')).flexWrap") == 'nowrap', 'rewrite chips in one labelled row')
    check('Feralina reads your new email and tells you what needs you first.' in t and 'Let Feralina read your inbox' in t and pg.locator('#mailconnect [data-mcadd]').count() >= 5 and 'Outlook' in t, 'Inbox leads with one connect card: Gmail, iCloud, Yahoo, AOL or other email, and says Outlook is coming (owner, 2026-12-15)')
    check(not pg.is_visible('#mailin') and pg.is_visible('#mailpaste summary'), 'pasting is a quiet fallback, not the first thing she sees')
    pg.click('[data-mdone="0"]'); check(pg.locator('.mail').count() == 0, 'Done removes the email')
    pg.click('#toast button'); check(pg.locator('.mail').count() == 1, 'Undo brings the email back')
    pg.close()

    # B5. Backup, restore, storage full, start fresh.
    pg = open_ea(ctx, dict(M2, moves=[{'t': 'Backup move', 'd': False}]))
    pg.evaluate("localStorage.setItem('feralina.design.v1', JSON.stringify({step:3,name:'April'}))")
    view(pg, 'me')
    with pg.expect_download() as dl: pg.click('#backup')
    d = dl.value; path = f'{SHOTS2}/{d.suggested_filename}'; d.save_as(path)
    bk = json.load(open(path))
    check(re.fullmatch(r'feralina-backup-\d{4}-\d\d-\d\d\.json', d.suggested_filename) is not None, 'backup file name has the date')
    check(set(bk['data']) == {'feralina.dash.v2', 'feralina.galaxy.v1', 'feralina.design.v1'} and bk['data']['feralina.design.v1']['name'] == 'April', 'backup holds all three keys')
    pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('feralina.dash.v2')); s.moves=[{t:'Changed',d:false}]; localStorage.setItem('feralina.dash.v2',JSON.stringify(s)); localStorage.removeItem('feralina.design.v1');}")
    pg.reload(); fonts(pg); view(pg, 'me')
    bad = f'{SHOTS2}/not-a-backup.json'; open(bad, 'w').write('{"hello":1}')
    pg.set_input_files('#restorefile', bad); pg.wait_for_timeout(300)
    check("isn’t a Feralina backup" in toast_text(pg) and pg.locator('.sheet').count() == 0, 'restore rejects a file that is not a backup')
    pg.set_input_files('#restorefile', path); pg.wait_for_selector('.sheet [data-pick="restore"]', timeout=3000)
    check('Restore from backup?' in pg.inner_text('.sheet'), 'restore asks before replacing')
    pg.click('.sheet [data-pick="restore"]'); pg.wait_for_timeout(300)
    check([m['t'] for m in stored(pg)['moves']] == ['Backup move'] and stored(pg, 'feralina.design.v1')['name'] == 'April', 'restore round trip brings everything back')
    check('Backup move' in pg.evaluate("()=>document.querySelector('#moves').innerText"), 'restored moves show on Today')
    pg.evaluate("()=>{ Storage.prototype._set=Storage.prototype.setItem; Storage.prototype.setItem=function(){ throw new DOMException('full','QuotaExceededError'); }; }")
    view(pg, 'today'); pg.fill('#newmove', 'One more'); pg.press('#newmove', 'Enter'); pg.wait_for_timeout(200)
    check(FULL in toast_text(pg), 'storage full shows the calm message')
    pg.evaluate("()=>{ Storage.prototype.setItem=Storage.prototype._set; }")
    view(pg, 'me')
    check(pg.evaluate("()=>{const r=document.querySelector('#reset'), e=document.querySelector('#export'); return !!r.closest('.danger') && !e.closest('.danger');}"), 'Start fresh sits apart from Copy my data')
    check('destroy' in pg.get_attribute('#reset', 'class'), 'Start fresh is styled as destructive')
    pg.click('#reset'); pg.wait_for_selector('.sheet [data-pick="clear"]', timeout=3000)
    sh = pg.inner_text('.sheet')
    check('This clears everything Feralina keeps on this phone. Save a backup first?' in sh and 'Save a backup' in sh and 'Clear everything' in sh and 'Cancel' in sh, 'Start fresh asks first, offering a backup')
    pg.locator('.sheet').screenshot(path=f'{SHOTS2}/start-fresh-confirm.png')
    pg.click('.sheet [data-pick="cancel"]'); check(stored(pg) is not None, 'Cancel keeps everything')
    pg.click('#reset'); pg.click('.sheet [data-pick="clear"]'); pg.wait_for_timeout(200)
    check(all(pg.evaluate(f"localStorage.getItem('{k}')") is None for k in ['feralina.dash.v2', 'feralina.galaxy.v1', 'feralina.design.v1']), 'Clear everything removes all three keys')
    check(not pg.errors, f'no page errors (data safety) {pg.errors}')
    pg.close()

    # B6. Two tabs: neither overwrites the other.
    p1 = open_ea(ctx, dict(M2, moves=[])); p2 = ctx.new_page(); p2.goto(BASE + '/'); fonts(p2)
    p1.fill('#newmove', 'From tab one'); p1.press('#newmove', 'Enter'); p1.wait_for_timeout(200)
    p2.fill('#newmove', 'From tab two'); p2.press('#newmove', 'Enter'); p2.wait_for_timeout(200)
    ts = [m['t'] for m in stored(p1)['moves']]
    check('From tab one' in ts and 'From tab two' in ts, f'two tabs: no move lost ({ts})')
    check('From tab two' in p1.inner_text('#moves'), 'two tabs: the other tab re-renders')
    p1.close(); p2.close()

    # B7. Non-member: write, one free quick sort a day, short onboarding.
    pg = open_ea(ctx, {'galaxyAsked': True})
    view(pg, 'today')
    check('Writing here is always free' in pg.inner_text('#yapmode') and 'on us' in pg.inner_text('#yapmode'), 'non-member: writing is free, said plainly')
    pg.fill('#yapq', 'pay the electric bill today, book pilates')
    check(pg.locator('.sheet').count() == 0 and pg.input_value('#yapq').startswith('pay the'), 'non-member can write in the Yap')
    bodies = capture(pg, 'sort')
    pg.click('#yapqgo'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .guestjoin', timeout=6000)
    check(bodies and bodies[-1].get('guest') is True and pg.locator(':is(#yapqtop,#yapqout) .rrow').count() > 0 and pg.locator('.sheet').count() == 0, 'a visitor\'s free sort is Feralina\'s full sort, with no pop-up (owner, 2026-12-11)')
    pg.locator(':is(#yapqtop,#yapqout) .guestjoin').screenshot(path=f'{SHOTS2}/free-sort-label.png')
    pg.click(':is(#yapqtop,#yapqout) [data-joinnow]'); check(pg.locator('.sheet #joinBtn').count() == 1, 'free sort offers to join'); pg.click('#sheetX')
    pg.fill('#yapq', 'call mum'); pg.click('#yapqgo'); pg.wait_for_timeout(300)
    check(pg.locator('.sheet #joinBtn').count() == 1, 'the second sort that day opens the invitation')
    pg.close()
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e)))
    pg.goto(BASE + '/'); pg.evaluate("localStorage.clear()"); pg.reload(); fonts(pg)
    pg.wait_for_selector('.wsign .wlook', timeout=4000); pg.click('.wsign .wlook'); pg.wait_for_selector('.sheet #knext', timeout=4000); pg.wait_for_timeout(200)
    seen = []
    for _ in range(6):
        seen.append(pg.inner_text('.sheet h2'))
        if pg.locator('.sheet #knext').inner_text().strip() not in ('Next', 'Skip'): break
        pg.click('.sheet #knext'); pg.wait_for_timeout(100)
    check(len(seen) == 3 and not any(re.search(r'age|rhythm|eat|workout|overwhelmed|Gmail', h, re.I) for h in seen), f'guest onboarding asks only name and focus ({seen})')
    check(pg.locator('.sheet #knext').inner_text().strip() == 'Skip and finish', 'last step with nothing picked offers Skip and finish')
    pg.locator('.sheet [data-k="most"]').first.click(); pg.wait_for_timeout(100)
    check(pg.locator('.sheet #knext').inner_text().strip() == 'Finish', 'once she picks, the button says Finish (owner, 2026-12-10)')
    pg.click('.sheet #knext'); pg.wait_for_timeout(200)
    check(stored(pg).get('guestOnboard') is True, 'guest onboarding remembered')
    pg.close()
    pg = open_ea(ctx, dict(MEMBER, guestOnboard=True))
    pg.wait_for_selector('.sheet #sustart', timeout=4000)
    check('less mental load' in pg.inner_text('.sheet'), 'after joining, setup is offered (connections first)')
    pg.evaluate("()=>{ const s=JSON.parse(localStorage.getItem('feralina.dash.v2')); s.setup={at:5,done:false,offered:true,away:''}; localStorage.setItem('feralina.dash.v2',JSON.stringify(s)); }"); pg.reload(); pg.wait_for_timeout(700); pg.click('#setupgo'); pg.wait_for_timeout(200)
    pg.click('.sheet #sumore'); pg.wait_for_timeout(150)
    check(re.search(r'age group', pg.inner_text('.sheet h2'), re.I) is not None, 'the questions a guest skipped are still there, as an optional last step')
    pg.close()

    # B8. Accessibility: focus trap, inert, scroll lock, Escape, focus return; colours and targets.
    pg = open_ea(ctx, {'galaxyAsked': True})
    pg.focus('#joingo'); pg.keyboard.press('Enter'); pg.wait_for_selector('.sheet .wemail', timeout=3000); pg.wait_for_timeout(100)
    check(pg.evaluate("document.querySelector('.app').inert") and pg.evaluate("getComputedStyle(document.body).overflow") == 'hidden', 'sheet: app behind is inert and the page is locked')
    inside = True
    for k in ['Tab'] * 14 + ['Shift+Tab'] * 5:
        pg.keyboard.press(k); inside = inside and pg.evaluate("!!document.activeElement.closest('.sheet-bg')")
    check(inside, 'sheet: Tab stays inside')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    check(pg.locator('.sheet').count() == 0 and pg.evaluate("document.activeElement.id") == 'joingo' and not pg.evaluate("document.querySelector('.app').inert"), 'Escape closes and focus returns to the opener')
    pg.close()
    pg = open_ea(ctx, dict(M2, noCycle=False, start='2026-12-01', zap='https://hooks.zapier.com/hooks/catch/1/x/', shareHealth=True,
                          mails=[{'from': 'Jen', 'email': 'jen@x.com', 'subject': 'Panel', 'why': 'Asks', 'verdict': 'today', 'reply': 'Hi Jen'}]))
    pg.fill('#yapq', 'pay the electric bill and book pilates'); pg.click('#yapqgo'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .sortsum', timeout=5000)
    report = {}
    for w in [360, 430]:
        pg.set_viewport_size({'width': w, 'height': 900})
        for v in ['today', 'shop', 'inbox', 'body', 'galaxy', 'me', 'rhythm']:
            view(pg, v); report[f'ea-{v}-{w}'] = pg.evaluate(A11Y)
    check(pg.evaluate("(()=>{document.querySelector(`[data-go='today']`).click(); const t=document.querySelector('#yapq'); t.focus(); return getComputedStyle(t.closest('.bubble')).outlineStyle;})()") == 'solid', 'Yap field shows a visible focus ring')
    groups = pg.evaluate("()=>['today','tomorrow','week','month','waiting','ideas','worries','letgo'].map(k=>{const d=document.createElement('div'); d.className='bucket bk-'+k; document.body.appendChild(d); const c=getComputedStyle(d).backgroundColor; d.remove(); return c;})")
    want = ['rgb(240, 234, 224)', 'rgb(238, 230, 218)', 'rgb(231, 237, 244)', 'rgb(239, 227, 210)', 'rgb(247, 241, 232)', 'rgb(247, 241, 232)', 'rgb(247, 241, 232)', 'rgb(247, 241, 232)']  # application palette approved by the owner 2026-12-18 (Natural Cotton), superseding 2026-12-11
    check(groups == want, f'sort-group colours ({groups})')
    pg.close()
    pg = open_ea(ctx, {'galaxyAsked': True}); view(pg, 'today'); report['ea-today-guest'] = pg.evaluate(A11Y)
    pg.click('#joingo'); pg.wait_for_timeout(200); report['ea-offer-sheet'] = pg.evaluate(A11Y); pg.close()
    pg = open_ea(ctx, dict(MEMBER, noCycle=False, start='2026-12-01', allergies='nuts'))
    pg.fill('#yapq', 'book pilates'); pg.click('#yapqgo'); pg.wait_for_selector('.sheet #shareyes', timeout=4000)
    report['ea-consent-sheet'] = pg.evaluate(A11Y)
    bgc = pg.evaluate("getComputedStyle(document.querySelector('#shareyes')).backgroundColor"); fgc = pg.evaluate("getComputedStyle(document.querySelector('#shareyes')).color")
    check(bgc == 'rgb(80, 28, 44)' and fgc == 'rgb(255, 254, 248)', f'Include it uses the primary tier ({bgc} / {fgc})')  # Black Cherry on Porcelain Ivory, approved by the owner 2026-12-18, superseding 2026-12-09
    pg.locator('.sheet').screenshot(path=f'{SHOTS2}/consent-sheet.png'); pg.close()
    pg = ctx.new_page(); pg.goto(BASE + '/design/')
    for step in [0, 3, 4, 8, 14, 15, 16]:
        pg.evaluate("s=>{localStorage.clear();localStorage.setItem('feralina.design.v1',JSON.stringify(s))}", {'flow': 2, 'step': step, 'name': 'Ana', 'focuses': [{'id': 'f0', 'name': 'morning pilates', 'area': 'body'}, {'id': 'f1', 'name': 'a garden', 'area': 'family'}, {'id': 'f2', 'name': 'my studio', 'area': 'joy'}, {'id': 'f3', 'name': 'Italy with Marco', 'area': 'travel'}], 'tiers': {'f0': 1, 'f1': 1, 'f2': 1}, 'letter': {'paras': ['Ana, read this slowly.'], 'seal': ''}, 'northStar': 'A soft life.', 'products': [{'phrase': 'a reformer mat', 'query': 'pilates mat'}], 'care': {}, 'day': {}, 'time': {'self': 3}})
        pg.reload(); pg.wait_for_timeout(300); report[f'ld-step{step}'] = pg.evaluate(A11Y)
    pg.close()
    json.dump(report, open(f'{SHOTS2}/a11y-results.json', 'w'), indent=1)
    cfails = [(k, x) for k, r in report.items() for x in r['contrast']]
    tfails = [(k, x) for k, r in report.items() for x in r['targets']]
    check(not cfails, f'contrast: every text meets AA ({len(cfails)} fails: {cfails[:4]})')
    check(not tfails, f'target size: AA 24px, 44px where asked ({len(tfails)} fails: {tfails[:4]})')
    print('      a11y checked', sum(r['checked']['text'] for r in report.values()), 'texts and', sum(r['checked']['targets'] for r in report.values()), 'targets; results in', f'{SHOTS2}/a11y-results.json')

    # B9. Compact header, one Today list, undo, preferences, Galaxy sheet.
    pg = open_ea(ctx, dict(M2, moves=[{'t': 'Existing one', 'd': False}, {'t': 'Existing two', 'd': False}]))
    check(pg.locator('#fullhead').is_visible() and not pg.locator('#cbar').is_visible(), 'Today: full hare header')
    for v in ['shop', 'inbox', 'body', 'galaxy', 'me']:
        view(pg, v); hb = pg.locator('#cbar').bounding_box()
        check(pg.locator('#cbar').is_visible() and not pg.locator('#fullhead').is_visible() and 54 <= hb['height'] <= 60 and pg.inner_text('#ctitle'), f'{v}: compact header bar ({hb["height"]:.0f}px)')
    check(pg.locator('.gdivider').count() == 1, 'one gold diamond rule above the greeting (approved 2026-12-09)')
    view(pg, 'today')
    pg.fill('#yapq', 'pay the electric bill'); pg.click('#yapqgo'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .sortsum', timeout=5000)
    check('Pay the electric bill' in pg.inner_text('#moves'), 'after a sort, today items join Your moves today')
    check(pg.locator(':is(#yapqtop,#yapqout) .receipt .rrow').count() > 1, 'Today shows the receipt: each task and where it went')
    check(pg.locator(':is(#yapqtop,#yapqout) .receipt').count() == 1, 'the sort shows on Today under the icons as a receipt')
    check(pg.locator('[data-add^="today:"]').count() == 0, 'no Add to today inside the Today group')
    pg.fill('#yapq', 'pay the electric bill'); pg.click('#yapqgo'); pg.wait_for_timeout(900)
    check([m['t'] for m in stored(pg)['moves']].count('Pay the electric bill') == 1, 'a second sort does not add it twice')
    pg.evaluate("()=>{const s=JSON.parse(localStorage.getItem('feralina.dash.v2')); s.ns='frayed'; s.nsDate=new Date(Date.now()-new Date().getTimezoneOffset()*6e4).toISOString().slice(0,10); s.moves=[{t:'Only room for this',d:false}]; localStorage.setItem('feralina.dash.v2',JSON.stringify(s));}")
    pg.reload(); fonts(pg)
    pg.fill('#yapq', 'pay the electric bill'); pg.click('#yapqgo'); pg.wait_for_timeout(900)
    o = stored(pg)['yapOut']
    check(any(m['t'] == 'Pay the electric bill' for m in stored(pg)['moves']) and not o.get('bumpedN'), 'no daily cap: a frayed day still keeps everything she means to do today (owner, 2026-12-11)')
    check('start with the first one' in pg.inner_text('#capnote').lower() and pg.locator('#moves .move.first').count() == 1, 'her check-in only marks where to start')
    check('0 of 2 done' in pg.inner_text('#capnote'), 'today shows a done count')
    pg.locator('#moves input[type=checkbox]').first.check(); pg.wait_for_timeout(700)
    check('1 of 2 done' in pg.inner_text('#capnote') and pg.locator('#moves .move').count() == 1 and pg.locator('#donebox li').count() == 1, 'ticking a box counts it and moves it to Done today (owner, 2026-12-15)')
    pg.screenshot(path=f'{SHOTS2}/today-after-sort.png', full_page=True)
    # undo: move, clear sort, clear yap
    n0 = len(stored(pg)['moves']); pg.locator('#moves [data-del]').first.click()
    check(len(stored(pg)['moves']) == n0 - 1 and 'Undo' in toast_text(pg), 'removing a move offers Undo')
    pg.click('#toast button'); check(len(stored(pg)['moves']) == n0, 'Undo restores the move')
    pg.click(':is(#yapqtop,#yapqout) [data-clearsort]'); check(stored(pg)['yapOut'] is None, 'Clear sort clears'); pg.click('#toast button')
    check(stored(pg)['yapOut'] is not None and pg.locator(':is(#yapqtop,#yapqout) .sortsum').count() == 1, 'Undo restores the sort')
    pg.close()
    gx2 = {'northStar': 'A soft life', 'source': 'life-design', 'updated': '2026-12-01', 'items': [{'t': 'Painting in Lisbon with Ana', 's': 'stays', 'a': 'joy'}]}
    pg = open_ea(ctx, dict(M2, ga='joy'), gx2); view(pg, 'galaxy')
    check(pg.locator('#area [data-gi], #area select, #area [data-grm]').count() == 0 and pg.locator('#area .gitem').count() == 1, 'Galaxy list shows items only')
    check(main_text(pg).count('A soft life') == 1, 'north star shown once')
    check('depression' not in main_text(pg).lower() and 'research' not in pg.evaluate("document.querySelector('#whycenter').innerText").lower(), 'Why you are at the center makes no clinical claims')
    pg.click('#area .gitem'); pg.wait_for_selector('.sheet [data-grm]', timeout=3000)
    check(pg.locator('.sheet [data-gi]').count() == 3 and pg.locator('.sheet select').count() == 1, 'tapping an item opens its small sheet')
    pg.locator('.sheet').screenshot(path=f'{SHOTS2}/galaxy-item-sheet.png')
    pg.click('.sheet [data-s="waits"]'); pg.wait_for_timeout(100)
    check(stored(pg, 'feralina.galaxy.v1')['items'][0]['s'] == 'waits', 'ring changes from the sheet')
    pg.click('.sheet [data-grm]'); pg.wait_for_timeout(100)
    check(stored(pg, 'feralina.galaxy.v1')['items'] == [], 'Galaxy delete'); pg.click('#toast button')
    check(len(stored(pg, 'feralina.galaxy.v1')['items']) == 1, 'Undo restores the Galaxy item')
    pg.close()
    pg = open_ea(ctx, dict(M2, name='April', allergies='peanuts', diet=['Vegan'], focus=['inbox'], stress={'areas': ['Money'], 'text': 'rent'}, fit={'want': 'yes', 'goals': ['yoga']}))
    view(pg, 'me'); k = pg.inner_text('#knows')
    check(all(x in k.upper() for x in ['NAME', 'EMAIL', 'AGE GROUP', 'LIGHTEN', 'RHYTHM', 'EAT', 'ALLERGIES', 'MOVEMENT', 'OVERWHELMED', 'GMAIL', 'SHARING']), 'What Feralina knows lists every answer')
    pg.fill('#knows [data-kf="allergies"]', 'shellfish'); pg.click('#knows [data-kc="diet"][data-v="High protein"]')
    pg.click('#knows [data-forget="name"]'); pg.click('#knows [data-kc="share"][data-v="yes"]'); pg.check('#kcycle'); pg.fill('#kstart', '2026-12-02'); pg.dispatch_event('#kstart', 'change')
    st = stored(pg)
    check(st['allergies'] == 'shellfish' and set(st['diet']) == {'Vegan', 'High protein'} and st['name'] == '' and st['shareHealth'] is True and st['noCycle'] is False and st['start'] == '2026-12-02', 'answers are editable and clearable')
    pg.locator('#knows').screenshot(path=f'{SHOTS2}/you-what-she-knows.png')
    pg.click('#knows [data-forget="stress"]'); check(stored(pg)['stress'] == {'areas': [], 'text': ''}, 'stresses clear')
    pg.close()

    # B10. Copy.
    pg = open_ea(ctx, {'galaxyAsked': True}); t = pg.evaluate("()=>document.body.innerText")
    check('Yap, sort, flow.' not in pg.inner_text('#fullhead') and pg.inner_text('#fullhead').strip() == 'FERALINA' and pg.get_attribute('#yapqgo','aria-label') == 'Send', 'header C: hare and FERALINA only (owner, 2026-12-13)')
    import datetime as _dt
    check(_dt.date.today().strftime('%A').upper() in pg.inner_text('#gdate').upper() or (_dt.date.today()+_dt.timedelta(days=1)).strftime('%A').upper() in pg.inner_text('#gdate').upper(), 'greeting carries the weekday and date')
    hb = pg.locator('#fullhead').bounding_box(); hx = pg.locator('#fullhead .hare').bounding_box()
    check(hb['height'] <= 110 and abs((hx['x'] + hx['width'] / 2) - (hb['x'] + hb['width'] / 2)) < 3, f'hare centred, header {hb["height"]:.0f}px')
    view(pg, 'today')
    check(pg.locator('section[data-view=today] details[data-sec="list"]').count() == 1 and pg.locator('#newmove').is_visible(), 'Today: her to-do list sits under the yap box')
    view(pg, 'today')
    check(pg.locator('#yaplist details').count() == 0 and pg.locator('[data-view="today"] details[data-sec="list"]').is_visible(), 'Today: the list is back in place')
    check(pg.get_attribute('#yapq', 'placeholder') == 'Drop in any thought, note or task. Feralina will handle it.', 'yap box: owner\'s line (2026-12-11)')
    view(pg, 'me'); t = pg.inner_text('#memberCard')
    check('Say it once,' in t and 'FERALINA handles it.' in t and 'Tell her what’s on your mind, once.' in t and 'Yap' not in t and 'Brain dump' not in t and 'read for what truly needs you' not in t, 'offer: honest copy')
    pg.close()
    pg = open_ea(ctx, MEMBER); view(pg, 'body'); t = main_text(pg)
    check('MOVE YOUR BODY' in t.upper() and 'MOVE TODAY' not in t.upper(), 'Move your body')
    view(pg, 'galaxy'); check('Upload your Life Design PDF' in main_text(pg) and 'Life Designer' not in main_text(pg), 'Life Design naming')
    pg.close()

    # B11. Life Design: one progress system, speaks to you, top three, one call to action, products apart.
    pg = ctx.new_page(); pg.errors = []; pg.on('pageerror', lambda e: pg.errors.append(str(e))); pg.goto(BASE + '/design/')
    def ld(step, **kw):
        st = {'flow': 2, 'step': step, 'name': 'Ana', 'focuses': [{'id': 'f%d' % i, 'name': n, 'area': 'joy'} for i, n in enumerate(['morning pilates', 'a garden', 'my studio', 'Italy with Marco', 'friends'])], 'tiers': {}, 'letter': None, 'northStar': '', 'products': [], 'care': {}, 'day': {}, 'time': {}}
        st.update(kw); pg.evaluate("s=>{localStorage.clear();localStorage.setItem('feralina.design.v1',JSON.stringify(s))}", st); pg.reload(); fonts(pg); pg.wait_for_timeout(300)
    ld(5)
    check(pg.inner_text('#prog p').lower() == 'step 6 of 16', 'LD: Step n of N (saved progress moves past the new color question)')
    check(pg.locator('#prog [role=progressbar]').count() == 1 and pg.locator('.dots i').count() == 0 and not re.search(r'\d of \d', pg.inner_text('#screen')), 'LD: one progress system')
    pg.screenshot(path=f'{SHOTS2}/ld-step5-430.png', full_page=True)
    texts = []
    for step in range(1, 16): ld(step); texts.append(pg.inner_text('#screen'))
    check(not any(re.search(r'\b(where does she|does she go|with her\?)\b', x, re.I) for x in texts), 'LD: every step speaks to you')
    ld(1, flow=3)
    check(pg.locator('.sw[data-color]').count() == 6 and pg.locator('#bar button[disabled]').count() == 1, 'LD: color question, six colors, button waits for a choice')
    pg.click('[data-color=peony]'); pg.wait_for_timeout(200)
    check(pg.evaluate("JSON.parse(localStorage.getItem('feralina.design.v1')).color") == 'peony' and pg.evaluate("document.documentElement.style.getPropertyValue('--ground')") == '#F6E5E2' and pg.locator('[data-color=peony][aria-checked=true]').count() == 1, 'LD: her color is saved and the page wears it')
    pg.click('#bar #next'); pg.wait_for_timeout(200); check('why this matters' in pg.inner_text('#screen'), 'LD: This one leads on')
    ld(14); check('Choose what matters most' in pg.inner_text('#bar'), 'LD: Choose what matters most')
    ld(15, tiers={'f0': 1})
    check(pg.locator('#bar button[disabled]').inner_text().strip() == 'Pick 3 to continue', 'LD: Pick 3 to continue, disabled')
    pg.screenshot(path=f'{SHOTS2}/ld-pick3-430.png', full_page=True)
    ld(15, tiers={'f0': 1, 'f1': 1, 'f2': 1}); check(pg.locator('#bar #next').is_enabled(), 'LD: top three opens the result')
    ld(16, tiers={'f0': 1, 'f1': 1, 'f2': 1}, letter={'paras': ['Ana, read this slowly.', 'Your morning pilates matters.'], 'seal': ''}, northStar='A soft life.', products=[{'phrase': 'a reformer mat', 'query': 'pilates mat'}])
    t = pg.inner_text('#screen')
    check(pg.locator('.invite a.btn').count() == 1 and 'Try FERALINA free for 14 days' in pg.inner_text('.invite a.btn') and 'become-a-founding-member' in pg.get_attribute('.invite a.btn', 'href') and 'Already a client' in pg.inner_text('.invite') and 'Say it once' in pg.inner_text('.invite') and 'No card needed' in pg.inner_text('.invite'), 'LD: guest sees the invitation')
    pg.evaluate("localStorage.setItem('feralina.dash.v2',JSON.stringify({member:'TEST',memberOk:true}))"); pg.reload(); fonts(pg); pg.wait_for_timeout(300)
    check(pg.locator('.invite').count() == 0 and pg.locator('a.cont[href="/"]').inner_text().strip() == 'Continue to your AI assistant', 'LD: a client sees only Continue')
    pg.evaluate("localStorage.removeItem('feralina.dash.v2')"); pg.reload(); fonts(pg); pg.wait_for_timeout(300)
    check('Open my Assistant' not in t and 'Brain dump' not in t, 'LD: no second CTA')
    check(pg.locator('.letter a').count() == 0 and pg.locator('.prods a[href*="amazon.com"]').count() == 1 and AMZ in pg.inner_text('.prods'), 'LD: products listed under the letter with the disclosure')
    check(t.count('revolve around you') <= 1, 'LD: the letter does not repeat the headline')
    check('Italy' in pg.evaluate("document.querySelector('.galaxy svg').textContent"), 'LD: Galaxy labels keep proper capitals')
    pg.screenshot(path=f'{SHOTS2}/ld-result-430.png', full_page=True)
    pg.set_viewport_size({'width': 360, 'height': 800}); pg.screenshot(path=f'{SHOTS2}/ld-result-360.png', full_page=True)
    ld(4); pg.screenshot(path=f'{SHOTS2}/ld-time-360.png', full_page=True)
    check(pg.locator('.rate .pips button').first.bounding_box()['width'] >= 44, 'LD: rating dots are 44px targets')
    check(all(pg.locator('.rate .pips button').nth(i).get_attribute('aria-label') for i in range(5)), 'LD: rating dots are named')
    ld(0); pg.screenshot(path=f'{SHOTS2}/ld-cover-360.png', full_page=True)
    pg.set_viewport_size({'width': 430, 'height': 932})
    check(not pg.errors, f'no page errors (LD) {pg.errors}')
    pg.close()
    pg = ctx.new_page(); pg.goto(BASE + '/#signin'); pg.evaluate("localStorage.setItem('feralina.dash.v2', JSON.stringify({galaxyAsked:true}))"); pg.goto(BASE + '/#signin'); fonts(pg); pg.wait_for_timeout(300)
    check(pg.locator('[data-view="me"]').is_visible() and pg.locator('#memberCard .mtile').is_visible(), 'LD sign-in link opens the sign-in tile')
    pg.close()

    # B12. Screenshots: every tab at 360 and 430.
    for w in [360, 430]:
        c2 = b.new_context(viewport={'width': w, 'height': 800}, device_scale_factor=2)
        pg = open_ea(c2, dict(M2, noCycle=False, start='2026-12-01', zap='https://hooks.zapier.com/hooks/catch/1/x/', ga='family',
                              mails=[{'from': 'Jen Alvarez', 'email': 'jen@x.com', 'subject': 'Shoot date?', 'why': 'She is holding the photographer.', 'verdict': 'today', 'reply': 'Hi Jen, Thursday works. Thank you for holding it.'}]),
                     {'northStar': 'A soft, free life I pay for myself.', 'source': 'life-design', 'updated': '2026-12-01', 'items': [{'t': 'Time with my daughter', 's': 'stays', 'a': 'family'}, {'t': 'A garden with roses', 's': 'waits', 'a': 'family'}]})
        pg.fill('#yapq', 'pay the electric bill and book pilates'); pg.click('#yapqgo'); pg.wait_for_selector(':is(#yapqtop,#yapqout) .sortsum', timeout=5000)
        for v in ['today', 'shop', 'inbox', 'body', 'galaxy', 'me', 'rhythm']:
            view(pg, v); pg.screenshot(path=f'{SHOTS2}/ea-{v}-{w}.png', full_page=True)
        pg.close(); c2.close()
    b.close()

print(f'\n{passed} passed, {failed} failed')
sys.exit(1 if failed else 0)

"""A question in the yap ("is there a dog park with a coffee shop ...") gets an answer card with search links,
never a Galaxy idea or a "research" task, with the AI and with the offline sorter. Run against the mock server."""
import json, sys
from playwright.sync_api import sync_playwright
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8790').rstrip('/')
MEMBER = {'name': 'April', 'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True, 'shareHealth': False, 'mailSample': False, 'moves': [], 'secOpen': {'all': True}}
Q = "is there a Dog Park that also has a coffee shop in the Chapel hill Raleigh Durham area that has Sunday meet ups"
AIV = {"note": "Here's where to look.", "feeling": "none", "risk": False, "today": [], "tomorrow": [], "week": [], "month": [], "waiting": [],
       "ideas": [{"t": "Research dog parks with coffee options", "area": "friends"}], "worries": [], "letgo": [], "meals": [], "shopping": [], "remember": [], "remind": [], "questions": [],
       "answers": [{"q": "A dog park with a coffee shop and Sunday meetups", "a": "Look for off-leash parks with a cafe and local dog meetup groups.",
                    "find": [{"type": "place", "label": "See them on a map", "q": "dog park with coffee shop Chapel Hill Durham Raleigh"}, {"type": "read", "label": "Find Sunday meetups", "q": "Sunday dog meetup Chapel Hill Durham Raleigh"}]}]}
passed = failed = 0
def check(c, n):
    global passed, failed
    print(('ok    ' if c else 'FAIL  ') + n); passed += bool(c); failed += (not c)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    for mode in ['ai', 'offline']:
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE + '/'); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", MEMBER); pg.reload()
        def h(route, *_, mode=mode):
            d = json.loads(route.request.post_data or '{}')
            if d.get('task') != 'sort': return route.continue_()
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(AIV)) if mode == 'ai' else route.abort()
        pg.route('**/api/ai', h)
        pg.fill('#yapq', Q); pg.click('#yapqgo'); pg.wait_for_timeout(1500)
        out = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2')).yapOut")
        hrefs = pg.locator(':is(#yapqtop,#yapqout) .answercard a').evaluate_all('a=>a.map(x=>x.href)')
        check(pg.locator(':is(#yapqtop,#yapqout) .answercard').count() == 1, f'{mode}: her question gets an answer card')
        check(any('google.com/maps/search/' in u for u in hrefs) and any('meet' in u.lower() for u in hrefs), f'{mode}: a map link and a meetup link')
        check(not out.get('blank'), f'{mode}: not the "Quiet in there?" empty state')
        check(len(out.get('ideas', [])) == 0, f'{mode}: no "research" idea sent to her Galaxy')
        check(errs == [], f'{mode}: no page errors {errs}')
    # "find me ..." for a product: never empty, an Amazon link and a web link, and it lands on the shopping list
    P = "I asked for you to find it on Amazon - Life Extension NAD+ Cell Regenerator \u2014 NIAGEN\u00ae 300 mg"
    EMPTY = {"note": "", "feeling": "none", "risk": False, "today": [], "tomorrow": [], "week": [], "month": [], "waiting": [], "ideas": [], "worries": [], "letgo": [], "meals": [], "shopping": [], "remember": [], "remind": [], "questions": [], "answers": []}
    for mode in ['ai-empty', 'offline']:
        pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE + '/'); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", MEMBER); pg.reload()
        def h2(route, *_, mode=mode):
            d = json.loads(route.request.post_data or '{}')
            if d.get('task') != 'sort': return route.continue_()
            return route.fulfill(status=200, content_type='application/json', body=json.dumps(EMPTY)) if mode == 'ai-empty' else route.abort()
        pg.route('**/api/ai', h2)
        pg.fill('#yapq', P); pg.click('#yapqgo'); pg.wait_for_timeout(1500)
        st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
        hrefs = pg.locator(':is(#yapqtop,#yapqout) a, #listwrap a').evaluate_all('a=>a.map(x=>x.href)')
        check(not (st.get('yapOut') or {}).get('blank'), f'{mode}: find me is never empty')
        check(any('amazon.com/s?k=Life%20Extension%20NAD' in u for u in hrefs) and any('google.com/search?q=Life%20Extension' in u for u in hrefs), f'{mode}: an Amazon link and a find-it-online link for the exact product')
        check(any('NIAGEN' in x['t'] for x in st.get('list') or []), f'{mode}: it lands on the shopping list')
        check(pg.locator('#listwrap .shophead').count() == 1 and pg.locator('#listwrap').is_visible(), f'{mode}: shopping list shows under the to-dos')
        check(errs == [], f'{mode}: no page errors {errs}')
    # places and providers go to a map, food goes to the grocery store, and her people get Directions (owner, 2026-12-15)
    FIND = {"note": "", "feeling": "none", "risk": False, "today": [{"t": "Help me find a pediatric dentist near me", "why": "", "area": "family", "find": [{"type": "amazon", "label": "Amazon", "q": "pediatric dentist"}]}, {"t": "Find me a plumber", "why": "", "area": "home", "find": []}, {"t": "Drop the cake at Sarah's", "why": "", "area": "work", "find": []}], "tomorrow": [], "week": [], "month": [], "waiting": [], "ideas": [], "worries": [], "letgo": [], "meals": [], "shopping": [{"item": "chicken thighs", "q": "chicken thighs"}], "remember": [{"kind": "address", "t": "Sarah's address is 12 Oak Lane, Durham NC", "who": "Sarah", "date": "", "time": "", "phone": "", "address": "12 Oak Lane, Durham NC", "where": ""}], "remind": [], "answers": [],
            "questions": [{"q": "Is the plumber for the kitchen sink?", "options": [{"label": "Yes, the sink", "reply": "Then I'll say the kitchen."}, {"label": "The bathroom", "reply": "Got it, the bathroom."}]}, {"q": "Sarah's cake today or Friday?", "options": [{"label": "Today", "reply": "Today it is."}, {"label": "Friday", "reply": "Friday it is."}]}]}
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '/'); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", MEMBER); pg.reload()
    def h3(route, *_):
        d = json.loads(route.request.post_data or '{}')
        if d.get('task') != 'sort': return route.continue_()
        return route.fulfill(status=200, content_type='application/json', body=json.dumps(FIND))
    pg.route('**/api/ai', h3)
    pg.fill('#yapq', 'help me find a pediatric dentist near me, find me a plumber, drop the cake at Sarahs, remember Sarahs address'); pg.click('#yapqgo'); pg.wait_for_timeout(1500)
    rows = {pg.locator('#moves li').nth(i).inner_text().split('\n')[0]: pg.locator('#moves li').nth(i).locator('a').evaluate_all('a=>a.map(x=>x.href)') for i in range(pg.locator('#moves li').count())}
    dent = next((v for k, v in rows.items() if 'dentist' in k.lower()), [])
    check(dent and all('amazon.com' not in u for u in dent) and any('google.com/maps/search/' in u for u in dent), 'find: a dentist gets a map, never Amazon, even when the AI sent Amazon')
    plum = next((v for k, v in rows.items() if 'plumber' in k.lower()), [])
    check(any('google.com/maps/search/' in u for u in plum), 'find: a plumber gets a map')
    sar = next((v for k, v in rows.items() if 'sarah' in k.lower()), [])
    check(any('google.com/maps/dir/' in u and 'Oak' in u for u in sar), "people: a task at Sarah's gets Directions to her saved address")
    shop = pg.locator('#listwrap a').evaluate_all('a=>a.map(x=>x.href)')
    check(any('walmart.com/search?q=chicken' in u for u in shop) and not any('amazon.com/s?k=chicken' in u for u in shop), 'find: groceries go to the grocery store, not Amazon')
    # the question card sits right under the yap box: one at a time, tap or type, then the sort updates
    qc = pg.locator('#yapqtop .qcard')
    check(qc.count() == 1 and '1 of 2' in qc.inner_text().lower() and qc.locator('.qopt').count() == 2 and qc.locator('form[data-qown] input').count() == 1, 'questions: one card under the yap box, 1 of 2, options and her own answer')
    check(pg.evaluate("document.querySelector('#yapqtop .qcard').getBoundingClientRect().top < document.querySelector('[data-sec=list]').getBoundingClientRect().top"), 'questions: the card comes before her to-dos')
    qc.locator('.qopt').first.click(); pg.wait_for_timeout(300)
    check('2 of 2' in pg.inner_text('#yapqtop .qcard').lower() and "kitchen" in pg.inner_text('#yapqtop .qcard').lower(), 'questions: tapping an answer shows her reply and the next question')
    pg.fill('#yapqtop form[data-qown] input', 'Saturday morning'); pg.press('#yapqtop form[data-qown] input', 'Enter'); pg.wait_for_timeout(1800)
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    check('updated' in pg.inner_text('#yapqtop').lower(), 'questions: after the last one, her sort updates with her answers')
    check(any(p['name'] == 'Sarah' and 'Oak Lane' in p['addr'] for p in st.get('people') or []), 'people: Sarah is saved with her address')
    pg.locator('.tab[data-go=me]').click(); pg.wait_for_timeout(400)
    card = pg.locator('#people .person').first
    check(card.count() == 1 and 'Oak Lane' in card.inner_text() and card.locator('a', has_text='Directions').count() == 1 and card.locator('[data-pcopy]').count() == 1, 'people: You shows her card with Directions and Copy address')
    check(errs == [], f'find and people: no page errors {errs}')
    pg.close()
    # done today, tonight's card, repeats and the month, handled (owner, 2026-12-15)
    import datetime
    T = datetime.date.today(); I = lambda d: d.isoformat()
    LOG = [{'t': 'Walk Hopie', 'd': I(T.replace(day=1)), 'a': 'self'}, {'t': 'Walk Hopie', 'd': I(T.replace(day=2)) if T.day >= 2 else I(T), 'a': 'self'}, {'t': 'Walk Hopie', 'd': I(T), 'a': 'self'}, {'t': 'Story time with Leo', 'd': I(T), 'a': 'kids'}]
    two_ago = I(T - datetime.timedelta(days=2))
    ST = dict(MEMBER, moves=[{'t': 'Reply to the Henderson order', 'd': False, 'f': []}, {'t': 'Pay the electric bill', 'd': False, 'f': []}], movesDate=I(T), doneLog=LOG, eveAt='00:00',
              repeats=[{'id': 'rdaily', 't': 'Water the plants', 'freq': 'day', 'start': two_ago, 'last': two_ago, 'f': []}])
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '/'); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", ST); pg.reload(); pg.wait_for_timeout(700)
    names = pg.locator('#moves li').all_inner_texts()
    check(sum('Water the plants' in n for n in names) == 1, 'repeats: a daily repeat missed for two days comes back once, not twice')
    pg.reload(); pg.wait_for_timeout(500)
    check(sum('Water the plants' in n for n in pg.locator('#moves li').all_inner_texts()) == 1, 'repeats: and opening the app again never adds a second one')
    pg.locator('#moves li', has_text='Reply to the Henderson').locator('input[data-i]').check(); pg.wait_for_timeout(700)
    check(pg.locator('#moves li', has_text='Reply to the Henderson').count() == 0, 'done: a ticked task leaves the list')
    check(pg.locator('#donebox').count() == 1 and 'Reply to the Henderson' in pg.inner_text('#donebox'), 'done: and lands in Done today')
    check('handled' in pg.inner_text('#toast').lower() or 'off your mind' in pg.inner_text('#toast').lower() or 'done' in pg.inner_text('#toast').lower(), 'done: a short celebration line')
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    check(any(x['t'] == 'Reply to the Henderson order' and x['d'] == I(T) and x['a'] == 'work' for x in st['doneLog']), 'done: kept with its day and its part of life (work)')
    pg.locator('#donebox [data-undone]').first.click(); pg.wait_for_timeout(300)
    check(pg.locator('#moves li', has_text='Reply to the Henderson').count() == 1, 'done: Undo puts it back on the list')
    check(pg.locator('#evecard .evecard').count() == 1 and 'handled today' in pg.inner_text('#evecard').lower(), "tonight: after her evening time, a card of what she handled")
    pg.locator('[data-eveclose]').click(); pg.wait_for_timeout(200)
    check(pg.locator('#evecard .evecard').count() == 0, 'tonight: once closed it stays closed today')
    pg.fill('#newmove', 'Take out the trash every Monday at 7pm'); pg.press('#newmove', 'Enter'); pg.wait_for_timeout(400)
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    r = next((x for x in st.get('repeats') or [] if x['t'] == 'Take out the trash'), None)
    check(r and r['freq'] == 'week' and r['days'] == [1] and r['time'] == '19:00', 'repeats: "every Monday at 7pm" typed in is kept as a repeat')
    check(r and not any(f['type'] in ('place', 'read') for f in r.get('f') or []), 'repeats: "take out the trash" is not read as takeout food')
    pg.locator('#moves li', has_text='Pay the electric bill').locator('.repbtn').click(); pg.wait_for_timeout(200)
    check(pg.locator('#repsheet .reppanel').is_visible(), 'repeats: the repeat button opens the repeat sheet')
    pg.locator('[data-rf="month"]').click(); pg.locator('[data-rm="1"]').click(); pg.locator('[data-repsave]').click(); pg.wait_for_timeout(300)
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    check(any(x['t'] == 'Pay the electric bill' and x['freq'] == 'month' and x['md'] == 1 for x in st['repeats']), 'repeats: every month on the 1st')
    pg.locator('#repbox > summary').click(); pg.wait_for_timeout(200)
    g = pg.locator('#repbox a', has_text='Google').evaluate_all('a=>a.map(x=>x.href)')
    check(any('recur=RRULE%3AFREQ%3DMONTHLY%3BBYMONTHDAY%3D1' in u for u in g), 'repeats: Add to Google sends the repeat rule')
    pg.evaluate("['more','wins'].forEach(k=>document.querySelector(`[data-sec=${k}]`).open=true)"); pg.locator('[data-recapopen]').click(); pg.wait_for_timeout(300)
    rt = pg.inner_text('#recapmine').lower()
    check('handled' in rt and 'moments with the kids' in rt, 'month: her month, handled, counted from what she ticked off')
    check(errs == [], f'done and repeats: no page errors {errs}')
    pg.close()
    # themes: seven, all one brand; members have all, the trial has blue and her own Life Designer color (owner, 2026-12-15)
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '/'); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s)); localStorage.setItem('feralina.galaxy.v1', JSON.stringify({northStar:'',items:[],source:'life-design',color:'peony'}));}", MEMBER); pg.reload(); pg.wait_for_timeout(500)
    check(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--page').trim()") == '#F6E5E2', 'themes: her Life Designer color is her theme until she picks another')
    pg.locator('.tab[data-go=me]').click(); pg.wait_for_timeout(300)
    check(pg.locator('.swatch').count() == 7 and pg.locator('.swatch.locked').count() == 0, 'themes: a member sees seven themes, none locked')
    pg.locator('.swatch[data-theme=harbor]').click(); pg.wait_for_timeout(200)
    check(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--page').trim()") == '#DCE3EC', 'themes: picking Harbor at Night changes the page at once')
    pg.reload(); pg.wait_for_timeout(400)
    check(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--page').trim()") == '#DCE3EC', 'themes: and it stays after a reload')
    pg.evaluate("()=>{ const s=JSON.parse(localStorage.getItem('feralina.dash.v2')); s.trialEnd=Date.now()+5*864e5; s.theme='harbor'; localStorage.setItem('feralina.dash.v2', JSON.stringify(s)); }"); pg.reload(); pg.wait_for_timeout(400)
    pg.locator('.tab[data-go=me]').click(); pg.wait_for_timeout(300)
    check(pg.locator('.swatch.locked').count() == 5 and pg.locator('.swatch[data-theme=blue].locked').count() == 0 and pg.locator('.swatch[data-theme=peony].locked').count() == 0, 'themes: on the trial, blue and her own color are open, five say for members')
    check(pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--page').trim()") == '#F6E5E2', 'themes: a members-only theme falls back to her own color on the trial')
    pg.locator('.swatch[data-theme=golden]').click(); pg.wait_for_timeout(200)
    check('membership' in pg.inner_text('#toast').lower(), 'themes: tapping a locked theme says it comes with membership, with no charge')
    check(errs == [], f'themes: no page errors {errs}')
    pg.close()
    # the Galaxy moves gently (orbit in the app), and stays still when she has asked for reduced motion
    for rm in ['no-preference', 'reduce']:
        c2 = b.new_context(viewport={'width': 390, 'height': 844}, reduced_motion=rm); pg = c2.new_page()
        pg.goto(BASE + '/'); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(Object.assign({}, s, {closeness:{home:5,love:3,joy:1}})));}", MEMBER); pg.reload()
        pg.click('.tab[data-go=galaxy]'); pg.wait_for_timeout(400)
        t1 = pg.evaluate("[...document.querySelectorAll('#galaxy g[data-area]')].map(g=>g.getAttribute('transform'))"); pg.wait_for_timeout(700)
        t2 = pg.evaluate("[...document.querySelectorAll('#galaxy g[data-area]')].map(g=>g.getAttribute('transform'))")
        if rm == 'reduce': check(all(x is None for x in t2), 'galaxy is still with reduced motion')
        else: check(len(t2) > 0 and t1 != t2 and pg.locator('#galaxy .nstw').count() > 10, 'galaxy planets orbit and stars twinkle')
        c2.close()
    b.close()
print(f'\n{passed} passed, {failed} failed'); sys.exit(1 if failed else 0)

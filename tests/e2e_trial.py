"""No-card free trial and paywall, in the browser with the server answers stubbed. Run against the mock server.
Start free: name and email only, then the sign-in code. Free days over (402): the paywall, data kept, Keep Feralina opens Stripe."""
import json, sys
from playwright.sync_api import sync_playwright
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8790').rstrip('/')
passed = failed = 0
def check(c, n):
    global passed, failed
    print(('ok    ' if c else 'FAIL  ') + n); passed += bool(c); failed += (not c)
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, service_workers='block')
    # 1. A visitor starts free from a link: name and email only.
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); seen = []
    def ai(route, *_):
        d = json.loads(route.request.post_data or '{}'); seen.append(d)
        if d.get('task') == 'trial': return route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'trialEnd': 4102444800000}))
        if d.get('task') == 'code': return route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'email': d['email'], 'session': 'sess.x'}))
        return route.continue_()
    pg.route('**/api/ai', ai)
    pg.goto(BASE + '/'); pg.evaluate("localStorage.clear()"); pg.goto(BASE + '/?start=trial'); pg.wait_for_timeout(900)
    t = pg.locator('.sheet .member .ttile')
    check(t.is_visible(), 'Start free opens the name-and-email form, no checkout page')
    check('card' in t.inner_text().lower() and 'no card' in t.inner_text().lower(), 'the form says no card is needed')
    t.locator('.tname').fill('Maya'); t.locator('.temail').fill('maya@example.com'); t.locator('.toptin').check(); t.locator('.tgo').click(); pg.wait_for_timeout(500)
    tr = [d for d in seen if d.get('task') == 'trial']
    check(tr and tr[0].get('name') == 'Maya' and tr[0].get('email') == 'maya@example.com' and tr[0].get('optin') is True, 'she sends only her name, email and her email opt-in')
    box = pg.locator('.sheet .member .mcodebox')
    check(box.is_visible() and 'Welcome, Maya' in pg.locator('.sheet .member .mtile .mtile-h').inner_text(), 'then the code box, welcoming her by name')
    pg.locator('.sheet .member .mpin').fill('123456'); pg.wait_for_timeout(700)
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    check(st.get('memberOk') and st.get('trialEnd') == 4102444800000, 'the code signs her in and the app knows when her free days end')
    check(errs == [], f'no page errors {errs}')
    pg.close()
    # 2. Her free days are over: the server answers 402, the paywall shows, her lists stay.
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); bills = []
    pg.route('**/api/ai', lambda route, *_: route.fulfill(status=402, content_type='application/json', body='{"error":"trial_ended"}') if json.loads(route.request.post_data or '{}').get('task') != 'trial' else route.continue_())
    def bill(route, *_):
        bills.append(json.loads(route.request.post_data or '{}'))
        return route.fulfill(status=200, content_type='application/json', body=json.dumps({'url': BASE + '/?stripe=stub', 'id': 'cs_test_abcdefghijklmnop'}))
    pg.route('**/api/billing', bill)
    pg.goto(BASE + '/'); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", {'name': 'Maya', 'known': True, 'galaxyAsked': True, 'memberOk': True, 'session': 'sess.x', 'memberEmail': 'maya@example.com', 'trialEnd': 1000, 'renewedAt': 0, 'moves': [{'id': 'm1', 't': 'Book the dentist', 'd': False}]})
    pg.reload(); pg.wait_for_timeout(1200)
    pw = pg.locator('#paywall')
    check(pw.count() == 1 and pw.is_visible(), 'when her free days end, the paywall appears')
    check('safe' in pw.inner_text().lower() and '$29' in pw.inner_text(), 'it says her things are safe and shows the price')
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    check(any(m.get('t') == 'Book the dentist' for m in st.get('moves', [])), 'her to-dos are kept behind the paywall')
    pg.reload(); pg.wait_for_timeout(900)
    check(pg.locator('#paywall').count() == 1, 'the paywall stays until she subscribes or signs in')
    pg.locator('#paywall .pwgo').click(); pg.wait_for_timeout(800)
    check(bills and bills[0].get('task') == 'checkout' and bills[0].get('email') == 'maya@example.com', 'Keep Feralina opens Stripe checkout with her email')
    check(errs == [], f'no page errors {errs}')
    # 3. The owner's dashboard: today's sign-ups, where everyone stands, the list and the opted-in download.
    import time
    now = int(time.time() * 1000); D = 864e5
    people = [{'email': 'a@x.com', 'name': 'Ana Ruiz', 'status': 'free_trial', 'source': 'stan', 'optin': True, 'created': now - 3600e3, 'trial_end': now + 13 * D},
              {'email': 'b@x.com', 'name': 'Bea', 'status': 'free_trial', 'source': 'app', 'optin': False, 'created': now - 12 * D, 'trial_end': now + 2 * D},
              {'email': 'c@x.com', 'name': 'Cara', 'status': 'active', 'source': 'stripe', 'optin': True, 'created': now - 20 * D, 'trial_end': 0},
              {'email': 'd@x.com', 'name': 'Dee', 'status': 'free_trial', 'source': 'app', 'optin': True, 'created': now - 16 * D, 'trial_end': now - 2 * D}]
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/api/ai', lambda route, *_: route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'now': now, 'people': people, 'stanMembers': 3})) if json.loads(route.request.post_data or '{}').get('task') == 'owner' else route.continue_())
    pg.goto(BASE + '/'); pg.evaluate("localStorage.setItem('feralina.dash.v2', JSON.stringify({memberOk:true,session:'s.x',memberEmail:'hello@aprilkensington.com',known:true,galaxyAsked:true}))")
    pg.goto(BASE + '/?owner=1'); pg.wait_for_timeout(1200)
    o = pg.locator('#owner')
    txt = o.inner_text() if o.count() else ''
    check(o.count() == 1 and 'new today' in txt and 'opted in' in txt.lower(), 'the owner dashboard opens with the day\'s numbers')
    vals = pg.locator('#owner .owstats b').all_inner_texts()
    check(vals[:6] == ['1', '2', '1', '1', '1', '3'], f'counts: new today, on trial, ending soon, paying, ended, opted in {vals}')
    check(pg.locator('#owner tbody tr').count() == 4, 'everyone is in the list')
    pg.locator('#owner .owf[data-f="Opted in"]').click(); pg.wait_for_timeout(200)
    check(pg.locator('#owner tbody tr').count() == 3, 'the Opted in filter shows only women who said yes to emails')
    with pg.expect_download() as dl: pg.locator('#owner .owopt').click()
    body = open(dl.value.path()).read()
    check(body.startswith('First Name,Last Name,Email') and 'a@x.com' in body and 'b@x.com' not in body, 'the Stan download has the right columns and only opted-in emails')
    check(errs == [], f'no page errors {errs}')
    pg.screenshot(path='/tmp/owner-dash.png', full_page=False)
    b.close()
print(f'\n{passed} passed, {failed} failed'); sys.exit(1 if failed else 0)

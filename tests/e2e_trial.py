"""No-card free trial and paywall, in the browser with the server answers stubbed. Run against the mock server.
Welcome: one email box, then the sign-in code. Free days over (402): the paywall, data kept, Keep Feralina opens Stripe."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _fast import fast
import json, sys
from playwright.sync_api import sync_playwright
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8790').rstrip('/')
passed = failed = 0
def check(c, n):
    global passed, failed
    print(('ok    ' if c else 'FAIL  ') + n); passed += bool(c); failed += (not c)
with sync_playwright() as p:
    b = fast(p.chromium.launch()); ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, service_workers='block')
    # 1. From Stan's thank-you link, or a first visit: Welcome, and one email box. No sign-up form.
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e))); seen = []
    def ai(route, *_):
        d = json.loads(route.request.post_data or '{}'); seen.append(d)
        if d.get('task') == 'signin': return route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'trialEnd': 4102444800000}))
        if d.get('task') == 'code': return route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'email': d['email'], 'name': 'Maya', 'session': 'sess.x'}))
        return route.continue_()
    pg.route('**/api/ai', ai)
    pg.goto(BASE + '/'); pg.evaluate("localStorage.clear()"); pg.goto(BASE + '/?start=trial'); pg.wait_for_timeout(900)
    w = pg.locator('.wsign')
    check(w.is_visible() and 'Clients, sign in.' in w.inner_text() and 'Enter the email you used to sign up' in w.inner_text() and pg.locator('.landbg .vcover').count() == 1, 'first thing she sees: the velvet cover and Clients, sign in (owner, 2026-12-13)')
    check(w.locator('.lyes').get_attribute('aria-pressed') == 'true' and w.locator('.wemail').is_visible() and not w.locator('.wpin').is_visible(), 'I\'m a client is chosen: one email box')
    w.locator('.lno').click(); pg.wait_for_timeout(150)
    check(w.locator('.lsign').is_visible() and 'Hire FERALINA' in w.locator('.lsign').inner_text() and 'become-a-founding-member' in (w.locator('.lsign').get_attribute('href') or '') and 'no card' in w.inner_text().lower() and not w.locator('.wemail').is_visible(), 'Not yet: Hire FERALINA goes to Stan, no card needed')
    w.locator('.lyes').click(); pg.wait_for_timeout(150)
    w.locator('.wemail').fill('maya@example.com'); w.locator('.wsend').click(); pg.wait_for_timeout(500)
    si = [d for d in seen if d.get('task') == 'signin']
    check(si and si[0].get('email') == 'maya@example.com' and si[0].get('start') is True and set(si[0]) <= {'task', 'email', 'start', 'name'}, 'she sends only her email (a new email starts her free days)')
    check(w.locator('.wpin').is_visible() and 'on its way' in w.inner_text(), 'then the code box')
    w.locator('.wpin').fill('123456'); pg.wait_for_timeout(700)
    st = pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    check(st.get('memberOk') and st.get('trialEnd') == 4102444800000 and pg.locator('.wsign').count() == 0, 'the code signs her in and the app knows when her free days end')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(300)
    check('Maya' in pg.inner_text('#greet') and pg.locator('#askname').is_hidden(), 'her name from sign-up is in the greeting')
    check(errs == [], f'no page errors {errs}')
    pg.close()
    # 1a. A client Feralina doesn't know by name: she asks once, under the greeting.
    pg = ctx.new_page(); pg.goto(BASE + '/'); pg.evaluate("localStorage.setItem('feralina.dash.v2', JSON.stringify({memberOk:true,session:'s.x',known:true,galaxyAsked:true,welcomeSeen:true,setup:{done:true,offered:true}}))"); pg.reload(); pg.wait_for_timeout(900)
    pg.evaluate("()=>document.querySelectorAll('.sheet-bg').forEach(e=>e.remove())")
    check(pg.locator('#askname').is_visible(), 'no name yet: What should I call you? under the greeting')
    pg.fill('#asknamein', 'April'); pg.locator('#askname button').click(); pg.wait_for_timeout(300)
    check('April' in pg.inner_text('#greet') and pg.locator('#askname').is_hidden(), 'once she answers, the greeting says her name')
    pg.close()
    # 1a2. Before connecting email: plain words and a checkbox (Legal, 2026-12-14).
    pg = ctx.new_page(); errs2 = []; pg.on('pageerror', lambda e: errs2.append(str(e)))
    pg.goto(BASE + '/'); pg.evaluate("localStorage.setItem('feralina.dash.v2', JSON.stringify({name:'Ana',member:'TEST',memberOk:true,known:true,galaxyAsked:true,welcomeSeen:true,setup:{done:true,offered:true}}))"); pg.reload(); pg.wait_for_timeout(800)
    pg.evaluate("()=>document.querySelectorAll('.sheet-bg').forEach(e=>e.remove())")
    pg.evaluate("()=>document.querySelector(\".tab[data-go='inbox']\").click()"); pg.wait_for_timeout(300)
    pg.locator('[data-mcadd="gmail"]').first.click(); pg.wait_for_timeout(400)
    c = pg.locator('.mconsent')
    check(c.is_visible() and 'Read only' in c.inner_text() and 'train' in c.inner_text() and ('aprilkensington.com' in c.inner_text() or 'Continue to Google' not in c.inner_text()), 'Connect Gmail first explains, in plain words, what she is agreeing to (and names Google only when Google sign-in is on)')
    check(pg.locator('#mcyes').is_disabled(), 'Continue stays off until she ticks the box')
    pg.locator('#mcok').check(); check(pg.locator('#mcyes').is_enabled(), 'ticking the box turns Continue on')
    pg.screenshot(path='/tmp/consent.png')
    pg.locator('#mcno').click(); pg.wait_for_timeout(200)
    check(pg.locator('.mconsent').count() == 0 and not json.loads(pg.evaluate("localStorage.getItem('feralina.dash.v2')")).get('mailConsent'), 'Not now keeps nothing')
    check(errs2 == [], f'no page errors {errs2}')
    pg.close()
    # 1b. Look around first: the welcome steps aside and does not come back on its own; Start free brings it back.
    pg = ctx.new_page(); pg.goto(BASE + '/'); pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(900)
    check(pg.locator('.wsign').is_visible(), 'a first visit opens the welcome')
    pg.locator('.wsign .wlook').click(); pg.reload(); pg.wait_for_timeout(900)
    check(pg.locator('.wsign').count() == 0, 'after Look around first it stays out of her way')
    pg.click('#joingo'); pg.wait_for_timeout(400)
    check(pg.locator('.wsign').is_visible(), 'Start free opens the same welcome')
    pg.close()
    # 1c. An email whose free days are over goes straight to the paywall.
    pg = ctx.new_page()
    pg.route('**/api/ai', lambda route, *_: route.fulfill(status=200, content_type='application/json', body='{"ok":true,"ended":true}') if json.loads(route.request.post_data or '{}').get('task') == 'signin' else route.continue_())
    pg.route('**/api/billing', lambda route, *_: route.fulfill(status=200, content_type='application/json', body='{}'))
    pg.goto(BASE + '/'); pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(900)
    pg.locator('.wsign .wemail').fill('done@example.com'); pg.locator('.wsign .wsend').click(); pg.wait_for_timeout(600)
    check(pg.locator('#paywall').is_visible(), 'a used-up email sees the paywall')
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
    check('still here on this device' in pw.inner_text().lower() and 'safe' not in pw.inner_text().lower() and '$29' in pw.inner_text(), 'it says her things are still on this device, without promising safekeeping, and shows the price')
    check('Life Designer are included' in pw.inner_text() and '$24 value' in pw.inner_text() and '$12' not in pw.inner_text() and pw.locator('.pwperk li').count() == 4, 'the paywall includes the Life Designer, with what it gives her (owner, 2026-12-13)')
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
    people = [{'email': 'a@x.com', 'name': 'Ana Ruiz', 'status': 'free_trial', 'source': 'stan', 'optin': True, 'created': now - 60e3, 'trial_end': now + 13 * D},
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

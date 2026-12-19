"""One workspace per person on a shared device. Signing out either locks her information on the device or clears it,
by her choice; a signed-out visitor or a different account never sees it; nothing is deleted without a confirmation;
and a failed reminder cancellation is reported, never hidden. Run against the mock server."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _fast import fast
import json, time
from playwright.sync_api import sync_playwright
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8790').rstrip('/')
FUT = time.strftime('%Y-%m-%dT09:00:00.000Z', time.gmtime(time.time() + 5 * 86400))
def member(email, todo):
    return {'name': 'April', 'known': True, 'galaxyAsked': True, 'welcomeSeen': True, 'memberOk': True, 'memberEmail': email, 'session': 'sess.' + email, 'renewedAt': 1, 'shareHealth': False, 'mailSample': False,
            'moves': [{'t': todo, 'd': False}], 'list': [{'t': 'Oat milk', 'd': False, 'cat': 'groceries'}], 'secOpen': {'all': True},
            'purchases': [{'id': 'p1', 'merchant': 'Zara', 'item': 'Blue dress', 'total': '89.00', 'currency': '$', 'bought': '', 'order': '', 'returnBy': '', 'returnByQuote': '', 'status': 'kept', 'refund': '', 'src': 'said', 'review': False, 'remind': '3', 'remId': '', 'errand': False, 'receipt': False}],
            'reminders': [{'id': 'r1', 't': 'Return Blue dress to Zara', 'at': FUT, 'sent': False, 'shown': False, 'synced': True}]}
passed = failed = 0
def check(c, n):
    global passed, failed
    print(('ok    ' if c else 'FAIL  ') + n); passed += bool(c); failed += (not c)
S = "JSON.parse(localStorage.getItem('feralina.dash.v2')||'null')"
V = "JSON.parse(localStorage.getItem('feralina.vault.v1')||'{}')"
def sign_in(pg, email):
    pg.goto(BASE + '/?start=trial'); pg.wait_for_timeout(900); w = pg.locator('.wsign')
    w.locator('.wemail').fill(email); w.locator('.wsend').click(); pg.wait_for_timeout(500); w.locator('.wpin').fill('123456'); pg.wait_for_timeout(900)
    pg.keyboard.press('Escape'); pg.wait_for_timeout(400)
    for _ in range(3):
        if pg.locator('.sheet-bg').count(): pg.evaluate("document.querySelectorAll('.sheet-bg #sheetX').forEach(x=>x.click())"); pg.wait_for_timeout(300)
def open_settings(pg):
    pg.evaluate("document.querySelector('[data-go=me]').click()"); pg.wait_for_timeout(500)
with sync_playwright() as p:
    b = fast(p.chromium.launch()); ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    rem = {'mode': 'ok', 'clear': 0, 'items': []}
    def ai(route, *_):
        d = json.loads(route.request.post_data or '{}')
        if d.get('task') == 'signin': return route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True}))
        if d.get('task') == 'code': return route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'email': d['email'], 'name': '', 'session': 'sess.' + d['email']}))
        if d.get('task') == 'renew': return route.fulfill(status=200, content_type='application/json', body='{"ok":true}')
        return route.continue_()
    def remind(route, *_):
        d = json.loads(route.request.post_data or '{}')
        if d.get('task') == 'clear':
            rem['clear'] += 1
            return route.abort() if rem['mode'] == 'fail' else route.fulfill(status=200, content_type='application/json', body='{"ok":true,"cleared":1}')
        return route.fulfill(status=200, content_type='application/json', body=json.dumps({'ok': True, 'items': rem['items'], 'key': ''}))
    pg.route('**/api/ai', ai); pg.route('**/api/remind**', remind)
    A, Bm = 'april@example.com', 'bea@example.com'
    pg.goto(BASE + '/'); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", member(A, 'Call the vet for April')); pg.reload(); pg.wait_for_timeout(600)
    check(pg.evaluate(S).get('owner') == A and 'Call the vet for April' in pg.inner_text('#moves'), 'existing member: her information is still there and is now marked as hers')

    # sign out: the choice is explained, and Cancel changes nothing
    open_settings(pg); pg.click('#signout'); pg.wait_for_selector('.sheet [data-pick="lock"]', timeout=3000); sh = pg.inner_text('.sheet')
    check('kept on this device only' in sh and 'not saved to your account' in sh and 'Sign out and lock' in sh and 'Sign out and clear this device' in sh and 'shared or borrowed device' in sh, 'sign out: says where her information lives and offers lock or clear')
    pg.click('.sheet [data-pick="cancel"]'); pg.wait_for_timeout(300)
    check(pg.evaluate(S).get('memberOk') is True, 'sign out: Cancel leaves her signed in with everything in place')

    # lock: hidden from a signed-out visitor, nothing deleted
    pg.click('#signout'); pg.click('.sheet [data-pick="lock"]'); pg.wait_for_timeout(700)
    st, v = pg.evaluate(S), pg.evaluate(V)
    check(not st.get('memberOk') and not st.get('session') and not st.get('purchases') and not st.get('moves') and not st.get('reminders'), 'lock: the signed-out app holds none of her information')
    check(A in v and 'Call the vet for April' in v[A]['d']['feralina.dash.v2'] and 'sess.' not in v[A]['d']['feralina.dash.v2'], 'lock: her information is kept on the device, without her sign-in session')
    pg.click('.tab[data-go=today]'); pg.wait_for_timeout(300); body = pg.inner_text('body')
    check('Call the vet for April' not in body and 'Blue dress' not in body, 'lock: a signed-out visitor does not see her to-dos or purchases')
    note = pg.inner_text('#vaultnote')
    check('locked on this device' in note.lower() and 'a\u2022\u2022\u2022@example.com' in note and A not in note and 'not saved to an account' in note, 'lock: a note says whose information is locked, with the email masked, and that it is not on an account')
    pg.reload(); pg.wait_for_timeout(600); pg.click('.tab[data-go=shop]') if pg.locator('.tab[data-go=shop]').is_visible() else None; pg.wait_for_timeout(300)
    check('Blue dress' not in pg.inner_text('body') and A in pg.evaluate(V), 'lock: still hidden and still kept after reopening the app')

    # a different account on the same browser gets its own empty workspace
    sign_in(pg, Bm); st = pg.evaluate(S)
    check(st.get('memberOk') and st.get('owner') == Bm and not st.get('purchases') and 'Call the vet for April' not in json.dumps(st), 'other account: signs in to an empty workspace of its own')
    pg.click('.tab[data-go=today]'); pg.wait_for_timeout(300)
    check('Call the vet for April' not in pg.inner_text('body') and pg.inner_text('#vaultnote').strip() == '' and A in pg.evaluate(V), 'other account: cannot see the first person\u2019s information, which stays locked')
    pg.fill('#newmove', 'Bea books the plumber'); pg.press('#newmove', 'Enter'); pg.wait_for_timeout(400)
    open_settings(pg); pg.click('#signout'); pg.click('.sheet [data-pick="lock"]'); pg.wait_for_timeout(700)
    check(set(k for k in pg.evaluate(V)) >= {A, Bm}, 'two people: each has a separate locked workspace on the device')

    # the first person signs in again and gets everything back
    sign_in(pg, A); st = pg.evaluate(S); pg.click('.tab[data-go=today]'); pg.wait_for_timeout(400)
    check(st.get('owner') == A and st.get('session') == 'sess.' + A and [m['t'] for m in st['moves']] == ['Call the vet for April'] and st['purchases'][0]['item'] == 'Blue dress' and st['list'][0]['t'] == 'Oat milk', 'sign in again: her to-dos, list and purchases are back exactly as she left them')
    check(A not in pg.evaluate(V) and Bm in pg.evaluate(V) and 'Bea books the plumber' not in json.dumps(st), 'sign in again: only her own workspace opened')

    # clear this device at sign-out: two confirmations, reminders cancelled first, failure reported
    rem['mode'] = 'fail'
    open_settings(pg); pg.click('#signout'); pg.click('.sheet [data-pick="clear"]'); pg.wait_for_selector('.sheet [data-pick="backup"]', timeout=3000); sh = pg.inner_text('.sheet')
    check('permanently removes' in sh and 'cancels the reminders' in sh and 'Nothing is saved to your account' in sh and 'Save a backup' in sh, 'clear: a second confirmation says exactly what is removed and offers a backup')
    pg.click('.sheet [data-pick="clear"]'); pg.wait_for_selector('.sheet [data-pick="retry"]', timeout=4000); sh = pg.inner_text('.sheet')
    st = pg.evaluate(S)
    check('Reminders not cancelled' in sh and 'nothing has been cleared yet' in sh and '1 reminder is still set' in sh and st.get('memberOk') and st['purchases'], 'clear: when the server cannot be reached, nothing is cleared and she is told why')
    pg.click('.sheet [data-pick="cancel"]'); pg.wait_for_timeout(300)
    check(pg.evaluate(S).get('memberOk') is True and pg.evaluate(S)['purchases'], 'clear: cancelling there leaves everything as it was')
    pg.click('#signout'); pg.click('.sheet [data-pick="clear"]'); pg.click('.sheet [data-pick="clear"]'); pg.wait_for_selector('.sheet [data-pick="anyway"]', timeout=4000); pg.click('.sheet [data-pick="anyway"]'); pg.wait_for_selector('.sheet [data-pick="ok"]', timeout=4000); sh = pg.inner_text('.sheet')
    check('Not everything was cleared' in sh and 'could not be cancelled and may still arrive' in sh, 'clear anyway: the report says plainly that reminders may still arrive')
    pg.click('.sheet [data-pick="ok"]'); pg.wait_for_timeout(400); st = pg.evaluate(S)
    check(not st.get('memberOk') and not st.get('purchases') and A not in pg.evaluate(V) and 'Blue dress' not in pg.inner_text('body'), 'clear anyway: she is signed out and her information is gone from the device')
    check(Bm in pg.evaluate(V), 'clear: the other person\u2019s locked information is untouched')

    # start fresh while signed in: reminders are cancelled on the server and she stays signed in
    rem['mode'] = 'ok'; n0 = rem['clear']
    pg.evaluate("s=>{localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", member(A, 'Call the vet for April')); pg.reload(); pg.wait_for_timeout(600)
    open_settings(pg); pg.evaluate("document.querySelector('#reset').click()"); pg.wait_for_selector('.sheet [data-pick="clear"]', timeout=3000); pg.click('.sheet [data-pick="clear"]'); pg.wait_for_timeout(1200); st = pg.evaluate(S)
    check(rem['clear'] == n0 + 1 and 'reminders are cancelled' in pg.inner_text('#toast') and st.get('memberOk') and not st.get('purchases') and not st.get('reminders') and not st.get('moves'), 'start fresh: server reminders are cancelled, her information is cleared, and she stays signed in')

    # someone's locked information can be removed only by its owner: a signed-out visitor has no way to delete it
    open_settings(pg); pg.click('#signout'); pg.click('.sheet [data-pick="lock"]'); pg.wait_for_timeout(1800)
    pg.evaluate("document.querySelectorAll('.sheet-bg #sheetX').forEach(x=>x.click())"); pg.wait_for_timeout(400); pg.click('.tab[data-go=today]'); pg.wait_for_timeout(300)
    check(Bm in pg.evaluate(V) and pg.locator('#vaultnote [data-vdrop]').count() == 0 and 'locked on this device' in pg.inner_text('#vaultnote').lower(), 'locked information: a signed-out visitor is shown no way to remove it')
    pg.evaluate("k=>{ const b=document.createElement('button'); b.dataset.vdrop=k; document.querySelector('#vaultnote').appendChild(b); b.click(); }", Bm); pg.wait_for_timeout(400)
    check(Bm in pg.evaluate(V) and not pg.locator('.sheet [data-pick="drop"]').count(), 'locked information: a forged remove button does nothing while signed out')

    # a beta tester whose sign-in ended before this update: locked on opening, never deleted
    old = member('beta@example.com', 'Beta tester keeps this'); old['memberOk'] = False; old['session'] = ''
    pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", old); pg.reload(); pg.wait_for_timeout(700)
    v = pg.evaluate(V)
    check('beta@example.com' in v and 'Beta tester keeps this' in v['beta@example.com']['d']['feralina.dash.v2'] and 'Beta tester keeps this' not in pg.inner_text('body'), 'beta tester, sign-in ended: her information is locked on opening and nothing is deleted')
    sign_in(pg, 'beta@example.com'); st = pg.evaluate(S)
    check([m['t'] for m in st['moves']] == ['Beta tester keeps this'] and st['purchases'][0]['item'] == 'Blue dress', 'beta tester: signing in again brings everything back')
    # a guest who never had an account keeps using the app as before
    pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", {'name': 'Guest', 'known': True, 'galaxyAsked': True, 'welcomeSeen': True, 'moves': [{'t': 'Guest note stays', 'd': False}]}); pg.reload(); pg.wait_for_timeout(600)
    check('Guest note stays' in pg.inner_text('#moves') and pg.evaluate(V) == {}, 'guest with no account: nothing is locked or removed')
    # historical information with no owner recorded (a tester who chose Sign out before this update): never handed to the next sign-in
    SET = "s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}"
    def legacy(todo, email=''):
        o = member('x@example.com', todo); o['memberOk'] = False; o['session'] = ''; o['memberEmail'] = ''; o['email'] = email; return o
    def lk(v): return [k for k in v if k.startswith('_legacy:')]
    pg.evaluate(SET, legacy('Unowned private note')); pg.reload(); pg.wait_for_timeout(700); v = pg.evaluate(V); body = pg.inner_text('body')
    check(len(lk(v)) == 1 and 'Unowned private note' in v[lk(v)[0]]['d']['feralina.dash.v2'] and 'Unowned private note' not in body, 'unowned history: set aside and locked on opening, nothing deleted')
    check('locked on this device' in pg.inner_text('#vaultnote').lower() and 'Download it' not in pg.inner_text('#vaultnote') and 'Delete it' not in pg.inner_text('#vaultnote'), 'unowned history: a signed-out visitor can neither read, download nor delete it')
    sign_in(pg, Bm); pg.wait_for_timeout(900); st, v, note = pg.evaluate(S), pg.evaluate(V), pg.inner_text('#vaultnote')
    check(st.get('owner') == Bm and 'Unowned private note' not in json.dumps(st) and 'Unowned private note' not in pg.inner_text('body'), 'unowned history: a different person who signs in is given none of it')
    check(len(lk(v)) == 1 and not v[lk(v)[0]].get('mine') and 'could not be matched' in note and 'Download it' not in note and 'Delete it' not in note, 'unowned history: stays locked for her, with no way to open, download or delete it')
    pg.evaluate("k=>{ const b=document.createElement('button'); b.dataset.vdrop=k; b.dataset.vsave=k; document.querySelector('#vaultnote').appendChild(b); b.click(); }", lk(v)[0]); pg.wait_for_timeout(400)
    check(len(lk(pg.evaluate(V))) == 1 and not pg.locator('.sheet [data-pick]').count(), 'unowned history: a forged download or delete button does nothing')
    # an email written inside it is not proof of ownership
    pg.evaluate(SET, legacy('Email inside is not proof', A)); pg.reload(); pg.wait_for_timeout(700)
    sign_in(pg, A); pg.wait_for_timeout(1000); st, v = pg.evaluate(S), pg.evaluate(V)
    check('Email inside is not proof' not in json.dumps(st) and len(lk(v)) == 1 and not v[lk(v)[0]].get('mine') and 'could not be matched' in pg.inner_text('#vaultnote'), 'recovery: a matching email saved inside it does not open it')
    # proof: this device's reminders are held by the server under her verified account
    pg.evaluate(SET, legacy('Proven by reminder')); pg.reload(); pg.wait_for_timeout(700)
    rem['items'] = [{'id': 'r1'}]; sign_in(pg, A); pg.wait_for_timeout(1000); st = pg.evaluate(S); rem['items'] = []
    check([m['t'] for m in st['moves']] == ['Proven by reminder'] and not lk(pg.evaluate(V)), 'recovery: its reminders are on her account, so it opens for her')
    # proven hers, but she already has information here: kept apart, hers to download or delete
    pg.evaluate("s=>{ const st=JSON.parse(localStorage.getItem('feralina.dash.v2')); localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s)); }", legacy('Older note of hers', A)); pg.reload(); pg.wait_for_timeout(700)
    pg.evaluate("a=>{ const V=JSON.parse(localStorage.getItem('feralina.vault.v1')); V[a]={who:a,at:Date.now(),d:{'feralina.dash.v2':JSON.stringify({name:'April',known:true,welcomeSeen:true,galaxyAsked:true,owner:a,moves:[{t:'Current note',d:false}]})}}; localStorage.setItem('feralina.vault.v1',JSON.stringify(V)); }", A)
    rem['items'] = [{'id': 'r1'}]; sign_in(pg, A); pg.wait_for_timeout(1000); st, v, note = pg.evaluate(S), pg.evaluate(V), pg.inner_text('#vaultnote'); rem['items'] = []
    check([m['t'] for m in st['moves']] == ['Current note'] and len(lk(v)) == 1 and v[lk(v)[0]].get('mine') == A and 'Download it' in note and 'Delete it' in note, 'recovery: when she already has information here, the older set is kept apart for her to download or delete')
    # a guest who starts after this update still keeps what she added when she signs in for the first time
    pg.evaluate("localStorage.clear()"); pg.goto(BASE + '/?start=trial'); pg.wait_for_timeout(800)
    pg.evaluate("()=>{ const s=JSON.parse(localStorage.getItem('feralina.dash.v2')||'{}'); s.fresh=true; s.welcomeSeen=true; s.known=true; s.moves=[{t:'New guest note',d:false}]; localStorage.setItem('feralina.dash.v2',JSON.stringify(s)); }"); pg.reload(); pg.wait_for_timeout(600)
    sign_in(pg, 'new@example.com'); pg.wait_for_timeout(800); st = pg.evaluate(S)
    check('New guest note' in [m['t'] for m in st['moves']] and not lk(pg.evaluate(V)), 'new guest: what she added before her first sign-in stays with her')
    check(errs == [], f'no page errors {errs}')
    pg.close(); b.close()
print(f'\n{passed} passed, {failed} failed'); sys.exit(1 if failed else 0)

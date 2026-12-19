"""Purchases & returns in Shopping (phase 1). She tells Feralina about a purchase in words or with a receipt,
checks what was found, and Feralina keeps the return date, the status and the refund. A return date is never invented.
Run against the mock server."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _fast import fast
import json, datetime
from playwright.sync_api import sync_playwright
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8790').rstrip('/')
MEMBER = {'name': 'April', 'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True, 'shareHealth': False, 'mailSample': False, 'moves': [], 'secOpen': {'all': True},
          'list': [{'t': 'Oat milk', 'd': False, 'cat': 'groceries'}]}
D = lambda n: (datetime.date.today() + datetime.timedelta(days=n)).isoformat()
P = lambda **k: dict({'merchant': 'Nordstrom', 'item': 'Leather boots', 'total': '284.50', 'currency': '$', 'bought': D(-1), 'order': '', 'returnBy': '', 'returnByQuote': '', 'status': 'kept', 'refund': ''}, **k)
EMPTY = {"note": "Saved.", "feeling": "none", "risk": False, "today": [], "tomorrow": [], "week": [], "month": [], "waiting": [], "ideas": [], "worries": [], "letgo": [], "meals": [], "shopping": [], "remember": [], "remind": [], "questions": [], "answers": []}
passed = failed = 0
def check(c, n):
    global passed, failed
    print(('ok    ' if c else 'FAIL  ') + n); passed += bool(c); failed += (not c)
S = "JSON.parse(localStorage.getItem('feralina.dash.v2'))"
with sync_playwright() as p:
    b = fast(p.chromium.launch()); ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '/'); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", MEMBER); pg.reload(); pg.wait_for_timeout(500)
    reply = {'purchase': [P()], 'sort': dict(EMPTY), 'calls': 0, 'doc': 0, 'docv': {}}
    def ai(route, *_):
        d = json.loads(route.request.post_data or '{}')
        if d.get('task') == 'purchase': reply['calls'] += 1; return route.fulfill(status=200, content_type='application/json', body=json.dumps({'purchases': reply['purchase']}))
        if d.get('task') == 'sort': return route.fulfill(status=200, content_type='application/json', body=json.dumps(reply['sort']))
        return route.continue_()
    pg.route('**/api/ai', ai)
    def doc(route, *_):
        reply['doc'] += 1; return route.fulfill(status=200, content_type='application/json', body=json.dumps(reply['docv']))
    pg.route('**/api/document', doc)
    pg.route('**/api/remind**', lambda route, *_: route.fulfill(status=200, content_type='application/json', body='{"ok":true}'))

    pg.click('.tab[data-go=shop]'); pg.wait_for_timeout(400)
    check(pg.locator('#purwrap').is_visible() and 'Purchases & returns' in pg.inner_text('#purh'), 'section: Purchases & returns sits in Shopping')
    check('Nothing here yet' in pg.inner_text('#purlist') and pg.locator('#shoplist').is_visible() and 'Oat milk' in pg.inner_text('#shoplist'), 'section: an empty state, and her shopping list is untouched')

    # 1. her words, no return date stated: nothing is invented
    pg.click('#purgo'); pg.wait_for_timeout(200)
    check(reply['calls'] == 0 and 'what you bought' in pg.inner_text('#toast').lower(), 'words: an empty send asks for something, and nothing is sent')
    pg.fill('#purq', 'I bought leather boots at Nordstrom yesterday for $284.50'); pg.click('#purgo'); pg.wait_for_timeout(700)
    rev = '#purlist .purrev'
    check(reply['calls'] == 1 and pg.locator(rev).count() == 1 and pg.input_value('#purq') == '', 'words: one request, and a review card appears with the box cleared')
    check(pg.input_value(rev + ' [name=merchant]') == 'Nordstrom' and pg.input_value(rev + ' [name=item]') == 'Leather boots' and pg.input_value(rev + ' [name=total]') == '284.50' and pg.input_value(rev + ' [name=bought]') == D(-1), 'review: store, item, total and date are filled in for her')
    check(pg.input_value(rev + ' [name=returnBy]') == '' and 'left it empty' in pg.inner_text(rev + ' .purnote'), 'review: no return date was stated, so the field is empty and says so')
    check(pg.locator(rev + ' [name=keep]').count() == 0, 'review: no receipt was sent, so there is no keep-a-copy choice')
    pg.fill(rev + ' [name=item]', 'Brown leather boots'); pg.click(rev + ' button[type=submit]'); pg.wait_for_timeout(500)
    st = pg.evaluate(S)
    check(len(st['purchases']) == 1 and st['purchases'][0]['item'] == 'Brown leather boots' and st['purchases'][0]['review'] is False, 'review: her correction is saved')
    check(st['purchases'][0]['returnBy'] == '' and not st['purchases'][0]['remId'] and not any('boots' in r['t'].lower() for r in st.get('reminders', [])), 'no date: no reminder is made')
    check('No return date on file' in pg.inner_text('#purlist .purrow'), 'row: says plainly that there is no return date on file')

    # 2. a date the AI offers with no words behind it is dropped
    reply['purchase'] = [P(merchant='Zara', item='Blue dress', total='89.00', returnBy=D(25), returnByQuote='')]
    pg.fill('#purq', 'bought a blue dress at Zara'); pg.click('#purgo'); pg.wait_for_timeout(700)
    check(pg.input_value(rev + ' [name=returnBy]') == '', 'guard: a return date with no quoted words is not shown')
    # she adds the date herself
    pg.fill(rev + ' [name=returnBy]', D(10)); pg.select_option(rev + ' [name=remind]', '3'); pg.click(rev + ' button[type=submit]'); pg.wait_for_timeout(600)
    st = pg.evaluate(S); z = [x for x in st['purchases'] if x['merchant'] == 'Zara'][0]
    rem = [r for r in st.get('reminders', []) if r['id'] == z['remId']]
    check(z['returnBy'] == D(10) and z['returnBySrc'] == 'you', 'her date: saved and marked as hers')
    check(len(rem) == 1 and rem[0]['at'][:10] in (D(7), D(6)) and 'Blue dress' in rem[0]['t'], 'reminder: set three days before, naming the item')
    check('remind you' in pg.inner_text('#toast').lower(), 'reminder: she is told one was set')

    # 3. a stated deadline arrives with its words
    reply['purchase'] = [P(merchant='Sephora', item='Face serum', total='62.00', returnBy=D(29), returnByQuote='Returns accepted within 30 days of purchase', order='SE-1182')]
    pg.fill('#purq', 'ordered a face serum from Sephora, 30 day returns'); pg.click('#purgo'); pg.wait_for_timeout(700)
    check(pg.input_value(rev + ' [name=returnBy]') == D(29) and 'within 30 days' in pg.inner_text(rev + ' .purnote') and 'what you told me' in pg.inner_text(rev + ' .purnote'), 'stated date: shown with the exact words and where they came from')
    pg.select_option(rev + ' [name=remind]', 'none'); pg.click(rev + ' button[type=submit]'); pg.wait_for_timeout(500)
    st = pg.evaluate(S); se = [x for x in st['purchases'] if x['merchant'] == 'Sephora'][0]
    check(se['returnBy'] == D(29) and not se['remId'], 'reminder: Don\u2019t remind me makes none')
    # the same order again adds nothing
    pg.fill('#purq', 'ordered a face serum from Sephora'); pg.click('#purgo'); pg.wait_for_timeout(600)
    check(len(pg.evaluate(S)['purchases']) == 3 and pg.locator(rev).count() == 0, 'same order twice: no duplicate')

    # 4. status, the errand and the refund
    zid = z['id']
    pg.select_option(f'[data-purstatus="{zid}"]', 'to_return'); pg.wait_for_timeout(400)
    check(pg.inner_text('#meta-pur') == '1 to return' and 'Blue dress' in pg.inner_text('#pursum'), 'status: To return shows in the count and as the next to return')
    pg.click(f'[data-purtoday="{zid}"]'); pg.wait_for_timeout(400)
    st = pg.evaluate(S)
    check(any(m.get('pid') == zid and 'Return Blue dress to Zara' in m['t'] for m in st['moves']) and pg.locator(f'[data-purtoday="{zid}"]').count() == 0 and 'On your to-dos' in pg.inner_text(f'.purrow[data-id="{zid}"]'), 'errand: added to Today once, and the button is replaced')
    pg.click('.tab[data-go=today]'); pg.wait_for_timeout(400)
    check('Return Blue dress to Zara' in pg.inner_text('#moves'), 'errand: it is in Today\u2019s priorities')
    pg.click('.tab[data-go=shop]'); pg.wait_for_timeout(300)
    pg.select_option(f'[data-purstatus="{zid}"]', 'sent_back'); pg.wait_for_timeout(400)
    st = pg.evaluate(S); z = [x for x in st['purchases'] if x['id'] == zid][0]
    check('Refunds on the way: $89.00' in pg.inner_text('#pursum') and 'Refund on the way' in pg.inner_text(f'.purrow[data-id="{zid}"]'), 'refund: Sent back counts the refund as on the way')
    check(not z['remId'] and not any('Blue dress' in r['t'] for r in st.get('reminders', [])), 'refund: the return reminder is cleared once it is sent back')
    pg.select_option(f'[data-purstatus="{zid}"]', 'refunded'); pg.wait_for_timeout(400)
    check(pg.locator('#pursum').is_hidden() and pg.locator('.purdone').count() == 1 and 'Refunded \u00b7 1' in pg.inner_text('.purdone summary'), 'refund: Refunded leaves the total and moves under Refunded')

    # 5. a receipt: waits in the tray, is read once, and is kept only if she says so
    from PIL import Image
    Image.new('RGB', (600, 900), '#e8e0d0').save('/tmp/feralina_receipt_test.jpg')
    reply['docv'] = {'kind': 'other', 'title': 'your receipt', 'summary': '', 'tasks': [], 'appts': [], 'nothing_yet': False, 'unreadable': False,
                     'purchase': P(merchant='Anthropologie', item='Linen throw', total='128.00', returnBy=D(40), returnByQuote='Return by ' + D(40), order='AN-55')}
    with pg.expect_file_chooser() as fc: pg.click('#purwrap .docgo[data-pick=photo]')
    fc.value.set_files(['/tmp/feralina_receipt_test.jpg']); pg.wait_for_timeout(500)
    check(reply['doc'] == 0 and pg.locator('#purwrap .doctray li img').count() == 1, 'receipt: it waits in the tray and nothing is read yet')
    pg.evaluate("()=>{const b=document.querySelector('#purgo'); b.click(); b.click();}"); pg.wait_for_timeout(1500)
    check(reply['doc'] == 1 and pg.locator(rev).count() == 1 and pg.input_value(rev + ' [name=merchant]') == 'Anthropologie', 'receipt: read once, and the purchase comes up for review')
    check('your receipt' in pg.inner_text(rev + ' .purnote') and pg.input_value(rev + ' [name=returnBy]') == D(40), 'receipt: the return date is shown as coming from her receipt')
    check(pg.locator(rev + ' [name=keep]').count() == 1 and not pg.is_checked(rev + ' [name=keep]'), 'receipt: keeping a copy is offered and is off until she chooses it')
    pg.check(rev + ' [name=keep]'); pg.click(rev + ' button[type=submit]'); pg.wait_for_timeout(900)
    st = pg.evaluate(S); an = [x for x in st['purchases'] if x['merchant'] == 'Anthropologie'][0]
    kept = pg.evaluate("id=>new Promise(ok=>{const r=indexedDB.open('feralina-receipts',1); r.onsuccess=()=>{const q=r.result.transaction('r').objectStore('r').get(id); q.onsuccess=()=>ok(!!q.result&&q.result.size>0); q.onerror=()=>ok(false);}; r.onerror=()=>ok(false);})", an['id'])
    check(an['receipt'] is True and kept and an['src'] == 'receipt', 'receipt: with her yes, a copy is kept on this phone only')
    check('data:image' not in json.dumps(st['purchases']), 'receipt: the image is not stored inside her saved data')
    pg.click(f'[data-purreceipt="{an["id"]}"]'); pg.wait_for_timeout(500)
    check(pg.locator('.sheet img.purimg').count() == 1, 'receipt: she can open the copy she kept')
    pg.click('#sheetX'); pg.wait_for_timeout(300)
    check(pg.locator('.sheet-bg').count() == 0, 'receipt: the copy closes again')
    # remove: the record, its reminder and its copy all go
    pg.click(f'[data-puredit="{an["id"]}"]'); pg.wait_for_timeout(300); pg.click(f'[data-purdel="{an["id"]}"]'); pg.wait_for_timeout(600)
    gone = pg.evaluate("id=>new Promise(ok=>{const r=indexedDB.open('feralina-receipts',1); r.onsuccess=()=>{const q=r.result.transaction('r').objectStore('r').get(id); q.onsuccess=()=>ok(!q.result); q.onerror=()=>ok(true);}; r.onerror=()=>ok(true);})", an['id'])
    st = pg.evaluate(S)
    check(not any(x['id'] == an['id'] for x in st['purchases']) and gone and not any('Linen throw' in r['t'] for r in st.get('reminders', [])), 'remove: the purchase, its reminder and the kept copy are all gone')

    # start fresh clears kept receipt copies too
    with pg.expect_file_chooser() as fc: pg.click('#purwrap .docgo[data-pick=photo]')
    fc.value.set_files(['/tmp/feralina_receipt_test.jpg']); pg.wait_for_timeout(400); pg.click('#purgo'); pg.wait_for_timeout(1500)
    pg.check(rev + ' [name=keep]'); pg.click(rev + ' button[type=submit]'); pg.wait_for_timeout(900)
    count = "new Promise(ok=>{const r=indexedDB.open('feralina-receipts',1); r.onsuccess=()=>{const q=r.result.transaction('r').objectStore('r').count(); q.onsuccess=()=>ok(q.result); q.onerror=()=>ok(-1);}; r.onerror=()=>ok(-1);})"
    before = pg.evaluate(count); keep_state = pg.evaluate("localStorage.getItem('feralina.dash.v2')")
    pg.evaluate("document.querySelector('#reset').click()"); pg.wait_for_timeout(500)
    pg.locator('.sheet button', has_text='Clear everything').click(); pg.wait_for_timeout(800)
    check(before == 1 and pg.evaluate(count) == 0 and not (pg.evaluate(S) or {}).get('purchases') and pg.locator('#purlist .purrow').count() == 0, 'start fresh: purchases and every kept receipt copy are cleared from this phone')
    # a backup carries the record but not the image: the Receipt button retires itself
    pg.evaluate("s=>localStorage.setItem('feralina.dash.v2', s)", keep_state); pg.reload(); pg.wait_for_timeout(600); pg.click('.tab[data-go=shop]'); pg.wait_for_timeout(400)
    pg.locator('[data-purreceipt]').first.click(); pg.wait_for_timeout(500)
    check('not on this phone' in pg.inner_text('#toast') and pg.locator('[data-purreceipt]').count() == 0, 'restored record with no image: says so plainly and stops offering the receipt')
    # 6. said on Today: the same record, through the main sort
    sv = dict(EMPTY); sv['purchases'] = [P(merchant='Target', item='Desk lamp', total='34.99', status='to_return')]; sv['today'] = [{'t': 'Return the desk lamp to Target', 'area': 'family', 'find': []}]
    reply['sort'] = sv
    pg.click('.tab[data-go=today]'); pg.wait_for_timeout(300); pg.fill('#yapq', 'I need to return the desk lamp to Target'); pg.click('#yapqgo'); pg.wait_for_timeout(1800)
    st = pg.evaluate(S); tg = [x for x in st['purchases'] if x['merchant'] == 'Target']
    check(len(tg) == 1 and tg[0]['status'] == 'to_return' and tg[0]['errand'] is True and tg[0]['returnBy'] == '', 'Today: a return she mentions is saved as a purchase, linked to her to-do, with no invented date')
    check(any('desk lamp' in m['t'].lower() for m in st['moves']), 'Today: her to-do is still made as before')

    # 7. layout and errors
    pg.click('.tab[data-go=shop]'); pg.wait_for_timeout(300)
    for w in (360, 390, 430):
        pg.set_viewport_size({'width': w, 'height': 844}); pg.wait_for_timeout(150)
        check(pg.evaluate("document.documentElement.scrollWidth") <= w, f'layout: no sideways scroll at {w}px')
    small = pg.evaluate("[...document.querySelectorAll('#purwrap button, #purwrap select, #purwrap summary')].filter(e=>e.offsetParent&&(e.getBoundingClientRect().height<43.5)).map(e=>e.outerHTML.slice(0,60))")
    check(small == [], f'touch: every control in the section is at least 44px tall {small}')
    check(errs == [], f'no page errors {errs}')
    pg.close()

    # a guest is not asked to hand over purchases
    g = ctx.new_page(); g.goto(BASE + '/'); g.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", {'name': 'Guest', 'known': True, 'galaxyAsked': True, 'welcomeSeen': True}); g.reload(); g.wait_for_timeout(500)
    sent = []
    g.route('**/api/ai', lambda route, *_: (sent.append(1), route.abort()))
    if g.locator('.tab[data-go=shop]').is_visible():
        g.click('.tab[data-go=shop]'); g.wait_for_timeout(300)
        g.evaluate("()=>{document.querySelector('#purq').value='bought boots'; document.querySelector('#purgo').click();}"); g.wait_for_timeout(500)
        check(sent == [] and (g.locator('.sheet-bg').count() == 1 or 'membership' in g.inner_text('#toast').lower()), f'guest: nothing is sent, and she is shown membership (sent {len(sent)}, toast {g.inner_text("#toast")[:40]!r})')
    g.close(); b.close()
print(f'\n{passed} passed, {failed} failed'); sys.exit(1 if failed else 0)

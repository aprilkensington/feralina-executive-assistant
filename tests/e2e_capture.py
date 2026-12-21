"""Today thought capture: the acceptance tests in the owner's capture and sorting brief (2026-12-20).
The AI is the mock server or a canned answer; none of this is a real AI answer or a real iPhone. Run against the mock server."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _fast import fast
import json
from playwright.sync_api import sync_playwright
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8790').rstrip('/')
SHOTS = os.environ.get('CAPTURE_SHOTS', '')
MEMBER = {'name': 'April', 'known': True, 'galaxyAsked': True, 'member': 'TEST', 'memberOk': True, 'shareHealth': False, 'mailSample': False,
          'moves': [{'t': 'Water the orchids', 'd': False, 'f': []}], 'list': [{'t': 'Oat milk', 'q': 'oat milk', 'd': False}],
          'memory': [{'kind': 'fact', 't': 'The gate code is 4471', 'who': '', 'date': '', 'k': '2026-12-01'}], 'secOpen': {'all': True}}
def ai(**k):
    v = {"note": "", "feeling": "none", "risk": False, "today": [], "tomorrow": [], "week": [], "month": [], "waiting": [], "ideas": [], "worries": [], "letgo": [], "meals": [], "shopping": [], "remember": [], "remind": [], "answers": [], "questions": []}
    v.update(k); return json.dumps(v)
T = lambda t: {"t": t, "area": "work", "find": []}
passed = failed = 0
def check(c, n):
    global passed, failed
    print(('ok    ' if c else 'FAIL  ') + n); passed += bool(c); failed += (not c)
with sync_playwright() as p:
    b = fast(p.chromium.launch())
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, service_workers='block')
    def open_(body=None, state=MEMBER, delay=0, status=200):
        pg = ctx.new_page(); pg.errs = []; pg.sorts = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)[:160]))
        pg.goto(BASE + '/'); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", state); pg.reload(); pg.wait_for_timeout(500)
        def h(route, *_):
            if json.loads(route.request.post_data or '{}').get('task') != 'sort': return route.continue_()
            pg.sorts.append(1)
            if delay: pg.wait_for_timeout(delay)
            if pg.body is None: return route.abort()
            return route.fulfill(status=pg.status, content_type='application/json', body=pg.body)
        pg.body = body; pg.status = status; pg.route('**/api/ai', h); return pg
    def send(pg, text, wait=900): pg.fill('#yapq', text); pg.click('#yapqgo'); pg.wait_for_timeout(wait)
    S = lambda pg: pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    head = lambda pg: pg.inner_text('#capdone h3') if pg.locator('#capdone:not([hidden]) h3').count() else ''
    rows = lambda pg: pg.locator('#capdone .cdrow').all_inner_texts()
    box = lambda pg: pg.evaluate("()=>({v:document.querySelector('#yapq').value,ph:document.querySelector('#yapq').placeholder,ro:document.querySelector('#yapq').readOnly,busy:(document.querySelector('#todaybubble .capstate.on')||{}).innerText||''})")
    shot = lambda pg, n: SHOTS and pg.screenshot(path=f'{SHOTS}/{n}.png')
    near = lambda pg: pg.evaluate("()=>{const r=document.querySelector('#capdone').getBoundingClientRect(), s=document.querySelector('#yapqgo').getBoundingClientRect(); return {gap:r.top-s.bottom, y:window.scrollY, inCard:!!document.querySelector('#capdone').closest('.card,.paper,[class*=card]')};}")

    # ready
    pg = open_(ai()); shot(pg, '1-ready')
    check(box(pg)['ph'].startswith('Drop in any thought') and head(pg) == '' and pg.locator('#yapqgo').is_visible(), 'ready: placeholder, attach and Send, no confirmation showing')
    pg.close()

    # 1. single task, with the processing state on the way
    pg = open_(ai(today=[T('Call the dentist')]), delay=1200)
    pg.fill('#yapq', 'Call the dentist today'); y0 = pg.evaluate('window.scrollY'); pg.click('#yapqgo'); pg.wait_for_timeout(350); bx = box(pg); shot(pg, '2-processing')
    check('Handling it' in bx['busy'] and bx['v'] == '' and bx['ro'] and S(pg).get('yap') == 'Call the dentist today' and pg.evaluate('window.scrollY') == y0, '2 processing: Handling it inside the box, her words kept until saved, no scrolling')
    pg.click('#yapqgo', force=True); pg.wait_for_selector('#capdone:not([hidden])', timeout=8000); bx = box(pg); n = near(pg)
    check(head(pg) == 'Handled, April.' and rows(pg) == ['1 task added'], '1 single task: Handled, April. with 1 task added')
    check(bx['v'] == '' and bx['busy'] == '' and bx['ph'].startswith('Drop in any thought') and not S(pg).get('yap'), '3 success: box cleared after saving and placeholder back at once')
    check(0 <= n['gap'] < 140 and n['y'] == y0, '8 placement: confirmation sits right under the capture controls, page not moved')
    check(len(pg.sorts) == 1 and sum(1 for m in S(pg)['moves'] if m['t'] == 'Call the dentist') == 1, '7 duplicate submission: a second tap sends and saves nothing twice')
    check(pg.get_attribute('#capdone', 'role') == 'status' and pg.get_attribute('#capdone', 'aria-live') == 'polite', '8 screen readers: the result is announced')
    sizes = pg.evaluate("[...document.querySelectorAll('#capdone .cdrow,#capdone .cdx')].map(x=>{const r=x.getBoundingClientRect(); return [Math.round(r.width),Math.round(r.height)]})")
    check(all(w >= 44 and h >= 44 for w, h in sizes), f'8 touch targets at least 44px {sizes}')
    # 12. direct navigation to the new item
    pg.click('#capdone .cdrow'); pg.wait_for_timeout(500)
    check(pg.locator('#moves li.fresh').count() == 1 and 'Call the dentist' in pg.inner_text('#moves li.fresh') and pg.evaluate("document.body.dataset.at") == 'today', '12 navigation: the task row shows the new task itself in her to-dos')
    # 13. dismissal
    pg.evaluate('window.scrollTo(0,0)'); pg.click('#capdone [data-capx]'); pg.wait_for_timeout(150)
    check(head(pg) == '' and pg.locator('#capdone').is_hidden(), '13 dismissal: the confirmation goes away')
    check(pg.errs == [], f'no page errors {pg.errs}'); pg.close()

    # 2. shopping request
    pg = open_(ai(shopping=[{"item": "Dish soap", "q": "dish soap"}, {"item": "Paper towels", "q": "paper towels"}, {"item": "Lemons", "q": "lemons"}]))
    send(pg, 'I need dish soap, paper towels and lemons')
    check(head(pg) == 'Handled, April.' and rows(pg) == ['3 shopping items added'], '2 shopping: 3 shopping items added')
    pg.click('#capdone .cdrow'); pg.wait_for_timeout(500)
    check(pg.evaluate("document.body.dataset.at") == 'shop' and pg.locator('#listwrap .fresh').count() == 3, '12 navigation: the shopping row opens the list with the 3 new items shown')
    pg.close()

    # 3. explicit note (the owner's own words), the AI finding no task in it
    LINE = 'Remember this hilarious pick up line my friend came up with to give your number to a fireman as a woman. Run up to the fire \u201coh no there is something on fire\u201d drop a business card sized photo of you with your number....when he picks it up you say \u201coh it was just me\u201d'
    pg = open_(ai()); send(pg, LINE)
    check(head(pg) == 'Handled, April.' and rows(pg) == ['1 note remembered'] and box(pg)['v'] == '', '3 remember this: 1 note remembered, her words not handed back')
    pg.click('#capdone .cdrow'); pg.wait_for_timeout(500)
    check('hilarious pick up line' in pg.inner_text('#recallout'), '12 navigation: the note row shows the note itself')
    pg.evaluate('window.scrollTo(0,0)'); send(pg, LINE)
    check(head(pg) == 'Already remembered, April.' and rows(pg) == [] and len([m for m in S(pg)['memory'] if m.get('kind') == 'note']) == 1, '11 retry: the same note sent again is kept once')
    pg.body = ai(today=[T('Call Mom')]); send(pg, 'Remember to call Mom today')
    check(rows(pg) == ['1 task added'] and len([m for m in S(pg)['memory'] if m.get('kind') == 'note']) == 1, '5 remember to: a task, not a note')
    pg.close()

    # she asks to remember something and gives tasks, and the AI returns the tasks but passes over the note: her words are still kept (owner's safeguard, 2026-12-20)
    pg = open_(ai(today=[T('Call the dentist')], shopping=[{"item": "Stamps", "q": "stamps"}]))
    send(pg, 'Remember this: the caterer prefers texts, never calls. Call the dentist today and buy stamps.')
    check(rows(pg) == ['1 task added', '1 shopping item added', '1 note remembered'] and any('caterer prefers texts' in m['t'] for m in S(pg)['memory']), f'6 a missed note is never hidden behind Handled: it is kept and shown {rows(pg)}')
    pg.close()

    # 4. a preference said naturally (kept as a note: there is no separate preferences store to save into)
    pg = open_(ai(remember=[{"kind": "note", "t": "I prefer morning appointments, never after 3pm", "who": "", "date": "", "time": ""}]))
    send(pg, 'I prefer morning appointments, never after 3pm')
    check(head(pg) == 'Handled, April.' and rows(pg) == ['1 note remembered'] and 'preference' not in pg.inner_text('#capdone').lower(), '4 preference: kept as a note, and not claimed as a saved preference')
    pg.close()

    # 5. reminder
    pg = open_(ai(remind=[{"t": "Call the bank", "at": "2031-12-28T15:00"}]))
    pg.route('**/api/remind', lambda r, *_: r.fulfill(status=200, content_type='application/json', body='{"ok":true}'))
    send(pg, 'Remind me to call the bank on the 28th at 3pm', 1200)
    check(head(pg) == 'Handled, April.' and rows(pg) == ['1 reminder set'], '5 reminder: 1 reminder set')
    pg.click('#capdone .cdrow'); pg.wait_for_timeout(500)
    check(pg.locator('#reminders .fresh').count() >= 1 or 'Call the bank' in pg.inner_text('#reminders'), '12 navigation: the reminder row shows the reminder')
    pg.close()

    # 6. mixed submission, several destinations
    MIX = ai(today=[T('Email the caterer')], week=[T('Book the florist')], shopping=[{"item": "Candles", "q": "candles"}, {"item": "Napkins", "q": "napkins"}],
             remember=[{"kind": "contact", "t": "The florist is Rosa, 919 555 0142", "who": "Rosa", "date": "", "time": "", "phone": "919 555 0142"}], remind=[{"t": "Confirm the venue", "at": "2031-12-27T10:00"}], ideas=[{"t": "Host a spring supper club", "area": "joy"}])
    pg = open_(MIX); pg.route('**/api/remind', lambda r, *_: r.fulfill(status=200, content_type='application/json', body='{"ok":true}'))
    send(pg, 'Email the caterer today, book the florist this week, buy candles and napkins, the florist is Rosa 919 555 0142, remind me to confirm the venue on the 27th at 10, and maybe a spring supper club someday', 1400)
    shot(pg, '3-success')
    check(head(pg) == 'Handled, April.' and rows(pg) == ['2 tasks added', '2 shopping items added', '1 reminder set', '1 note remembered', '1 idea to look at'], f'6 mixed: each destination has its own row {rows(pg)}')
    st = S(pg)
    check(any(m['t'] == 'Water the orchids' for m in st['moves']) and any(y['t'] == 'Oat milk' for y in st['list']) and any(m['t'] == 'The gate code is 4471' for m in st['memory']), '14 existing information: her earlier tasks, list and notes are all still there')
    # replaced by the next success, never a history
    pg.body = ai(today=[T('Pay the gardener')]); send(pg, 'Pay the gardener')
    check(rows(pg) == ['1 task added'] and pg.locator('#capdone h3').count() == 1 and 'capdone' not in json.dumps(S(pg)), '4 replaced by the next success, and never stored as a history')
    check(pg.errs == [], f'no page errors {pg.errs}'); pg.close()

    # 8. expired session
    pg = open_('{"error":"not a member"}', status=401); send(pg, 'Call the dentist today')
    check(head(pg) == '' and box(pg)['v'] == 'Call the dentist today' and 'sign-in has ended' in pg.inner_text('#handq') and not any(m['t'] == 'Call the dentist' for m in S(pg)['moves']), '8 expired session: nothing saved, her words back, told to sign in again')
    pg.close()

    # 9. AI timeout or unreachable: a quick sort on the phone, never called Handled; Retry does not double anything
    pg = open_(None); send(pg, 'Call the dentist today. Buy stamps.')
    shot(pg, '5-saved-on-phone')
    check(head(pg) == 'Saved on this phone, April.' and 'Handled' not in pg.inner_text('#capdone') and 'hasn\u2019t handled it yet' in pg.inner_text('#capdone') and pg.locator('#capdone [data-retry]').count() == 1, '9 AI unreachable: Saved on this phone, never Handled, with Retry')
    n_local = len(S(pg)['moves']) + len(S(pg).get('later', []))
    pg.body = ai(today=[T('Phone the dentist')], shopping=[{"item": "Stamps", "q": "stamps"}]); pg.click('#capdone [data-retry]'); pg.wait_for_timeout(1300)
    st = S(pg); names = [m['t'] for m in st['moves']] + [x['t'] for x in st.get('later', [])]
    check(head(pg) == 'Handled, April.' and 'Phone the dentist' in names and not any('Call the dentist' in t for t in names) and sum(1 for y in st['list'] if y['t'].lower() == 'stamps') == 1, f'11 retry: Feralina\u2019s sort replaces the quick sort, nothing saved twice {names}')
    pg.close()

    # 10. failed save, and a partly completed one
    pg = open_(ai(today=[T('Call the dentist')]))
    pg.evaluate("()=>{const o=Storage.prototype.setItem; window.__fail=true; Storage.prototype.setItem=function(k,v){ if(window.__fail&&k==='feralina.dash.v2') throw new Error('QuotaExceededError'); return o.call(this,k,v); };}")
    send(pg, 'Call the dentist today'); shot(pg, '6-failure')
    check(head(pg) == '' and box(pg)['v'] == 'Call the dentist today' and 'couldn\u2019t save' in pg.inner_text('#handq') and pg.locator('#moves li', has_text='Call the dentist').count() == 0, '10 failed save: no Handled, her words back, nothing half-added')
    pg.evaluate('window.__fail=false'); send(pg, 'Call the dentist today')
    check(head(pg) == 'Handled, April.' and sum(1 for m in S(pg)['moves'] if m['t'] == 'Call the dentist') == 1, '11 retry after a failed save: saved once')
    pg.close()
    # a fault after the sort was already saved: the saved copy must not bring the half-finished sort back
    pg = open_(ai(today=[T('Call the bank')], remind=[{"t": "Call the bank", "at": "2031-12-28T15:00"}]))
    pg.route('**/api/remind', lambda r, *_: (pg.evaluate("window.__fail=true"), r.fulfill(status=200, content_type='application/json', body='{"ok":true}')) if json.loads(r.request.post_data or '{}').get('task') == 'add' else r.fulfill(status=200, content_type='application/json', body='{"ok":true}'))
    pg.evaluate("()=>{const o=Storage.prototype.setItem; window.__fail=false; Storage.prototype.setItem=function(k,v){ if(window.__fail&&k==='feralina.dash.v2') throw new Error('QuotaExceededError'); return o.call(this,k,v); };}")
    send(pg, 'Call the bank today and remind me on the 28th at 3pm', 1300); pg.evaluate('window.__fail=false'); pg.body = ai(today=[T('Call the bank')]); send(pg, 'Call the bank today')
    check(head(pg) == 'Handled, April.' and sum(1 for m in S(pg)['moves'] if m['t'] == 'Call the bank') == 1 and len(S(pg).get('reminders', [])) == 0, '10/11 a sort undone after it was saved does not come back, and sending again saves it once')
    pg.close()
    pg = open_(ai(today=[T('Call the bank')], remind=[{"t": "Call the bank", "at": "2031-12-28T15:00"}]))
    pg.route('**/api/remind', lambda r, *_: r.fulfill(status=500, content_type='application/json', body='{}') if json.loads(r.request.post_data or '{}').get('task') == 'add' else r.continue_())
    send(pg, 'Call the bank today and remind me on the 28th at 3pm', 1300); shot(pg, '4-partial')
    st = S(pg); txt = pg.inner_text('#capdone')
    check(head(pg) == 'Partly handled, April.' and 'Handled, April.' != head(pg) and rows(pg) == ['1 task added', '1 reminder saved on this phone'] and 'not set yet' in txt and 'reminder set' not in txt, f'10 partly completed: what was saved is confirmed, the unset notification is named {rows(pg)}')
    check(len(st.get('reminders', [])) == 1 and st['reminders'][0].get('synced') is False, '10 partly completed: the reminder is kept on the phone, marked to be sent again, once')
    check(pg.errs == [], f'no page errors {pg.errs}'); pg.close()

    # 8. narrow screen and enlarged text
    c2 = b.new_context(viewport={'width': 320, 'height': 640}, device_scale_factor=2, service_workers='block'); pg0 = ctx; ctx = c2
    pg = open_(MIX); pg.route('**/api/remind', lambda r, *_: r.fulfill(status=200, content_type='application/json', body='{"ok":true}'))
    pg.add_style_tag(content='html{font-size:130%!important}'); send(pg, 'Email the caterer today and the rest', 1400); shot(pg, '7-narrow-large-text')
    ov = pg.evaluate("()=>({page:document.documentElement.scrollWidth>window.innerWidth+1, rows:[...document.querySelectorAll('#capdone .cdrow span')].some(x=>x.scrollWidth>x.clientWidth+1)})")
    check(len(rows(pg)) == 5 and not ov['page'] and not ov['rows'], f'8 narrow screen with larger text: nothing cut off or overflowing {ov}')
    pg.close(); c2.close(); ctx = pg0
    b.close()
print(f'\n{passed} passed, {failed} failed'); sys.exit(1 if failed else 0)

"""Shopping capture, schedule versus tasks versus reminders, and voice capture (owner's directive, 2026-12-21).
The AI is a canned answer or switched off; voice uses a stand-in for the browser's speech recognition.
None of this is a real AI answer, real speech recognition or a real iPhone. Run against the mock server."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _fast import fast
import json, datetime
from playwright.sync_api import sync_playwright
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8790').rstrip('/')
SHOTS = os.environ.get('SHOP_SHOTS', '')
DAY = '2026-12-21'
MEMBER = {'name': 'April', 'known': True, 'galaxyAsked': True, 'welcomeSeen': True, 'member': 'TEST', 'memberOk': True, 'shareHealth': False, 'mailSample': False,
          'moves': [], 'list': [{'t': 'Oat milk', 'q': 'oat milk', 'd': False}], 'appts': [], 'reminders': [], 'memory': [], 'secOpen': {'all': True}}
def ai(**k):
    v = {"note": "", "feeling": "none", "risk": False, "today": [], "tomorrow": [], "week": [], "month": [], "waiting": [], "ideas": [], "worries": [], "letgo": [], "meals": [], "shopping": [], "remember": [], "remind": [], "answers": [], "questions": []}
    v.update(k); return json.dumps(v)
T = lambda t: {"t": t, "area": "family", "find": []}
APPT = lambda t, time, date=DAY: {"kind": "appointment", "t": t, "who": "", "date": date, "time": time, "phone": "", "address": "", "where": ""}
passed = failed = 0
def check(c, n):
    global passed, failed
    print(('ok    ' if c else 'FAIL  ') + n); passed += bool(c); failed += (not c)

STUB_SR = """
window.__srs=[]; class FakeSR{ constructor(){ window.__srs.push(this); this.lang=''; } start(){ window.__sr=this; setTimeout(()=>{ if(window.__srDeny){ this.onerror&&this.onerror({error:'not-allowed'}); this.onend&&this.onend(); return; } this.onstart&&this.onstart(); },20); }
  stop(){ setTimeout(()=>{ this.onend&&this.onend(); },20); } }
window.__say=(t,fin)=>{ const r=window.__sr; const res=[[{transcript:t}]]; res[0].isFinal=!!fin; r.onresult&&r.onresult({resultIndex:0,results:res}); };
window.webkitSpeechRecognition=FakeSR; window.SpeechRecognition=FakeSR;
"""

with sync_playwright() as p:
    b = fast(p.chromium.launch())
    def context(tz='America/New_York', clock='2026-12-21T09:00:00-05:00', sr=False):
        c = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, service_workers='block', timezone_id=tz)
        if sr: c.add_init_script(STUB_SR)
        c.clock_at = clock
        return c
    def open_(ctx, body=None, state=MEMBER, status=200, path='/'):
        pg = ctx.new_page(); pg.errs = []; pg.sorts = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)[:160]))
        if ctx.clock_at: pg.clock.install(time=ctx.clock_at)
        pg.goto(BASE + path); pg.evaluate("s=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2', JSON.stringify(s));}", state); pg.reload(); pg.wait_for_timeout(500)
        def h(route, *_):
            d = json.loads(route.request.post_data or '{}')
            if d.get('task') != 'sort': return route.continue_()
            pg.sorts.append(d)
            if pg.body is None: return route.abort()
            return route.fulfill(status=pg.status, content_type='application/json', body=pg.body)
        pg.body = body; pg.status = status; pg.route('**/api/ai', h); return pg
    S = lambda pg: pg.evaluate("JSON.parse(localStorage.getItem('feralina.dash.v2'))")
    tab = lambda pg, v: (pg.click(f'.tab[data-go={v}]'), pg.wait_for_timeout(300))
    def shop_send(pg, text, wait=900): pg.fill('#shopq', text); pg.click('#shopgo'); pg.wait_for_timeout(wait)
    def send(pg, text, wait=900): pg.fill('#yapq', text); pg.click('#yapqgo'); pg.wait_for_timeout(wait)
    head = lambda pg, sel='#shopdone': pg.inner_text(f'{sel} h3') if pg.locator(f'{sel}:not([hidden]) h3').count() else ''
    rows = lambda pg, sel='#shopdone': pg.locator(f'{sel} .cdrow').all_inner_texts()
    shot = lambda pg, n: SHOTS and pg.screenshot(path=f'{SHOTS}/{n}.png', full_page=False)
    listed = lambda pg: [x['t'] for x in S(pg).get('list', [])]

    # ================= 1. Shopping thought capture =================
    ctx = context()
    pg = open_(ctx, ai()); tab(pg, 'shop'); shot(pg, 'shop-1-ready')
    sec = pg.inner_text('section[data-view=shop]')
    cap = pg.locator('#shopbubble').bounding_box(); lw = pg.locator('#listwrap').bounding_box(); vw = 390
    check(pg.inner_text('#shopcaph') == 'What do you need?' and pg.get_attribute('#shopq', 'placeholder') == 'Tell me what you need to buy or find.', 'shop ready: heading and placeholder as written')
    check(pg.evaluate("document.querySelector('#shopq').tagName") == 'TEXTAREA' and cap['width'] > vw * 0.75 and cap['y'] < lw['y'], 'shop ready: a full-width multiline box above the list')
    check('Say \u201cI need' not in sec and 'lands here, sorted' not in sec, 'shop ready: the duplicated instructions are gone')
    check(pg.locator('#affnote').is_visible() and 'Amazon Associate' in pg.inner_text('#affnote'), 'shop ready: affiliate disclosure kept')
    check(pg.locator('#mics').is_hidden(), 'shop ready: no microphone where voice is not switched on')
    pg.close()
    pg = open_(ctx, ai(), state=dict(MEMBER, list=[])); tab(pg, 'shop')
    check(pg.inner_text('#shoplist .shopempty') == 'Nothing on your list yet.', 'shop empty state: one understated line')
    shot(pg, 'shop-2-empty'); pg.close()

    # multiple items, existing records kept, no duplicates
    pg = open_(ctx, ai(shopping=[{"item": "Eggs", "q": "eggs"}, {"item": "Oat milk", "q": "oat milk"}, {"item": "Phone charger", "q": "iphone charger"}, {"item": "Candles", "q": "candles"}])); tab(pg, 'shop')
    pg.fill('#shopq', 'eggs, oat milk\na phone charger\nand some candles'); pg.click('#shopgo'); pg.wait_for_selector('#shopdone:not([hidden]) h3', timeout=8000); shot(pg, 'shop-3-handled')
    L = listed(pg)
    check(head(pg) == 'Handled, April.' and rows(pg) == ['3 shopping items added'], 'shop multiple items: Handled, April. with 3 shopping items added')
    check(L.count('Oat milk') == 1 and all(x in L for x in ['Eggs', 'Phone charger', 'Candles']), 'shop multiple items: her existing Oat milk is kept once, the new ones added')
    check(pg.input_value('#shopq') == '' and not S(pg).get('shopq') and pg.get_attribute('#shopq', 'placeholder').startswith('Tell me'), 'shop success: box cleared and placeholder back')
    check(pg.sorts and pg.sorts[-1].get('ctx', {}).get('from') == 'shopping', 'shop: the same sort is used, told it came from Shopping')
    check(pg.evaluate("document.body.dataset.at") == 'shop' and pg.locator('#capdone').is_hidden(), 'shop: she stays in Shopping; Today\u2019s confirmation is untouched')
    pg.click('#shopdone .cdrow'); pg.wait_for_timeout(400)
    check(pg.locator('#listwrap .fresh').count() == 3, 'shop: the row shows the three new items in the list')
    pg.click('#shopdone [data-capx]'); pg.wait_for_timeout(150)
    check(pg.locator('#shopdone').is_hidden(), 'shop: the confirmation can be dismissed')
    check(pg.errs == [], f'shop: no page errors {pg.errs}'); pg.close()

    # product-finding request
    pg = open_(ctx, ai(answers=[{"q": "A good linen duvet cover", "a": "Stonewashed linen in a queen size is a good start.", "find": [{"type": "amazon", "label": "On Amazon", "q": "stonewashed linen duvet cover queen"}, {"type": "read", "label": "Reviews", "q": "best linen duvet cover"}]}])); tab(pg, 'shop')
    shop_send(pg, 'Find me a good linen duvet cover'); 
    check(head(pg).startswith('Handled') and any('answer' in r or 'shopping' in r for r in rows(pg)), f'shop find: handled, with what was found {rows(pg)}')
    check(any('duvet' in t.lower() for t in listed(pg)), f'shop find: the product is on her list with links {listed(pg)}')
    pg.close()

    # mixed: a task, an appointment and shopping from the Shopping box
    pg = open_(ctx, ai(today=[T('Call the vet')], shopping=[{"item": "Dog food", "q": "dog food"}], remember=[APPT('Jiu-jitsu', '17:00')])); tab(pg, 'shop')
    shop_send(pg, 'Buy dog food, call the vet, put jiu-jitsu on my schedule at 5 PM today')
    r = rows(pg)
    check(head(pg) == 'Handled, April.' and '1 task added' in r and '1 shopping item added' in r and '1 appointment added to your schedule today' in r, f'shop mixed: each kind lands in its own place {r}')
    pg.click('#shopdone .cdrow >> text=task'); pg.wait_for_timeout(400)
    check(pg.evaluate("document.body.dataset.at") == 'today' and pg.locator('#moves li.fresh').count() == 1, 'shop mixed: the task row opens Today on the new task')
    pg.close()

    # manual entry, category optional
    pg = open_(ctx, ai()); tab(pg, 'shop')
    pg.click('#shopaddw summary'); pg.fill('#newshop', 'Batteries'); pg.click('#addshop button[type=submit]'); pg.wait_for_timeout(300)
    pg.select_option('#shoplist li.move:has-text("Batteries") select', 'want'); pg.wait_for_timeout(200)
    check('Batteries' in listed(pg) and next(x for x in S(pg)['list'] if x['t'] == 'Batteries').get('c') == 'want' and not pg.sorts, 'shop manual: added by hand without choosing a category, moved after, no AI call')
    pg.close()

    # draft survives a reload; failures hand her words back with a reason
    pg = open_(ctx, '{"error":"daily_limit"}', status=429); tab(pg, 'shop')
    pg.fill('#shopq', 'more coffee beans'); pg.reload(); pg.wait_for_timeout(500); tab(pg, 'shop')
    check(pg.input_value('#shopq') == 'more coffee beans', 'shop: a draft is still there after a reload')
    pg.click('#shopgo'); pg.wait_for_timeout(900)
    check(pg.input_value('#shopq') == 'more coffee beans' and 'limit' in pg.inner_text('#handshop'), 'shop failure: her words come back with the reason, under her box')
    check(pg.locator('#handq').inner_text().strip() == '', 'shop failure: nothing shows on Today')
    pg.close()

    # AI unreachable: the quick sort on the phone, said honestly
    pg = open_(ctx, None); tab(pg, 'shop')
    shop_send(pg, 'Buy batteries and paper towels', 1200)
    check(head(pg).startswith('Saved on this phone') and 'Retry' in pg.inner_text('#shopdone'), f'shop offline: Saved on this phone, with Retry ({head(pg)})')
    pg.close()

    # ================= 2. Schedule, tasks and reminders =================
    # the AI also listing the event as a to-do is the duplicate she saw
    pg = open_(ctx, ai(today=[T('Put jiu-jitsu on my schedule at 5 PM')], remember=[APPT('Jiu-jitsu', '17:00')]))
    send(pg, 'Put jiu-jitsu on my schedule at 5 PM today'); st = S(pg)
    check([(a['t'], a['date'], a['time']) for a in st['appts']] == [('Jiu-jitsu', DAY, '17:00')], 'schedule: jiu-jitsu is on her schedule today at 5 PM')
    check(not any('jiu' in m['t'].lower() for m in st.get('moves', [])) and not any('jiu' in x.get('t', '').lower() for x in st.get('later', [])), 'schedule: it is not also a to-do')
    check(head(pg, '#capdone') == 'Handled, April.' and rows(pg, '#capdone') == ['1 appointment added to your schedule today'], 'schedule: the confirmation says it went to her schedule today, nothing else')
    sc = pg.inner_text('#schedtoday')
    check(pg.locator('#schedbox').is_visible() and pg.inner_text('#schedh') == 'Your schedule today' and 'Jiu-jitsu' in sc and '5:00' in sc, 'schedule: Your schedule today shows it with its time, straight after saving')
    check('Jiu-jitsu' not in pg.inner_text('#appts'), 'schedule: today’s appointment is not repeated in Coming up')
    pg.click('#capdone .cdrow'); pg.wait_for_timeout(400)
    check(pg.locator('#schedtoday .appt.fresh').count() == 1, 'schedule: the confirmation row shows it in Your schedule today')
    shot(pg, 'sched-1-coming-up')
    # same words again: no duplicate
    send(pg, 'Put jiu-jitsu on my schedule at 5 PM today')
    check(len(S(pg)['appts']) == 1, 'schedule duplicate: saying it twice keeps one')
    # a second, separate appointment the same day, earlier
    pg.body = ai(remember=[APPT('Appointment', '14:00')]); send(pg, 'Schedule an appointment at 2 PM today')
    pg.body = ai(remember=[APPT('Appointment', '16:00')]); send(pg, 'Schedule another appointment at 4 PM today')
    st = S(pg); ap = pg.inner_text('#schedtoday')
    check(sorted((a['t'], a['time']) for a in st['appts']) == [('Appointment', '14:00'), ('Appointment', '16:00'), ('Jiu-jitsu', '17:00')], 'schedule: two separate appointments the same day are both kept')
    check(ap.index('2:00') < ap.index('4:00') < ap.index('5:00'), 'schedule: Your schedule today is in time order')
    # a reminder tied to the appointment, the AI not knowing its time
    pg.body = ai(remind=[{"t": "Leave for jiu-jitsu", "at": "", "before": 30, "event": "jiu-jitsu"}]); send(pg, 'Remind me 30 minutes before jiu-jitsu')
    R = S(pg)['reminders']
    check(len(R) == 1 and pg.evaluate("s=>new Date(s).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'})", R[0]['at']) == '4:30 PM', 'reminder: 30 minutes before jiu-jitsu is set for 4:30 PM, from her schedule')
    check(not S(pg)['moves'] and head(pg, '#capdone').split(',')[0] in ('Handled', 'Partly handled') and any(x in ('1 reminder set', '1 reminder saved on this phone') for x in rows(pg, '#capdone')), f'reminder: no to-do, and the confirmation names the reminder {rows(pg, "#capdone")} (the mock has no notification server, so it waits on the phone)')
    # again: no duplicate reminder
    send(pg, 'Remind me 30 minutes before jiu-jitsu')
    check(len(S(pg)['reminders']) == 1, 'reminder duplicate: asking twice keeps one')
    # the AI guessing a time without the event fields: still worked out from her schedule, once
    pg.body = ai(remind=[{"t": "Jiu-jitsu prep", "at": "2026-12-21T09:00"}]); send(pg, 'remind me 1 hour before jiu-jitsu')
    R = sorted(pg.evaluate("l=>l.map(r=>new Date(r.at).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'}))", S(pg)['reminders']))
    check(R == ['4:00 PM', '4:30 PM'], f'reminder: a guessed time is replaced by the one from her schedule {R}')
    # an event that is not on her schedule: said plainly, nothing invented
    pg.body = ai(remind=[{"t": "Pilates", "at": "", "before": 30, "event": "pilates"}]); n0 = len(S(pg)['reminders']); send(pg, 'Remind me 30 minutes before pilates')
    check(len(S(pg)['reminders']) == n0 and head(pg, '#capdone') == 'Partly handled, April.' and 'couldn\u2019t find a time for pilates' in pg.inner_text('#capdone'), 'reminder: with no pilates on her schedule nothing is set, and she is told')
    shot(pg, 'sched-2-not-found')
    check(pg.errs == [], f'schedule: no page errors {pg.errs}'); pg.close()

    # visible by default: a member who has not opened Coming up still sees today's schedule; a later appointment stays folded
    pg = open_(ctx, ai(remember=[APPT('Dentist', '15:00'), APPT('Pilates', '08:00', '2026-12-23')]), state=dict(MEMBER, secOpen={'coming': False}))  # she has folded Coming up
    check(pg.locator('#schedbox').is_hidden(), 'visibility: with nothing booked today the schedule stays out of the way')
    send(pg, 'Dentist at 3 PM today and pilates on Wednesday at 8 AM, both on my schedule')
    r = rows(pg, '#capdone')
    check(r == ['1 appointment added to your schedule today', '1 date added to Coming up'], f'visibility: today and later are named separately {r}')
    check(pg.locator('#schedbox').is_visible() and 'Dentist' in pg.inner_text('#schedtoday') and 'Pilates' not in pg.inner_text('#schedtoday'), 'visibility: today’s appointment is in view without a tap')
    check(not pg.evaluate("document.querySelector('details[data-sec=coming]').open"), 'visibility: Coming up stays folded the way she left it')
    sched_y = pg.locator('#schedbox').bounding_box()['y']; list_y = pg.locator('details[data-sec=list]').bounding_box()['y']
    check(sched_y < list_y, 'visibility: Your schedule today sits above her to-dos')
    pg.click('#capdone .cdrow >> text=Coming up'); pg.wait_for_timeout(400)
    check(pg.evaluate("document.querySelector('details[data-sec=coming]').open") and 'Pilates' in pg.inner_text('#appts'), 'visibility: the Coming up row opens Coming up on the later one')
    shot(pg, 'sched-3-today-visible'); pg.close()

    # a clarifying question: her answer puts the appointment on her schedule
    pg = open_(ctx, ai(questions=[{"q": "What time is the dentist today?", "options": [{"label": "2 PM", "reply": "2 PM it is."}, {"label": "4 PM", "reply": "4 PM it is."}]}]))
    send(pg, 'Put the dentist on my schedule today')
    check(not S(pg).get('appts') and pg.locator('#yapqtop .qcard').count() == 1, 'question: with no time, nothing is guessed and she is asked when')
    pg.body = ai(remember=[APPT('Dentist', '14:00')])
    pg.locator('#yapqtop .qcard .qopt').first.click(); pg.wait_for_timeout(1800)
    st = S(pg)
    check([(a['t'], a['time']) for a in st.get('appts', [])] == [('Dentist', '14:00')] and 'Dentist' in pg.inner_text('#schedtoday'), 'question: after her answer the dentist is on her schedule at 2 PM, in view')
    check(pg.sorts[-1]['text'].startswith('Put the dentist on my schedule today') and '2 PM' in pg.sorts[-1]['text'], 'question: her answer is sent with her words')
    pg.close()

    # timed to-dos keep their day and time
    pg = open_(ctx, ai(today=[{"t": "Call Mom", "area": "family", "find": [], "time": "17:00"}], tomorrow=[{"t": "Book the vet", "area": "family", "find": [], "due": "2026-12-22", "time": "09:30"}]))
    send(pg, 'Call Mom at 5 PM today and book the vet tomorrow at 9:30')
    st = S(pg); m = next(x for x in st['moves'] if x['t'] == 'Call Mom'); l = next(x for x in st.get('later', []) if x['t'] == 'Book the vet')
    check(m.get('time') == '17:00' and m.get('due') == DAY and not st.get('appts'), 'timed to-do: Call Mom keeps 5 PM today and stays a to-do')
    check(l.get('time') == '09:30' and l.get('due') == '2026-12-22', 'timed to-do: Book the vet keeps tomorrow at 9:30')
    check('5:00 PM' in pg.inner_text('#moves'), 'timed to-do: the time shows beside the to-do')
    pg.locator('#moves').scroll_into_view_if_needed(); shot(pg, 'sched-4-timed-todo')
    pg.close()
    pg = open_(ctx, ai(today=[T('Call Mom at 5 PM')]))
    send(pg, 'Call Mom at 5 PM')
    m = S(pg)['moves'][0]
    check(m.get('time') == '17:00' and m.get('due') == DAY and pg.inner_text('#moves').count('5') == 1, 'timed to-do: a time only in her words is kept, and not shown twice')
    pg.close()
    pg = open_(ctx, None); send(pg, 'Call Mom at 5 today', 1200)
    m = next((x for x in S(pg).get('moves', []) if 'Mom' in x['t']), {})
    check(m.get('time') == '17:00', f'timed to-do on the phone: the time is kept {m}')
    pg.close()

    # one message: appointment and its reminder together, plus a task, shopping and a note
    pg = open_(ctx, ai(today=[T('Call the vet')], shopping=[{"item": "Dog food", "q": "dog food"}], remember=[APPT('Jiu-jitsu', '17:00'), {"kind": "note", "t": "The gate code changes on Friday"}], remind=[{"t": "Jiu-jitsu soon", "at": "2026-12-21T16:30", "before": 30, "event": "jiu-jitsu"}]))
    send(pg, 'Put jiu-jitsu on my schedule at 5 PM today and remind me 30 minutes before jiu-jitsu. Call the vet. Buy dog food. Remember the gate code changes on Friday.')
    r = rows(pg, '#capdone'); st = S(pg)
    check(all(x in r for x in ['1 task added', '1 shopping item added', '1 reminder saved on this phone', '1 appointment added to your schedule today', '1 note remembered']) or all(x in r for x in ['1 task added', '1 shopping item added', '1 reminder set', '1 appointment added to your schedule today', '1 note remembered']), f'mixed: task, shopping, reminder, appointment and note each land once {r}')
    check(len(st['reminders']) == 1 and len(st['appts']) == 1 and [m['t'] for m in st['moves']] == ['Call the vet'], 'mixed: one reminder, one appointment, one to-do')
    check(pg.input_value('#yapq') == '', 'mixed: the box is cleared after saving')
    pg.close()

    # AI down: the phone puts the event on her schedule and ties the reminder to it
    pg = open_(ctx, None)
    send(pg, 'Put jiu-jitsu on my schedule at 5 PM today. Remind me 30 minutes before jiu-jitsu.', 1200); st = S(pg)
    check([(a['t'], a['time']) for a in st['appts']] == [('Jiu-jitsu', '17:00')] and not any('jiu' in m['t'].lower() for m in st.get('moves', [])), f'on the phone: jiu-jitsu goes to Coming up, not to-dos {st.get("appts")} {[m["t"] for m in st.get("moves", [])]}')
    check(len(st['reminders']) == 1 and pg.evaluate("s=>new Date(s).toLocaleTimeString('en-US',{hour:'numeric',minute:'2-digit'})", st['reminders'][0]['at']) == '4:30 PM', 'on the phone: the reminder is 4:30 PM')
    check(head(pg, '#capdone').startswith('Saved on this phone'), 'on the phone: said as saved on this phone, not handled')
    pg.close()
    # an ordinary "call Mom at 5" on the phone stays a to-do
    pg = open_(ctx, None); send(pg, 'Call Mom at 5 today', 1200)
    check(not S(pg).get('appts'), 'on the phone: "call Mom at 5" is not made into an appointment')
    pg.close(); ctx.close()

    # the app left open overnight: today moves with the clock
    ctx = context(clock='2026-12-20T23:58:00-05:00')
    pg = open_(ctx, ai(remember=[APPT('Jiu-jitsu', '17:00')]))
    pg.clock.run_for(5 * 60 * 1000); pg.wait_for_timeout(200)
    send(pg, 'Put jiu-jitsu on my schedule at 5 PM today')
    sent = pg.sorts[-1]['ctx']
    check(sent['date'].startswith('Mon Dec 21') and sent['now'].startswith('Monday 2026-12-21T00:0'), f'overnight: her context says the new day {sent["date"]} / {sent["now"]}')
    check('Jiu-jitsu' in pg.inner_text('#schedtoday') and 'Jiu-jitsu' not in pg.inner_text('#appts') and 'DECEMBER 21' in pg.inner_text('#gdate').upper(), 'overnight: the event shows in Your schedule today, and the greeting has the new date')
    pg.close(); ctx.close()
    # her own time zone
    ctx = context(tz='Europe/London', clock='2026-12-21T09:00:00+00:00')
    pg = open_(ctx, ai()); send(pg, 'Remind me to call the bank at 3pm')
    check(pg.sorts[-1]['ctx']['now'].startswith('Monday 2026-12-21T09:0'), f'time zone: her local time goes with the request {pg.sorts[-1]["ctx"]["now"]}')
    pg.close(); ctx.close()

    # ================= 3. Voice capture (stand-in recognition) =================
    ctx = context(sr=True)
    pg = open_(ctx, ai(shopping=[{"item": "Eggs", "q": "eggs"}]))
    check(pg.locator('#micq').is_hidden() and pg.locator('#mics').is_hidden(), 'voice off: no microphone unless voice is switched on for testing')
    pg.close()
    pg = open_(ctx, ai(shopping=[{"item": "Eggs", "q": "eggs"}]), path='/?voice=1')
    check(pg.locator('#micq').is_visible(), 'voice test: the microphone shows on Today')
    tab(pg, 'shop'); check(pg.locator('#mics').is_visible(), 'voice test: and in Shopping')
    pg.click('#mics'); pg.wait_for_timeout(120)
    check(pg.get_attribute('#mics', 'aria-pressed') == 'true' and 'voice into text' in pg.inner_text('#toast'), 'voice: listening, with a one-time note on who turns speech into text')
    pg.evaluate("__say('I need eggs', false)"); pg.wait_for_timeout(50)
    check(pg.input_value('#shopq') == 'I need eggs' and not pg.sorts, 'voice: her words appear in the box and nothing is sent')
    pg.evaluate("__say('I need eggs', true)"); pg.click('#mics'); pg.wait_for_timeout(120)
    check(pg.get_attribute('#mics', 'aria-pressed') == 'false' and pg.input_value('#shopq') == 'I need eggs', 'voice cancel: tapping again stops listening and keeps the words to edit')
    pg.fill('#shopq', 'I need eggs and bread'); pg.click('#mics'); pg.wait_for_timeout(100); pg.evaluate("__say('please', false)"); pg.wait_for_timeout(50)
    pg.click('#shopgo'); pg.wait_for_timeout(900)
    check(pg.sorts and pg.sorts[-1]['text'] == 'I need eggs and bread please' and pg.input_value('#shopq') == '' and pg.get_attribute('#mics', 'aria-pressed') == 'false', 'voice send: Send while listening stops and sends exactly what she sees')
    pg.evaluate("__say('late words', true)"); pg.wait_for_timeout(50)
    check(pg.input_value('#shopq') == '', 'voice send: words arriving after Send do not come back into the box')
    tab(pg, 'today'); pg.click('#micq'); pg.wait_for_timeout(100); tab(pg, 'shop')
    check(pg.get_attribute('#micq', 'aria-pressed') == 'false', 'voice: leaving the screen stops listening')
    pg.close()
    pg = open_(ctx, ai(), path='/?voice=1'); pg.evaluate("window.__srDeny=true"); pg.click('#micq'); pg.wait_for_timeout(200)
    check(pg.locator('#micq').is_visible() and 'microphone is off' in pg.inner_text('#toast') and pg.locator('#yapq').is_editable(), 'voice denied: she is told how to turn it on, and typing still works')
    pg.close(); ctx.close()
    ctx = context(); ctx.add_init_script('delete window.SpeechRecognition; delete window.webkitSpeechRecognition; window.SpeechRecognition=undefined; window.webkitSpeechRecognition=undefined;')  # no speech recognition in this browser
    pg = open_(ctx, ai(), path='/?voice=1')
    check(pg.locator('#micq').is_hidden() and pg.locator('#mics').is_hidden(), 'voice unsupported: no microphone at all')
    check('or use your phone keyboard' in pg.content() and 'Type or speak' not in pg.content(), 'copy: the front page no longer promises speaking to Feralina')
    pg.close(); ctx.close()

    print(f'\n{passed} passed, {failed} failed'); sys.exit(1 if failed else 0)

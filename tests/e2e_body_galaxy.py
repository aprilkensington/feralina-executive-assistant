"""Body: her workouts are chosen, kept and changed in place. My Galaxy: the vision board shows distinct photographs
until her own pictures take their places, and nothing of hers is lost. Run against the mock server."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _fast import fast
import json, base64, io
from playwright.sync_api import sync_playwright
BASE = (sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8790').rstrip('/')
passed = failed = 0
def check(c, n):
    global passed, failed
    print(('ok    ' if c else 'FAIL  ') + n); passed += bool(c); failed += (not c)
S = "JSON.parse(localStorage.getItem('feralina.dash.v2')||'null')"
G = "JSON.parse(localStorage.getItem('feralina.galaxy.v1')||'null')"
def member(**k):
    s = {'name': 'April', 'known': True, 'galaxyAsked': True, 'welcomeSeen': True, 'memberOk': True, 'memberEmail': 'a@example.com', 'session': 'x', 'moves': [{'t': 'One', 'd': False}]}; s.update(k); return s
def png(color):
    from PIL import Image
    b = io.BytesIO(); Image.new('RGB', (300, 400), color).save(b, 'PNG'); return b.getvalue()
def setup(pg, s, g=None, d=None):
    pg.goto(BASE + '/'); pg.evaluate("([s,g,d])=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2',JSON.stringify(s)); if(g) localStorage.setItem('feralina.galaxy.v1',JSON.stringify(g)); if(d) localStorage.setItem('feralina.design.v1',JSON.stringify(d));}", [s, g, d]); pg.reload(); pg.wait_for_timeout(700)
def tab(pg, v): pg.click('.tab[data-go=%s]' % v); pg.wait_for_timeout(500)
with sync_playwright() as p:
    b = fast(p.chromium.launch()); ctx = b.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    pg = ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/api/**', lambda r: r.fulfill(status=200, content_type='application/json', body='{"ok":true,"items":[]}'))

    # ---------- Body: workouts ----------
    setup(pg, member()); tab(pg, 'body'); mc = pg.inner_text('#movecard')
    check('move your body' in mc.lower() and 'Choose what you enjoy' in mc and pg.locator('#movecard [data-move]').count() == 7, 'no preference yet: Body offers all seven workouts to choose from')
    check(pg.locator('#movecard a.lrow').count() == 0, 'no preference yet: no generic recommendations are shown')
    pg.click('#movecard [data-move=pilates]'); pg.wait_for_timeout(300); pg.click('#movecard [data-move=walking]'); pg.wait_for_timeout(300)
    fit = pg.evaluate(S)['fit']; check(fit['want'] == 'yes' and fit['goals'] == ['pilates', 'walking'], 'choosing saves to the same place Settings and the welcome questions use')
    pg.click('#movecard [data-movedone]'); pg.wait_for_timeout(300); mc = pg.inner_text('#movecard')
    links = pg.evaluate("[...document.querySelectorAll('#movecard a.lrow')].map(a=>a.href)")
    check('April, your pilates and walking are here whenever you want them' in mc and len(links) == 4 and all('youtube.com/results' in u for u in links), 'chosen: both workouts and their links are shown, addressed to her')
    check(any('pilates' in u for u in links) and any('walking' in u for u in links) and pg.locator('#movecard [data-move]').count() == 0, 'every chosen workout has its own links; the chooser is put away')
    pg.reload(); pg.wait_for_timeout(700); tab(pg, 'body')
    check(pg.locator('#movecard a.lrow').count() == 4, 'after closing and reopening, her workouts are still there')
    pg.click('#movecard [data-moveedit]'); pg.wait_for_timeout(300)
    check(pg.locator('#movecard [data-move][aria-pressed=true]').count() == 2, 'Change my workouts: her current choices are marked')
    pg.click('#movecard [data-move=pilates]'); pg.wait_for_timeout(300); pg.click('#movecard [data-move=yoga]'); pg.wait_for_timeout(300); pg.click('#movecard [data-movedone]'); pg.wait_for_timeout(300)
    check(pg.evaluate(S)['fit']['goals'] == ['walking', 'yoga'] and 'walking and yoga' in pg.inner_text('#movecard'), 'she can change her preferences')
    pg.evaluate("document.querySelector('[data-go=me]').click()"); pg.wait_for_timeout(500); pressed = pg.evaluate("[...document.querySelectorAll('#knows [data-kc=fitGoals][aria-pressed=true]')].map(b=>b.dataset.v)")
    check(sorted(pressed) == ['walking', 'yoga'], 'Settings shows the same choices %s' % pressed)
    tab(pg, 'body'); pg.click('#movecard [data-moveedit]'); pg.click('#movecard [data-moveoff]'); pg.wait_for_timeout(300)
    check(pg.evaluate(S)['fit']['want'] == 'no' and pg.evaluate(S)['fit']['goals'] == ['walking', 'yoga'] and 'Choose what you enjoy' in pg.inner_text('#movecard'), 'Not right now: links are put away and her choices are kept')
    # members who chose before this update see what they saw before, and more
    setup(pg, member(fit={'want': 'yes', 'goals': []})); tab(pg, 'body')
    check(pg.locator('#movecard a.lrow').count() == 2 and 'walking' in pg.inner_text('#movecard').lower(), 'existing member who said yes without a focus still gets walking, as before')
    setup(pg, member(fit={'want': 'gentle', 'goals': ['dance', 'strength', 'mobility']}, ns='heavy')); tab(pg, 'body'); mc = pg.inner_text('#movecard')
    check(pg.locator('#movecard a.lrow').count() == 3, 'gently: one link for each of her workouts')
    pg.evaluate("document.querySelector('#feels')&&0"); pg.evaluate("()=>{ const b=[...document.querySelectorAll('.states button, .states .chip')].find(x=>/heavy/i.test(x.textContent)); if(b) b.click(); }"); pg.wait_for_timeout(500)
    check('Shorter ones today' in pg.inner_text('#movecard') or pg.evaluate(S).get('ns') != 'heavy', 'on a heavy check-in the links are the shorter ones')
    setup(pg, member(fit={'want': 'yes', 'goals': ['pilates', 'walking', 'yoga']})); tab(pg, 'body')
    import datetime as _dt
    exp = ['pilates', 'walking', 'yoga'][pg.evaluate("new Date().getDate()") % 3]
    heads = pg.evaluate("[...document.querySelectorAll('#movecard .moveh')].map(h=>h.textContent)")
    check(len(heads) == 3 and pg.locator('#movecard a.lrow').count() == 6, 'three chosen workouts: all three and all their links stay visible')
    check(pg.locator('#movecard .movetoday').count() == 1 and heads[0].lower().startswith(exp) and 'Today' in heads[0], 'one of them is marked as today\'s suggestion, by the same daily rotation as before, and listed first %s' % heads)
    check('your pilates, walking and yoga' in pg.inner_text('#movecard'), 'her own order is kept in the greeting')
    check(len(pg.locator('.tab').all()) == 5, 'no new primary navigation tab')

    # ---------- My Galaxy: vision board ----------
    reqs = []; pg.on('request', lambda r: reqs.append(r.url) if '/vision-board/photos/' in r.url else None)
    setup(pg, member(), {'northStar': 'A calm, beautiful year.', 'items': []}); tab(pg, 'galaxy'); pg.wait_for_timeout(1500)
    names = sorted(set(u.split('/')[-1] for u in reqs))
    check(len(names) == 8, 'no pictures of her own: eight different photographs fill the board (%d)' % len(names))
    check(pg.evaluate("(document.querySelector('#ybimg')||{}).src||''").startswith('data:image/jpeg') and 'Add your own photos' in pg.inner_text('#vboard'), 'the board is drawn and invites her own photos')
    cells = pg.evaluate("""async()=>{ const c=await drawYearBoard({images:[],fill:['door','drive','easel','table','study','pool','portrait','shopfront'].map(n=>'/design/vision-board/photos/'+n+'.webp')}); const x=c.getContext('2d'); return [[180,60],[540,60],[900,60],[60,560],[1020,560],[155,1330],[520,1330],[905,1330]].map(p=>[...x.getImageData(p[0]-20,p[1]-20,40,40).data].reduce((a,v)=>a+v,0)); }""")
    check(len(set(cells)) == 8, 'every place on the board shows a different picture')
    old = pg.evaluate("async()=>{ const u='/design/vision-board/photos/door.webp'; const c=await drawYearBoard({images:[u]}); const x=c.getContext('2d'); const a=[...x.getImageData(160,40,40,40).data].join(), b=[...x.getImageData(520,40,40,40).data].join(); return a===b; }")
    check(old is True, 'the Life Designer drawing is unchanged when no fill is asked for')
    pg.set_input_files('#ybin', [{'name': 'a.png', 'mimeType': 'image/png', 'buffer': png('#aa3322')}, {'name': 'b.png', 'mimeType': 'image/png', 'buffer': png('#2255aa')}]); pg.wait_for_timeout(1200)
    g = pg.evaluate(G); check(len(g.get('boardOwn', [])) == 2 and all(u.startswith('data:image/jpeg') for u in g['boardOwn']) and pg.locator('.ybthumbs li').count() == 2, 'her uploaded photos are saved with her Galaxy and listed')
    px = pg.evaluate("async()=>{ const im=document.querySelector('#ybimg'); await im.decode(); const c=document.createElement('canvas'); c.width=1080; c.height=1350; const x=c.getContext('2d'); x.drawImage(im,0,0,1080,1350); return [[...x.getImageData(180,100,1,1).data],[...x.getImageData(540,100,1,1).data]]; }")
    check(px[0][0] > 120 and px[0][2] < 110 and px[1][2] > 120 and px[1][0] < 110, 'her photos take the first places on the board %s' % px)
    pg.reload(); pg.wait_for_timeout(700); tab(pg, 'galaxy'); pg.wait_for_timeout(800)
    check(pg.locator('.ybthumbs li').count() == 2, 'her photos are still there after reopening')
    pg.click('[data-ybdel="0"]'); pg.wait_for_timeout(500)
    check(len(pg.evaluate(G)['boardOwn']) == 1 and 'removed' in pg.inner_text('#toast').lower(), 'she can remove one of her photos')
    # pictures she already had are preserved and come first
    own = 'data:image/png;base64,' + base64.b64encode(png('#118833')).decode()
    setup(pg, member(), {'northStar': '', 'items': [], 'boardLib': ['/design/vision-board/images/heritage/001.webp']}, {'images': [own], 'board': []}); tab(pg, 'galaxy'); pg.wait_for_timeout(1500)
    d = pg.evaluate("JSON.parse(localStorage.getItem('feralina.design.v1'))"); g = pg.evaluate(G)
    check(d['images'] == [own] and g['boardLib'] == ['/design/vision-board/images/heritage/001.webp'], 'existing vision board pictures are untouched')
    px = pg.evaluate("async()=>{ const im=document.querySelector('#ybimg'); await im.decode(); const c=document.createElement('canvas'); c.width=1080; c.height=1350; const x=c.getContext('2d'); x.drawImage(im,0,0,1080,1350); return [...x.getImageData(180,100,1,1).data]; }")
    check(px[1] > 100 and px[0] < 90, 'her existing picture is shown first %s' % px)
    check('Your pictures come first' in pg.inner_text('#vboard'), 'the note says her pictures come first')
    # placeholder photographs are never treated as hers
    setup(pg, member(), {'northStar': 'A calm year.', 'items': []}); bodies = []
    pg.on('request', lambda r: bodies.append(r.post_data or '') if '/api/' in r.url and r.method == 'POST' else None)
    tab(pg, 'galaxy'); pg.wait_for_timeout(1500); tab(pg, 'today'); pg.wait_for_timeout(500)
    saved = json.dumps([pg.evaluate(S), pg.evaluate(G), pg.evaluate("localStorage.getItem('feralina.design.v1')")])
    check('vision-board/photos' not in saved, 'placeholder photographs are not saved into her information')
    g = pg.evaluate(G); check(not g.get('boardOwn') and not g.get('boardLib') and not g.get('items') and 'Your pictures come first' not in pg.inner_text('#vboard'), 'they are not counted as her pictures or as her goals')
    check(not any('vision-board/photos' in b for b in bodies), 'they are never sent to Feralina as her goals')
    check('take the place of these' in pg.inner_text('#vboard'), 'the board says they are stand-ins for her own')
    # ---------- Shopping: adding comes first (capture box above the list, owner 2026-12-21) ----------
    many = [{'t': 'Item %d' % i, 'q': 'item', 'd': False} for i in range(30)]
    setup(pg, member(list=many)); tab(pg, 'shop')
    cap = pg.locator('#shopq').bounding_box(); go_ = pg.locator('#shopgo').bounding_box(); lw = pg.locator('#listwrap').bounding_box()
    check(cap['y'] + cap['height'] < 844 - 90 and go_['y'] + go_['height'] < 844 - 90 and cap['y'] < lw['y'] and pg.evaluate('window.scrollY') == 0 and pg.inner_text('#shopcaph') == 'What do you need?', 'shopping: the capture box and Send sit above a 30-item list, on screen without scrolling')
    first = pg.evaluate("document.querySelector('#shoplist').firstElementChild.id")
    check(first == 'shopaddw' and pg.locator('#shopaddw summary').is_visible(), 'shopping: adding one item yourself is still first in the list card')
    pg.click('#shopaddw summary'); pg.fill('#newshop', 'Candles'); pg.click('#addshop button[type=submit]'); pg.wait_for_timeout(400)
    check(len(pg.evaluate(S)['list']) == 31 and pg.evaluate("document.activeElement.id") == 'newshop' and pg.locator('#shoplist #newshop').bounding_box()['y'] < 600, 'shopping: adding by hand works as before and the field stays open for the next item')
    # ---------- Attachments: production behavior ----------
    setup(pg, member()); sent = []
    pg.unroute('**/api/**'); pg.route('**/api/**', lambda r: (sent.append(r.request.url), r.fulfill(status=200, content_type='application/json', body='{"ok":true,"items":[],"v":{"reply":"Read.","moves":[],"list":[]}}'))[1])
    pg.fill('#yapq', 'Add the dates from this'); pg.set_input_files('#docphoto', [{'name': 'a.png', 'mimeType': 'image/png', 'buffer': png('#445566')}]); pg.wait_for_timeout(1500)
    check(any('/api/document' in u for u in sent) and pg.locator('.doctray:not([hidden])').count() == 0, 'attachments: a chosen photo is read straight away, as in production; no preview tray')
    check(errs == [], f'no page errors {errs}')
    b.close()
print(f'\n{passed} passed, {failed} failed'); sys.exit(1 if failed else 0)

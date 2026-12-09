"""End-to-end checks for the launch blockers (Playwright, Python).

Runs against a local server that serves this repo and api/ai.js with OpenAI and
Resend mocked (see the README of the test setup). Default: http://localhost:8790
  python3 tests/e2e.py [base_url]
Exits non-zero if any check fails. Screenshots go to $SHOTS (default /tmp/fix/shots) and,
for the Batch 2 and 3 checks, $SHOTS2 (default /tmp/fix/shots2), with a11y-results.json.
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
GUARANTEE = "30-day mental load guarantee. If Feralina isn't reducing your mental load after 30 days, email hello@aprilkensington.com for a full refund. No questions asked."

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


# A guest who has used today's free sort still gets the support card, never the paywall, when her words sound unsafe.
PHRASES = ["I want to end my life", "honestly I'd like to sleep and never wake up", "I don't see the point anymore", "thinking about ending it", "sometimes I wish I could disappear for a while", "everyone would be better off without me honestly"]
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 430, 'height': 932})
    for ph in PHRASES:
        pg = open_ea(ctx, {'freeSortDate': __import__('datetime').date.today().isoformat(), 'known': True, 'galaxyAsked': True})
        view(pg, 'yap'); pg.fill('#yap', ph + '. also pay rent'); pg.click('#yapgo'); pg.wait_for_timeout(700)
        sheet = pg.locator('.sheet-bg').count()
        txt = main_text(pg)
        check(sheet == 0 and '988' in txt and 'Samaritans' in txt, f'guest crisis after free sort shows support, not the paywall: {ph!r}')
        pg.close()
    b.close()
print(f"{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)

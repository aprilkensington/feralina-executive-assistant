"""Deployment and rollback check: one saved workspace is opened by production, then by this candidate, used, opened by production again
(rollback) and by the candidate again. Usage: python3 tests/rollback_check.py [production git ref, default origin/main], with the mock server running."""
import sys, json, io; sys.path.insert(0,'/home/claude/feralina-executive-assistant/tests')
from _fast import fast
from playwright.sync_api import sync_playwright
from PIL import Image
import subprocess
S0={'name':'Maya','known':True,'galaxyAsked':True,'welcomeSeen':True,'north':'A calm, beautiful year.','moves':[{'t':'Book the dentist','d':False},{'t':'Send the invoice','d':True}],'list':[{'t':'Oat milk','q':'oat milk','d':False}]}; S0.update({'memberOk':True,'memberEmail':'member@example.com','session':'sess-token','renewedAt':1797000000000,'fit':{'want':'gentle','goals':['yoga']},'blueBg':False,'reminders':[{'id':'r1','text':'Call the vet','at':1890000000000,'synced':True}],'notify':True}); S0.pop('purchases',None)
G0={'northStar':'A calm, beautiful year.','items':[{'t':'Painting','s':'stays','a':'joy'}],'year':2027}; D0={'images':['data:image/png;base64,iVBORw0KGgo='],'board':[],'answers':{'a':1}}
REF=sys.argv[1] if len(sys.argv)>1 else 'origin/main'
show=lambda p: subprocess.run(['git','show',REF+':'+p],capture_output=True,text=True,check=True).stdout
PROD=show('index.html'); PYB=show('design/year-board.js')
b0=io.BytesIO(); Image.new('RGB',(300,400),'#aa3322').save(b0,'PNG')
ok=True
def check(c,n):
    global ok; ok=ok and bool(c); print(('ok    ' if c else 'FAIL  ')+n)
KEEP=['moves','list','reminders','memberOk','memberEmail','session','renewedAt','name','notify','north'] 
def same(a,b,keys): return [k for k in keys if k in a and json.dumps(a.get(k),sort_keys=True)!=json.dumps(b.get(k),sort_keys=True)]
with sync_playwright() as p:
    b=fast(p.chromium.launch()); ctx=b.new_context(viewport={'width':390,'height':844},service_workers='block'); pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    mode={'prod':True}
    pg.route('**/api/**', lambda r: r.fulfill(status=200, content_type='application/json', body=json.dumps({'ok':True,'items':[],'member':True,'email':'member@example.com'})))
    pg.route('http://localhost:8790/', lambda r: r.fulfill(status=200, content_type='text/html', body=PROD) if mode['prod'] else r.continue_())
    pg.route('**/design/year-board.js*', lambda r: r.fulfill(status=200, content_type='application/javascript', body=PYB) if mode['prod'] else r.continue_())
    get=lambda k: pg.evaluate("k=>JSON.parse(localStorage.getItem(k)||'null')",k)
    tour=lambda: [ (pg.click('.tab[data-go=%s]'%v), pg.wait_for_timeout(600)) for v in ['shop','body','galaxy','today'] ]
    # 0. production today, with a member's saved information
    pg.goto('http://localhost:8790/'); pg.evaluate("([s,g,d])=>{localStorage.clear(); localStorage.setItem('feralina.dash.v2',JSON.stringify(s)); localStorage.setItem('feralina.galaxy.v1',JSON.stringify(g)); localStorage.setItem('feralina.design.v1',JSON.stringify(d));}",[S0,G0,D0]); pg.reload(); pg.wait_for_timeout(1200); tour()
    P0,PG0=get('feralina.dash.v2'),get('feralina.galaxy.v1'); KEEP=[k for k in P0 if k not in ('secOpen','sortedFrom')]
    # 1. deployment: the candidate opens the same browser storage
    mode['prod']=False; pg.reload(); pg.wait_for_timeout(1200); tour(); C1,CG1=get('feralina.dash.v2'),get('feralina.galaxy.v1')
    check(same(P0,C1,KEEP)==[] and same(PG0,CG1,list(PG0))==[] and get('feralina.design.v1')==D0 and not pg.evaluate("document.documentElement.classList.contains('landing-mode')"), 'deployment: every saved field from production is unchanged, and she is still signed in %s' % same(P0,C1,KEEP))
    # she uses the new version: cotton background, workouts, a board photo, a new task
    pg.evaluate("document.querySelector('[data-go=me]').click()"); pg.wait_for_timeout(500); pg.evaluate("document.querySelector('[data-theme=cotton]').click()"); pg.wait_for_timeout(300)
    pg.click('.tab[data-go=body]'); pg.wait_for_timeout(400); pg.click('#movecard [data-moveedit]'); pg.click('#movecard [data-move=pilates]'); pg.click('#movecard [data-movedone]')
    pg.click('.tab[data-go=galaxy]'); pg.wait_for_timeout(800); pg.set_input_files('#ybin',[{'name':'a.png','mimeType':'image/png','buffer':b0.getvalue()}]); pg.wait_for_timeout(1200)
    pg.click('.tab[data-go=shop]'); pg.wait_for_timeout(300); pg.click('#shopaddw summary'); pg.fill('#newshop','Candles'); pg.click('#addshop button[type=submit]'); pg.wait_for_timeout(300)
    C2,CG2=get('feralina.dash.v2'),get('feralina.galaxy.v1')
    check(C2.get('theme')=='cotton' and C2['fit']['goals']==['yoga','pilates'] and len(CG2.get('boardOwn',[]))==1 and any(x['t']=='Candles' for x in C2['list']), 'new version used: cotton background chosen, a workout added, a board photo added, a shopping item added')
    # 2. rollback: production opens what the new version saved
    mode['prod']=True; e0=len(errs); pg.reload(); pg.wait_for_timeout(1500); tour(); R,RG=get('feralina.dash.v2'),get('feralina.galaxy.v1'); K2=[k for k in C2 if k not in ('secOpen','sortedFrom')]
    check(len(errs)==e0, 'rollback: production opens it with no errors %s' % errs[e0:])
    check(same(C2,R,K2)==[] , 'rollback: every saved field survives, including reminders, sign-in, tasks, shopping, workouts and the cotton choice %s' % same(C2,R,K2))
    check(RG.get('boardOwn')==CG2.get('boardOwn') and same(CG2,RG,list(CG2))==[] and get('feralina.design.v1')==D0, 'rollback: Galaxy, her added board photo and Life Designer pictures are still saved')
    check(not pg.evaluate("document.documentElement.classList.contains('landing-mode')") and R.get('memberOk') is True, 'rollback: she is still signed in')
    bgc=pg.evaluate("getComputedStyle(document.body).backgroundColor"); check(R.get('theme')=='cotton', 'rollback: production does not know the cotton background, so it shows its own default ground (%s) and leaves her choice saved' % bgc)
    pg.click('.tab[data-go=body]'); pg.wait_for_timeout(400); check('pilates' in pg.inner_text('#movecard').lower() or 'yoga' in pg.inner_text('#movecard').lower(), 'rollback: production shows her workouts from the same saved preference')
    # 3. redeploy: the candidate again
    mode['prod']=False; pg.reload(); pg.wait_for_timeout(1200); pg.click('.tab[data-go=galaxy]'); pg.wait_for_timeout(900); F,FG=get('feralina.dash.v2'),get('feralina.galaxy.v1')
    check(F.get('theme')=='cotton' and len(FG.get('boardOwn',[]))==1 and pg.locator('.ybthumbs li').count()==1 and same(R,F,[k for k in K2 if k!='reminders'])==[], 'after returning to the new version: cotton background, board photo and everything else are back as she left them')
    check(json.dumps(F.get('reminders'))==json.dumps(R.get('reminders')), 'reminders unchanged throughout')
    check(errs==[], 'no page errors in any version %s' % errs)
    b.close()
print('ALL OK' if ok else 'FAILED'); sys.exit(0 if ok else 1)

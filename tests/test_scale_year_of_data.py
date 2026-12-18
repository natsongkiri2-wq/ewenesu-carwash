"""A very busy year (400 days of made-up data): the app must start quickly,
without errors, and no page may become a huge scroll."""
import os,sys,json,time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import seed, CHROME, SHOTS
data, LIB, base = seed(400)
from playwright.sync_api import sync_playwright
res=[]
def ok(n,c,x=''): res.append(c); print(('PASS ' if c else 'FAIL ')+n,x)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844})
    ctx.add_init_script("""(()=>{const d=%s;try{if(!localStorage.getItem('ewenesu_staff')){for(const k in d)localStorage.setItem(k,d[k]);}sessionStorage.setItem('lk_unlocked','1');}catch(e){}})()"""%json.dumps(data))
    ctx.route('**/*',lambda r: (r.fulfill(path=[v for k,v in LIB.items() if r.request.url.endswith(k)][0],content_type='application/javascript') if any(r.request.url.endswith(k) for k in LIB) else (r.continue_() if r.request.url.startswith('file:') else r.abort())))
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e))); pg.on('dialog',lambda d:d.accept())
    t=time.time(); pg.goto(base); pg.wait_for_timeout(1500)
    ok('boots without errors',errs==[],errs)
    for tab,limit in [('form',3000),('attendance',9000),('expenses',9000),('revenue',9000),('sync',6000)]:
        pg.evaluate(f"switchView('{tab}')"); pg.wait_for_timeout(400)
        h=pg.evaluate("document.documentElement.scrollHeight")
        ok(f'{tab} tab height {h}px < {limit}',h<limit)
    pg.evaluate("switchView('form')"); pg.wait_for_timeout(300)
    pg.fill('#plate','99999'); pg.fill('#svc_exterior_wash','1600'); pg.fill('#paid','1600')
    t0=time.time(); pg.evaluate('handleSave()'); ms=(time.time()-t0)*1000
    ok(f'saving a sale takes {ms:.0f} ms (< 500)',ms<500)
    ok('no page errors at the end',errs==[],errs)
    b.close()
print('ALL PASS' if all(res) else 'SOME FAIL')

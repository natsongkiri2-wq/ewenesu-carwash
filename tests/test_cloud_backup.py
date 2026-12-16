import os,sys,json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import seed, CHROME, SHOTS
data, LIB, base = seed(60)
from playwright.sync_api import sync_playwright
res=[]
def ok(n,c,x=''): res.append(c); print(('PASS ' if c else 'FAIL ')+n,x)
calls=[]; mode={'v':'ok'}
def sb(route):
    req=route.request
    if req.method=='OPTIONS':
        route.fulfill(status=204,headers={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'*'}); return
    calls.append({'h':dict(req.headers),'b':req.post_data})
    if mode['v']=='ok': route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body='{"ok":true}')
    else: route.fulfill(status=500,headers={'access-control-allow-origin':'*'},body='boom')
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844})
    ctx.add_init_script("""(()=>{const d=%s;try{if(!localStorage.getItem('ewenesu_staff')){for(const k in d)localStorage.setItem(k,d[k]);}sessionStorage.setItem('lk_unlocked','1');}catch(e){}})()"""%json.dumps(data))
    ctx.route('**/*',lambda r: (r.fulfill(path=[v for k,v in LIB.items() if r.request.url.endswith(k)][0],content_type='application/javascript') if any(r.request.url.endswith(k) for k in LIB) else (r.continue_() if r.request.url.startswith('file:') else r.abort())))
    ctx.route('https://tuasnguxmrtihcdnntwo.supabase.co/**',sb)
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e))); pg.on('dialog',lambda d:d.accept())
    pg.goto(base); pg.wait_for_timeout(8500)
    ok('auto upload happened once at boot',len(calls)==1,len(calls))
    c=calls[0]; body=json.loads(c['b'])
    ok('headers use publishable key',c['h'].get('apikey','').startswith('sb_publishable_') and c['h'].get('authorization','').startswith('Bearer sb_publishable_'))
    ok('body shape',set(body)=={'p_day','p_device','p_payload'} and body['p_payload']['app']=='Ewenesu Car Wash Register')
    ok('p_day is today',body['p_day']==pg.evaluate("todayStr()"),body['p_day'])
    d=body['p_payload']['data']
    ok('has app data',len(d)>5 and 'ewenesu_cloud_backup_day' not in d and 'ewenesu_cloud_backup_at' not in d,len(d))
    ok('same keys as file backup',set(d)<=set(pg.evaluate("Object.keys(collectAppData())")))
    ok('size sane (<7.5M)',len(c['b'])<7500000,len(c['b']))
    ok('day + time recorded',pg.evaluate("localStorage.getItem('ewenesu_cloud_backup_day')")==pg.evaluate("todayStr()") and bool(pg.evaluate("localStorage.getItem('ewenesu_cloud_backup_at')")))
    ok('file-backup reminder cleared',pg.evaluate("document.getElementById('backupBannerHome').classList.contains('hidden')"))
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(500)
    ok('no second upload same day',len(calls)==1,len(calls))
    # status on reports tab
    pg.evaluate("switchView('sync')"); pg.wait_for_timeout(200)
    t=pg.evaluate("document.getElementById('cloudBackupStatus').textContent"); ok('status says today',t.startswith('☁️ Cloud backup: last uploaded today'),t)
    pg.evaluate("cloudBackupNow(true)"); pg.wait_for_timeout(600)
    ok('manual button uploads again',len(calls)==2,len(calls))
    ok('manual shows Uploaded',pg.evaluate("document.getElementById('cloudBackupStatus').textContent").endswith('✓ Uploaded.'))
    # failure path: new "day" -> clear key, server error
    mode['v']='fail'
    pg.evaluate("localStorage.removeItem('ewenesu_cloud_backup_day')")
    pg.evaluate("cloudBackupNow(false)"); pg.wait_for_timeout(600)
    ok('failed attempt not recorded as done',pg.evaluate("localStorage.getItem('ewenesu_cloud_backup_day')") is None and len(calls)==3)
    pg.evaluate("cloudBackupNow(true)"); pg.wait_for_timeout(600)
    t=pg.evaluate("document.getElementById('cloudBackupStatus').textContent"); ok('manual failure shows message','Upload failed' in t,t)
    ok('button re-enabled after failure',pg.evaluate("!document.getElementById('cloudBackupBtn').disabled"))
    # retry after failure on next foreground
    mode['v']='ok'
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.wait_for_timeout(600)
    ok('retries on next foreground and succeeds',pg.evaluate("localStorage.getItem('ewenesu_cloud_backup_day')")==pg.evaluate("todayStr()"))
    # offline
    n=len(calls); pg.evaluate("localStorage.removeItem('ewenesu_cloud_backup_day')")
    ctx.set_offline(True); pg.evaluate("cloudBackupNow(false)"); pg.wait_for_timeout(300)
    ok('offline: no attempt, no error',len(calls)==n and errs==[],errs)
    ctx.set_offline(False)
    pg.evaluate("window.dispatchEvent(new Event('online'))"); pg.wait_for_timeout(600)
    ok('online event triggers upload',len(calls)==n+1)
    # app data unchanged by backup
    ok('no page errors',errs==[],errs)
    b.close()
print('ALL PASS' if all(res) else 'SOME FAIL')

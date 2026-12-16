import os,sys,json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import seed, CHROME, SHOTS
data, LIB, base = seed(30)
from playwright.sync_api import sync_playwright
res=[]
def ok(n,c,x=''): res.append(c); print(('PASS ' if c else 'FAIL ')+n,x)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844})
    ctx.add_init_script("""(()=>{const d=%s;try{if(!localStorage.getItem('ewenesu_staff')){for(const k in d)localStorage.setItem(k,d[k]);}sessionStorage.setItem('lk_unlocked','1');}catch(e){}})()"""%json.dumps(data))
    ctx.route('**/*',lambda r: (r.fulfill(path=[v for k,v in LIB.items() if r.request.url.endswith(k)][0],content_type='application/javascript') if any(r.request.url.endswith(k) for k in LIB) else (r.continue_() if r.request.url.startswith('file:') else r.abort())))
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e))); pg.on('dialog',lambda d:d.accept())
    pg.goto(base); pg.wait_for_timeout(1500)
    def st(): return pg.evaluate("""({home:!document.getElementById('backupBannerHome').classList.contains('hidden'),
      homeErr:document.getElementById('backupBannerHome').classList.contains('error'),
      rep:!document.getElementById('backupBanner').classList.contains('hidden'),
      dot:!document.getElementById('backupDot').classList.contains('hidden'),
      urg:document.getElementById('backupDot').classList.contains('urgent'),
      txt:document.getElementById('backupBannerHomeText').textContent})""")
    def setb(days,dis=None):
        pg.evaluate("""([d,s])=>{localStorage.removeItem('ewenesu_backup_dismissed_at');
          if(d===null)localStorage.removeItem('ewenesu_last_backup_at');else localStorage.setItem('ewenesu_last_backup_at',new Date(Date.now()-d*86400000).toISOString());
          if(s!==null)localStorage.setItem('ewenesu_backup_dismissed_at',new Date(Date.now()-s*86400000).toISOString());checkBackupReminder()}""",[days,dis])
    setb(2); s=st(); ok('2 days: hidden',not s['home'] and not s['dot'],s)
    setb(8); s=st(); ok('8 days: home + reports + dot, not urgent',s['home'] and s['rep'] and s['dot'] and not s['urg'] and not s['homeErr'],s)
    ok('home text',s['txt'].startswith('Last backup was 8 days ago'))
    setb(15); s=st(); ok('15 days: urgent red',s['home'] and s['urg'] and s['homeErr'],s)
    setb(None); s=st(); ok('never backed up: shown',s['home'] and 'No backup yet' in s['txt'],s)
    # visible on first screen
    ok('banner visible on New Entry',pg.evaluate("document.getElementById('backupBannerHome').offsetHeight>0"))
    pg.screenshot(path=SHOTS+'/backup_home.png')
    pg.evaluate("dismissBackupReminder()"); s=st(); ok('Later hides right away',not s['home'] and not s['dot'],s)
    setb(15,2); s=st(); ok('Later expires after 1+ day',s['home'],s)
    pg.evaluate("recordBackupDone('test')"); s=st(); ok('backup done clears it',not s['home'] and not s['dot'],s)
    ok('no errors',errs==[],errs)
    b.close()
print('ALL PASS' if all(res) else 'SOME FAIL')

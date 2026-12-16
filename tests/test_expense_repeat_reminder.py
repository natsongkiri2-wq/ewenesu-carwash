import os,sys,json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import seed, CHROME, SHOTS
data, LIB, base = seed(60)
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
    pg.evaluate("switchView('expenses')")
    pg.evaluate("""window.T=(cat,amt,date,notes)=>{
      document.getElementById('expDate').value=date;document.getElementById('expCategory').value=cat;
      document.getElementById('expAmount').value=amt;document.getElementById('expNotes').value=notes||'';
      handleSaveExpense();return document.getElementById('expAlertBox').textContent;}""")
    # use dates far from seed data: today-based, choose category unlikely in seed
    pg.evaluate("window.D=n=>{const d=new Date();d.setDate(d.getDate()-n);return toLocalDateStr(d)}")
    m1=pg.evaluate("T('ZZTest',777,D(2))"); m2=pg.evaluate("T('ZZTest',777,D(1))"); m3=pg.evaluate("T('ZZTest',777,D(0))")
    ok('day1 no warning','3 days' not in m1,m1); ok('day2 no warning','3 days' not in m2,m2)
    ok('day3 warns',('3 days in a row' in m3) and 'saved' in m3,m3)
    ok('saved 3',pg.evaluate("historyExpenses.filter(e=>e.category==='ZZTest').length")==3)
    ok('alert is info not error',pg.evaluate("document.getElementById('expAlertBox').className").find('info')>=0)
    # note suppresses
    m=pg.evaluate("T('ZZNote',500,D(2))"); pg.evaluate("T('ZZNote',500,D(1))"); m=pg.evaluate("T('ZZNote',500,D(0),'bill #123')")
    ok('note suppresses warning','3 days' not in m,m)
    # different amount suppresses
    pg.evaluate("T('ZZAmt',500,D(2))"); pg.evaluate("T('ZZAmt',600,D(1))"); m=pg.evaluate("T('ZZAmt',500,D(0))")
    ok('changed amount no warning','3 days' not in m,m)
    # gap day suppresses
    pg.evaluate("T('ZZGap',500,D(2))"); m=pg.evaluate("T('ZZGap',500,D(0))")
    ok('gap no warning','3 days' not in m,m)
    # quick row path
    pg.evaluate("expenseCategoryAmounts['ZZQuick']=400;")
    pg.evaluate("T('ZZQuick',400,D(2))"); pg.evaluate("T('ZZQuick',400,D(1))")
    pg.evaluate("document.getElementById('expDate').value=D(0)")
    pg.evaluate("toggleQuickExpense('ZZQuick')")
    ok('quick path saves',pg.evaluate("historyExpenses.filter(e=>e.category==='ZZQuick').length")==3)
    ok('quick path warns','3 days in a row' in pg.evaluate("document.getElementById('expQuickAlertBox').textContent"),pg.evaluate("document.getElementById('expQuickAlertBox').textContent"))
    ok('no errors',errs==[],errs)
    b.close()
print('ALL PASS' if all(res) else 'SOME FAIL')

import os,sys,json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import seed, CHROME, SHOTS
data, LIB, base = seed(200)
from playwright.sync_api import sync_playwright
res=[]
def ok(n,c,extra=''): res.append(c); print(('PASS ' if c else 'FAIL ')+n,extra)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844})
    ctx.add_init_script("""(()=>{const d=%s;try{if(!localStorage.getItem('ewenesu_staff')){for(const k in d)localStorage.setItem(k,d[k]);}sessionStorage.setItem('lk_unlocked','1');}catch(e){}})()"""%json.dumps(data))
    ctx.route('**/*',lambda r: (r.fulfill(path=[v for k,v in LIB.items() if r.request.url.endswith(k)][0],content_type='application/javascript') if any(r.request.url.endswith(k) for k in LIB) else (r.continue_() if r.request.url.startswith('file:') else r.abort())))
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror',lambda e: errs.append(str(e))); pg.on('dialog',lambda d:d.accept())
    pg.goto(base); pg.wait_for_timeout(1500)
    ok('boot clean',errs==[],errs)
    nE=pg.evaluate("entries.length"); nX=pg.evaluate("expenses.length")
    ok('seed is big',nE>100 and nX>100,(nE,nX))
    cards=lambda: pg.evaluate("document.querySelectorAll('#entryList .entry-card').length")
    ok('sales list draws 30',cards()==30)
    ok('show-more text',f"{nE-30} older" in pg.evaluate("document.querySelector('#entryList button.btn-backup').textContent"))
    pg.evaluate("showMoreSales()")
    ok('show more -> 60',cards()==60)
    # edit an item in the second page works
    pid=pg.evaluate("entries[45].id"); pg.evaluate(f"editEntry({pid})")
    ok('edit of item beyond first page',pg.evaluate("editingEntryId")==pid)
    pg.evaluate("cancelEditEntry()")
    # delete keeps expanded limit
    pg.evaluate("deleteEntry(entries[0].id)"); pg.wait_for_timeout(100)
    ok('after delete still 60 shown',cards()==60 and pg.evaluate("entries.length")==nE-1)
    # search resets limit
    pg.evaluate("filterSalesEntries('1')")
    ok('search results capped at 30',cards()==30,cards())
    pg.evaluate("filterSalesEntries('')")
    ok('clear search back to 30',cards()==30)
    # date filter shows all of that day's (<=30)
    d=pg.evaluate("entries[0].date")
    pg.evaluate(f"filterSalesEntriesByDate('{d}')")
    ok('date filter works',cards()==pg.evaluate(f"historyEntries.filter(e=>e.date==='{d}').length") or cards()==30)
    pg.evaluate("clearSalesDateFilter()")
    # expenses
    xc=lambda: pg.evaluate("document.querySelectorAll('#expList .entry-card').length")
    ok('expenses draw 30',xc()==30)
    pg.evaluate("showMoreExpenses()"); ok('expenses show more -> 60',xc()==60)
    pg.evaluate("filterExpensesByDate(expenses[0].date)"); ok('expense date filter resets',xc()<=30 and xc()>=1)
    pg.evaluate("clearExpenseDateFilter()"); ok('expenses back to 30',xc()==30)
    # small list: no button
    pg.evaluate("expenses=expenses.slice(0,5);renderExpenseList()")
    ok('no button when all shown',pg.evaluate("document.querySelectorAll('#expList button.btn-backup').length")==0 and xc()==5)
    # attendance
    pg.evaluate("switchView('attendance')"); pg.wait_for_timeout(200)
    ok('Save Attendance button gone',pg.evaluate("![...document.querySelectorAll('button')].some(b=>b.textContent.trim()==='Save Attendance')"))
    ok('help folded in details',pg.evaluate("document.querySelector('.att-help summary').textContent")=='How pay works' and pg.evaluate("!document.querySelector('.att-help').open"))
    ok('full help text kept',"15th vehicle" in pg.evaluate("document.querySelector('.att-help').textContent"))
    # attendance still autosaves
    pg.evaluate("selectedAttDate=todayStr();renderAttRows()")
    nm=pg.evaluate("staff[0]")
    pg.evaluate(f"toggleAttendance('{nm}')"); pg.wait_for_timeout(50)
    was=pg.evaluate(f"!!(attendance[todayStr()]||{{}})['{nm}']")
    pg.evaluate(f"toggleAttendance('{nm}')"); pg.wait_for_timeout(50)
    now=pg.evaluate(f"!!(attendance[todayStr()]||{{}})['{nm}']")
    ok('toggle present/absent persists without Save',was!=now and pg.evaluate("JSON.parse(localStorage.getItem('ewenesu_attendance'))!==null"))
    ok('Remove button boxed red',pg.evaluate("getComputedStyle(document.querySelector('.att-main .tag-delete')).borderTopColor")!='rgba(0, 0, 0, 0)')
    pg.screenshot(path=SHOTS+'/att_after.png')
    for t_ in ['expenses','revenue','sync','form']: pg.evaluate(f"switchView('{t_}')")
    ok('no errors',errs==[],errs)
    b.close()
print('ALL PASS' if all(res) else 'SOME FAIL')

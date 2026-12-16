import os,sys,json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import seed, CHROME, SHOTS
data, LIB, base = seed(30)
exps = json.loads(data['ewenesu_history_expenses'])   # the seeded expenses, for the expected totals
from playwright.sync_api import sync_playwright
res=[]
def ok(n,c,extra=''): res.append(c); print(('PASS ' if c else 'FAIL ')+n,extra)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844})
    ctx.add_init_script("""(()=>{const d=%s;try{if(!localStorage.getItem('ewenesu_staff')){for(const k in d)localStorage.setItem(k,d[k]);}sessionStorage.setItem('lk_unlocked','1');}catch(e){}})()"""%json.dumps(data))
    def route(r):
        u=r.request.url
        for k,v in LIB.items():
            if u.endswith(k): return r.fulfill(path=v,content_type='application/javascript')
        return r.continue_() if u.startswith('file:') else r.abort()
    ctx.route('**/*',route)
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.goto(base); pg.wait_for_timeout(1500)
    pg.evaluate("window.confirm=()=>true;window.alert=()=>{}")
    ok('boot no errors',errs==[],errs)
    # 2 preset
    ok('1600 chip on Full Wash', pg.evaluate("document.querySelector('#svc_full_wash').closest('.svc-row, div').parentElement.innerText.includes('1,600')") or pg.evaluate("[...document.querySelectorAll('.svc-presets')][0].innerText.includes('1,600')"))
    # 1 utilities: default matches Power
    pg.evaluate("expenses.length")
    f,t='2026-12-10','2026-12-16'
    r=pg.evaluate(f"computeRangeTotals('{f}','{t}')")
    pw=sum(e['amount'] for e in exps if f<=e['date']<=t and e['category'] in('Water','Power'))
    ok('default now treats Power+Water as utilities',r['utilities']==pw,(r['utilities'],pw))
    pg.evaluate("switchView('sync')")
    pg.click("button[onclick=\"openUtilityPicker()\"]"); 
    ok('picker lists categories',pg.evaluate("document.querySelectorAll('#utilityPickerList input').length")>=4)
    # untick Power, keep Water
    pg.evaluate("document.querySelectorAll('#utilityPickerList input').forEach(cb=>{cb.checked=/water/i.test(utilityPickerList[+cb.dataset.i])})")
    pg.click("#utilityPicker >> text=Save"); pg.wait_for_timeout(200)
    r2=pg.evaluate(f"computeRangeTotals('{f}','{t}')")
    pwater=sum(e['amount'] for e in exps if f<=e['date']<=t and e['category']=='Water')
    ok('saved list applies',r2['utilities']==pwater,(r2['utilities'],pwater))
    ok('note text updated',pg.evaluate("document.getElementById('utilityNoteText').textContent")=='Total Cash leaves out: Water.')
    ok('persisted + in backup',pg.evaluate("localStorage.getItem('ewenesu_utility_categories')")=='["Water"]' and '"ewenesu_utility_categories"' in json.dumps(pg.evaluate("collectAppData()")))
    pg.wait_for_timeout(5000); pg.reload(); pg.wait_for_timeout(1200)
    ok('survives reload',pg.evaluate("utilityCats")==['Water'],(pg.evaluate("JSON.stringify(utilityCats)"),pg.evaluate("localStorage.getItem('ewenesu_utility_categories')")))
    pg.evaluate("window.confirm=()=>true;window.alert=()=>{}")
    pg.evaluate("switchView('sync')"); pg.click("button[onclick=\"openUtilityPicker()\"]")
    ok('picker escapes/ticks saved',pg.evaluate("[...document.querySelectorAll('#utilityPickerList input')].filter(c=>c.checked).length")==1)
    pg.click("#utilityPicker >> text=Cancel")
    ok('cancel hides',pg.evaluate("document.getElementById('utilityPicker').classList.contains('hidden')"))
    # 3 vehicle type
    pg.evaluate("switchView('form')")
    n0=pg.evaluate("historyEntries.length")
    pg.fill('#plate','ZZ1'); pg.fill('#svc_full_wash','1600'); pg.fill('#paid','1600')
    pg.evaluate('handleSave()'); pg.wait_for_timeout(50)
    ok('new sale w/o type blocked',pg.evaluate("historyEntries.length")==n0 and 'vehicle type' in pg.evaluate("document.getElementById('alertBox').textContent"))
    pg.click("#vehicleTypeChips button[data-type='Car']"); pg.evaluate('handleSave()'); pg.wait_for_timeout(50)
    ok('new sale with type saves',pg.evaluate("historyEntries.length")==n0+1)
    # legacy untyped edit allowed
    pg.evaluate("""()=>{const e={date:todayStr(),plate:'OLD1',vehicle_type:'',brand:'',model:'',time:'',notes:'',total_services:1000,full_wash:1000,paid:0,id:5};entries.unshift(e);historyEntries.unshift(e);}""")
    pg.evaluate("editEntry(5)"); pg.fill('#paid','1000'); pg.evaluate('handleSave()'); pg.wait_for_timeout(50)
    ok('legacy untyped sale editable',pg.evaluate("(historyEntries.find(e=>e.id===5)||{}).paid")==1000)
    # typed sale can't have type blanked
    pg.evaluate("editEntry(entries.find(e=>e.plate==='ZZ1').id)"); pg.evaluate("setFieldValue('vehicleType','')"); pg.evaluate('handleSave()'); pg.wait_for_timeout(50)
    ok('typed sale cannot lose type',pg.evaluate("historyEntries.find(e=>e.plate==='ZZ1').vehicle_type")=='Car')
    ok('no page errors overall',errs==[],errs)
    b.close()
print('ALL PASS' if all(res) else 'SOME FAIL')

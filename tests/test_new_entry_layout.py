import os,sys,json,datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import seed, CHROME, SHOTS
data, LIB, base = seed(30)
from playwright.sync_api import sync_playwright
res=[]
def ok(n,c,extra=''): res.append(c); print(('PASS ' if c else 'FAIL ')+n,extra)
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=CHROME,args=['--no-sandbox'])
    ctx=b.new_context(viewport={'width':390,'height':844},device_scale_factor=2,is_mobile=True,has_touch=True)
    ctx.add_init_script("""(()=>{const d=%s;try{if(!localStorage.getItem('ewenesu_staff')){for(const k in d)localStorage.setItem(k,d[k]);}sessionStorage.setItem('lk_unlocked','1');}catch(e){}})()"""%json.dumps(data))
    ctx.route('**/*',lambda r: (r.fulfill(path=[v for k,v in LIB.items() if r.request.url.endswith(k)][0],content_type='application/javascript') if any(r.request.url.endswith(k) for k in LIB) else (r.continue_() if r.request.url.startswith('file:') else r.abort())))
    pg=ctx.new_page(); errs=[]
    pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.on('dialog',lambda d:d.accept())
    pg.goto(base); pg.wait_for_timeout(1500); pg.evaluate("localStorage.setItem('ewenesu_last_backup_at',new Date().toISOString());checkBackupReminder()")
    ok('boot clean',errs==[],errs)
    vis_all=pg.evaluate("['entryDate','timeInput','brand','model','entryNotes'].every(i=>{const r=document.getElementById(i).getBoundingClientRect();return r.width>0&&r.height>0})")
    ok('Vehicle details (date, time, brand, model, notes) always visible',vis_all)
    ok('Date is at the very top, above the plate',pg.evaluate("(()=>{const y=id=>document.getElementById(id).getBoundingClientRect().top;return y('entryDate')<y('plate')})()"))
    ok('details card sits between Vehicle and Services',pg.evaluate("(()=>{const y=id=>document.getElementById(id).getBoundingClientRect().top;return y('plate')<y('brand')&&y('timeInput')<y('row_exterior_wash')})()"))
    ok('brand and model share a row',pg.evaluate("Math.abs(document.getElementById('brand').getBoundingClientRect().top-document.getElementById('model').getBoundingClientRect().top)<4"))
    ok('date and time fit inside the screen',pg.evaluate("['entryDate','timeInput'].every(i=>{const r=document.getElementById(i).getBoundingClientRect();return r.left>=0&&r.right<=390})"))
    hh=pg.evaluate("document.querySelector('.tabs').getBoundingClientRect().bottom")
    ok('header+tabs end above 190px (was ~190+ x2)',hh<190,hh)
    top=pg.evaluate("document.getElementById('row_exterior_wash').getBoundingClientRect().top")
    ok('first service starts above 900px (details are back above it)',top<900,top)
    ok('Save button position',True,pg.evaluate("Math.round(document.getElementById('saveBtn').getBoundingClientRect().top)"))
    pg.screenshot(path=SHOTS+'/new_entry_after.png')
    ok('three header buttons still present',pg.evaluate("['layoutToggleBtn','sunModeBtn','lockBtn'].every(i=>document.getElementById(i))"))
    pg.evaluate("toggleLayoutMode()"); ok('tablet toggle works',pg.evaluate("document.body.classList.contains('tablet-mode')") and 'Phone' in pg.evaluate("layoutToggleBtn.textContent"))
    pg.evaluate("toggleLayoutMode()")
    # time auto = at save
    n0=pg.evaluate("historyEntries.length")
    pg.fill('#plate','TT1'); pg.click("#vehicleTypeChips button[data-type='Car']"); pg.fill('#svc_exterior_wash','1600')
    pg.evaluate("document.getElementById('timeInput').value='06:00'")  # stale, no input event
    pg.evaluate('handleSave()'); pg.wait_for_timeout(50)
    t=pg.evaluate("historyEntries.find(e=>e.plate==='TT1').time")
    now=datetime.datetime.now()
    ok('stale time replaced by save moment',pg.evaluate("historyEntries.length")==n0+1 and t!='6:00am',t)
    # typed time kept
    pg.fill('#plate','TT2'); pg.click("#vehicleTypeChips button[data-type='Bus']"); pg.fill('#svc_exterior_wash','1000')
    pg.fill('#timeInput','09:15'); pg.evaluate('handleSave()'); pg.wait_for_timeout(50)
    ok('hand-typed time kept',pg.evaluate("historyEntries.find(e=>e.plate==='TT2').time")=='9:15am')
    ok('time reset for next car',pg.evaluate("timeEdited")==False)
    # brand/model hidden fields still saved + summary
    pg.fill('#plate','TT3'); pg.click("#vehicleTypeChips button[data-type='Van']"); pg.select_option('#brand','Toyota'); pg.select_option('#model','Hiace'); pg.fill('#entryNotes','nice'); pg.fill('#svc_exterior_wash','1600')
    pg.evaluate('handleSave()'); pg.wait_for_timeout(50)
    e=pg.evaluate("historyEntries.find(e=>e.plate==='TT3')")
    ok('hidden-field values saved',e['brand']=='Toyota' and e['model']=='Hiace' and e['notes']=='nice' and e['vehicle_type']=='Van')
    # autofill from plate updates summary
    pg.fill('#plate','TT3'); pg.evaluate("autofillFromPlate()")
    ok('plate autofill fills brand and model',pg.evaluate("fieldValue('brand')")=='Toyota' and pg.evaluate("fieldValue('model')")=='Hiace')
    pg.evaluate("cancelEditEntry()")
    # edit keeps the saved time
    pg.evaluate("editEntry(historyEntries.find(e=>e.plate==='TT3').id)")
    ok('edit keeps time and shows saved brand/model/notes',pg.evaluate("timeEdited") and pg.evaluate("fieldValue('brand')")=='Toyota' and pg.evaluate("entryNotes.value")=='nice')
    pg.evaluate("cancelEditEntry()")
    # backdated sale: Today button appears
    d=(datetime.date.today()-datetime.timedelta(days=2)).isoformat()
    pg.evaluate(f"document.getElementById('entryDate').value='{d}';updateEntryDateTodayBtn()")
    ok('Today button appears for an earlier date',pg.evaluate("getComputedStyle(entryDateTodayBtn).display")!='none')
    pg.fill('#plate','TT4'); pg.click("#vehicleTypeChips button[data-type='Car']"); pg.fill('#svc_exterior_wash','800'); pg.evaluate('handleSave()'); pg.wait_for_timeout(50)
    ok('backdated sale saved on that date',pg.evaluate("historyEntries.find(e=>e.plate==='TT4').date")==d)
    # future date is refused
    fut=(datetime.date.today()+datetime.timedelta(days=1)).isoformat()
    pg.evaluate(f"document.getElementById('entryDate').value='{fut}'")
    pg.fill('#plate','TT5'); pg.click("#vehicleTypeChips button[data-type='Car']"); pg.fill('#svc_exterior_wash','800'); pg.evaluate('handleSave()'); pg.wait_for_timeout(50)
    ok('future date refused with message','future' in pg.evaluate("alertBox.textContent") and pg.evaluate("!historyEntries.some(e=>e.plate==='TT5')"))
    # tablet-mode screenshot sanity & other tabs unaffected
    for t_ in ['attendance','expenses','revenue','sync']:
        pg.evaluate(f"switchView('{t_}')"); pg.wait_for_timeout(150)
    ok('no page errors',errs==[],errs)
    b.close()
print('ALL PASS' if all(res) else 'SOME FAIL')

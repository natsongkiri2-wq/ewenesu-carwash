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
    ctx.add_init_script("""(()=>{const d=%s;try{if(!localStorage.getItem('ewenesu_staff')){for(const k in d)localStorage.setItem(k,d[k]);}sessionStorage.setItem('lk_unlocked','1');localStorage.setItem('ewenesu_last_backup_at',new Date().toISOString());}catch(e){}})()"""%json.dumps(data))
    ctx.route('**/*',lambda r: (r.fulfill(path=[v for k,v in LIB.items() if r.request.url.endswith(k)][0],content_type='application/javascript') if any(r.request.url.endswith(k) for k in LIB) else (r.continue_() if r.request.url.startswith('file:') else r.abort())))
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e: errs.append(str(e))); pg.on('dialog',lambda d:d.accept())
    pg.goto(base); pg.wait_for_timeout(1500)
    ok('boot clean',errs==[],errs)
    # layout
    heads=pg.evaluate("[...document.querySelectorAll('#servicesContainer .svc-group')].map(e=>e.textContent)")
    ok('two groups: Wash and Add-ons',heads==['Wash (one per car)','Add-ons'],heads)
    labels=pg.evaluate("[...document.querySelectorAll('#servicesContainer .svc-row:not(.hidden) .svc-label')].map(e=>e.textContent)")
    ok('visible rows in order',labels==['Wash','Vacuum','Wheel Polish','Interior Polish'],labels)
    ok('old services hidden on a new entry',pg.evaluate("['full_wash','interior_clean','tire_clean'].every(k=>document.getElementById('row_'+k).classList.contains('hidden'))"))
    # presets by vehicle type
    chips=lambda: pg.evaluate("[...document.querySelectorAll('#row_exterior_wash .preset-chip[data-price]')].map(c=>Number(c.dataset.price))")
    ok('no type: 500/800/1000',chips()==[500,800,1000],chips())
    for t,exp in [('Car',[500,700,800]),('Van',[1000]),('SUV',[1000]),('Pickup/Truck',[1000]),('Bus',[1000]),('Motorbike',[200,500]),('Other',[500,800,1000])]:
        pg.click(f"#vehicleTypeChips button[data-type='{t}']")
        ok(f'{t} presets {exp}',chips()==exp,chips())
    # tapping a type again un-selects it -> back to default
    pg.click("#vehicleTypeChips button[data-type='Other']")
    # chip fills amount, survives a type change
    pg.click("#vehicleTypeChips button[data-type='Car']")
    pg.click("#row_exterior_wash .preset-chip[data-price='700']")
    ok('chip fills the wash amount',pg.evaluate("document.getElementById('svc_exterior_wash').value")=='700')
    ok('selected chip highlighted',pg.evaluate("document.querySelector('#row_exterior_wash .preset-chip.selected').dataset.price")=='700')
    pg.click("#vehicleTypeChips button[data-type='Van']")
    ok('amount kept when type changes',pg.evaluate("document.getElementById('svc_exterior_wash').value")=='700')
    ok('no price chip highlighted if amount not a preset (Other is)',pg.evaluate("document.querySelectorAll('#row_exterior_wash .preset-chip[data-price].selected').length")==0 and pg.evaluate("document.querySelector('#row_exterior_wash .custom-chip').classList.contains('selected')"))
    pg.click("#vehicleTypeChips button[data-type='Car']")
    ok('highlight returns for Car 700',pg.evaluate("document.querySelectorAll('#row_exterior_wash .preset-chip.selected').length")==1)
    # any amount on every wash and add-on
    for k in ['exterior_wash','vaccume','wheel_polish','interior_polish']:
        pg.click(f'#row_{k} .custom-chip')
        ok(f'Other chip focuses the amount box ({k})',pg.evaluate(f"document.activeElement.id==='svc_{k}'"))
        pg.fill(f'#svc_{k}','650'); 
        ok(f'any amount accepted ({k})',pg.evaluate(f"getTotal()")>=650 and pg.evaluate(f"document.getElementById('row_{k}').classList.contains('active')") and pg.evaluate(f"document.querySelector('#row_{k} .custom-chip').classList.contains('selected')"))
        pg.fill(f'#svc_{k}','')
    pg.click("#row_exterior_wash .preset-chip[data-price='700']")
    # add-on presets (as set by Frank)
    ap=lambda k: pg.evaluate(f"[...document.querySelectorAll('#row_{k} .preset-chip[data-price]')].map(c=>Number(c.dataset.price))")
    ok('Vacuum 300/500',ap('vaccume')==[300,500],ap('vaccume'))
    ok('Interior Polish 500/800/1200',ap('interior_polish')==[500,800,1200],ap('interior_polish'))
    ok('Wheel Polish unchanged 300/600/900',ap('wheel_polish')==[300,600,900],ap('wheel_polish'))
    # save a sale: wash + add-ons
    pg.fill('#plate','WA1'); pg.click("#row_vaccume .preset-chip[data-price='300']"); pg.click("#row_wheel_polish .preset-chip[data-price='600']")
    ok('total = wash + add-ons',pg.evaluate("getTotal()")==1600,pg.evaluate("getTotal()"))
    pg.fill('#paid','1600'); pg.evaluate('handleSave()'); pg.wait_for_timeout(80)
    e=pg.evaluate("historyEntries.find(e=>e.plate==='WA1')")
    ok('saved with wash and add-ons',e and e['exterior_wash']==700 and e['vaccume']==300 and e['wheel_polish']==600 and e['total_services']==1600 and e['vehicle_type']=='Car',e)
    ok('form reset: presets back to default',chips()==[500,800,1000] and pg.evaluate("getTotal()")==0)
    day=pg.evaluate("revenueLog[todayStr()].services")
    ok('revenue log counts new services',day.get('exterior_wash',0)>=700 and day.get('vaccume',0)>=300)
    # autofill for known plate sets presets
    pg.fill('#plate','WA1'); pg.evaluate("autofillFromPlate()")
    ok('known plate (Car) shows Car presets',chips()==[500,700,800],chips())
    pg.evaluate("resetForm()")
    # old sale that used a retired service
    old=pg.evaluate("""()=>{const e={date:todayStr(),plate:'OLD9',vehicle_type:'Car',brand:'',model:'',time:'9:00am',notes:'',total_services:1600,paid:1600,id:Date.now()+7,full_wash:1600};
      entries.push(e);historyEntries.push(e);persist('ewenesu_entries',JSON.stringify(entries));persist('ewenesu_history_entries',JSON.stringify(historyEntries));return e.id}""")
    pg.evaluate("switchView('revenue')"); pg.wait_for_timeout(200)
    pg.evaluate("renderEntryList()")
    txt=pg.evaluate("document.getElementById('entryList').textContent")
    ok('old sale still listed with its old 🚿 tag','🚿 VT 1,600' in txt)
    ok('old service keeps a readable name for reports',pg.evaluate("SERVICES.find(s=>s.key==='full_wash').label")=='Full Wash & Interior Clean (old)')
    pg.evaluate(f"editEntry({old})"); pg.wait_for_timeout(100)
    ok('editing shows the retired row with its amount',pg.evaluate("!document.getElementById('row_full_wash').classList.contains('hidden')") and pg.evaluate("document.getElementById('svc_full_wash').value")=='1600')
    ok('total still 1600 while editing',pg.evaluate("getTotal()")==1600)
    pg.evaluate('handleSave()'); pg.wait_for_timeout(80)
    e=pg.evaluate(f"historyEntries.find(x=>x.id=={old})")
    ok('old sale saved unchanged',e['full_wash']==1600 and e['total_services']==1600,e)
    ok('retired row hidden again after save',pg.evaluate("document.getElementById('row_full_wash').classList.contains('hidden')"))
    # an old sale that used the retired Tire Clean add-on still opens and keeps its amount
    tid=pg.evaluate("""()=>{const e={date:todayStr(),plate:'OLD8',vehicle_type:'Car',brand:'',model:'',time:'9:30am',notes:'',total_services:900,paid:900,id:Date.now()+9,exterior_wash:700,tire_clean:200};
      entries.push(e);historyEntries.push(e);persist('ewenesu_entries',JSON.stringify(entries));persist('ewenesu_history_entries',JSON.stringify(historyEntries));return e.id}""")
    pg.evaluate(f"editEntry({tid})"); pg.wait_for_timeout(100)
    ok('old Tire Clean amount shown while editing',pg.evaluate("!document.getElementById('row_tire_clean').classList.contains('hidden')") and pg.evaluate("document.getElementById('svc_tire_clean').value")=='200' and pg.evaluate("getTotal()")==900)
    pg.evaluate('handleSave()'); pg.wait_for_timeout(80)
    ok('old Tire Clean sale saved unchanged',pg.evaluate(f"historyEntries.find(x=>x.id=={tid}).tire_clean")==200)
    # reports still add up with old + new services
    t=pg.evaluate("computeRangeTotals('2000-01-01','2100-01-01')")
    allsum=pg.evaluate("historyEntries.reduce((a,e)=>a+(Number(e.total_services)||0),0)")
    ok('report sales total = sum of every sale',t['sales']==allsum,(t['sales'],allsum))
    ok('no page errors',errs==[],errs)
    pg.evaluate("switchView('form')"); pg.wait_for_timeout(200)
    pg.click("#vehicleTypeChips button[data-type='Car']"); pg.evaluate("window.scrollTo(0,600)"); pg.wait_for_timeout(200)
    pg.screenshot(path=SHOTS+'/services_after.png')
    b.close()
print('ALL PASS' if all(res) else 'SOME FAIL')

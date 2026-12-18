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
    cls=lambda sel: pg.evaluate(f"document.querySelector('{sel}').classList.contains('known')")
    note=lambda: pg.evaluate("document.getElementById('knownVehicleNote').classList.contains('hidden')?'':document.getElementById('knownVehicleNote').textContent")
    # a known vehicle: sell once with full details
    pg.fill('#plate','4321'); pg.click("#vehicleTypeChips button[data-type='Van']"); pg.select_option('#brand','Toyota'); pg.select_option('#model','Hiace'); pg.fill('#svc_exterior_wash','1000'); pg.fill('#paid','1000')
    pg.evaluate('handleSave()'); pg.wait_for_timeout(80)
    ok('after save: nothing highlighted',not cls('#plate') and note()=='')
    # type the plate: details appear and are highlighted, without leaving the field
    pg.click('#plate'); pg.keyboard.type('4321',delay=20)
    ok('known plate: plate highlighted',cls('#plate'))
    ok('known plate: vehicle type chip highlighted and selected',pg.evaluate("document.getElementById('vehicleTypeChips').classList.contains('known')") and pg.evaluate("document.querySelector('#vehicleTypeChips .type-chip.selected').dataset.type")=='Van')
    ok('known plate: brand and model filled and highlighted',cls('#brand') and cls('#model') and pg.evaluate("fieldValue('brand')")=='Toyota' and pg.evaluate("fieldValue('model')")=='Hiace')
    n=note(); ok('note says already in the system with details',n.startswith('✓ Already in the system: Van · Toyota · Hiace') and '1 past wash' in n,n)
    pg.screenshot(path=SHOTS+'/known_vehicle.png')
    ok('wash prices follow the known type (Van 1000)',pg.evaluate("[...document.querySelectorAll('#row_exterior_wash .preset-chip[data-price]')].map(c=>Number(c.dataset.price))")==[1000])
    # a hand change drops just that highlight
    pg.click("#vehicleTypeChips button[data-type='Car']")
    ok('changing type by hand removes only its highlight',not pg.evaluate("document.getElementById('vehicleTypeChips').classList.contains('known')") and cls('#brand') and cls('#plate'))
    # keep typing so the plate no longer matches: untouched auto fields are cleared, hand-changed ones stay
    pg.click('#plate'); pg.keyboard.press('End'); pg.keyboard.type('9',delay=20)
    ok('plate stops matching: highlight and note gone',not cls('#plate') and not cls('#brand') and note()=='')
    ok('plate stops matching: auto brand/model cleared, hand-chosen type kept',pg.evaluate("fieldValue('brand')")=='' and pg.evaluate("fieldValue('model')")=='' and pg.evaluate("fieldValue('vehicleType')")=='Car')
    # prefix of a known plate while typing a longer one
    pg.evaluate("resetForm()")
    pg.evaluate("vehicleProfiles['43']={vehicle_type:'Bus',brand:'Isuzu',model:''}")
    pg.click('#plate'); pg.keyboard.type('43',delay=20)
    ok('short known plate matches',cls('#plate') and pg.evaluate("fieldValue('vehicleType')")=='Bus')
    pg.keyboard.type('21',delay=20)
    ok('typing on to another known plate switches the details',pg.evaluate("fieldValue('vehicleType')")=='Van' and pg.evaluate("fieldValue('brand')")=='Toyota' and cls('#plate'))
    # reset clears
    pg.evaluate("resetForm()")
    ok('reset clears highlights and note',not cls('#plate') and not cls('#brand') and note()=='' and not pg.evaluate("document.getElementById('vehicleTypeChips').classList.contains('known')"))
    # unknown plate never highlights
    pg.fill('#plate','77777'); pg.evaluate("document.getElementById('plate').dispatchEvent(new Event('input',{bubbles:true}))")
    ok('unknown plate: no highlight',not cls('#plate') and note()=='')
    # blur path (old behaviour) also highlights
    pg.fill('#plate','4321'); pg.evaluate("autofillFromPlate()")
    ok('blur autofill highlights too',cls('#plate') and note().startswith('✓ Already'))
    # editing a sale: no highlight, values are the sale's own
    pg.evaluate("resetForm()")
    eid=pg.evaluate("historyEntries.find(e=>e.plate==='4321').id")
    pg.evaluate(f"editEntry({eid})")
    ok('editing: no highlight',not cls('#plate') and note()=='')
    pg.evaluate("document.getElementById('plate').dispatchEvent(new Event('input',{bubbles:true}))")
    ok('editing: typing does not overwrite the sale or highlight',not cls('#plate'))
    pg.evaluate("cancelEditEntry()")
    ok('no page errors',errs==[],errs)
    b.close()
print('ALL PASS' if all(res) else 'SOME FAIL')

import os,sys,json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import seed, CHROME, SHOTS
data, LIB, base = seed(120)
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
    FROM,TO='2000-01-01','2100-01-01'
    t=pg.evaluate(f"computeRangeTotals('{FROM}','{TO}')")
    ok('seed: everything paid, nothing unpaid',t['unpaid']==0 and t['received']==t['sales'],t)
    # make two sales not fully paid: one unpaid, one short by 300
    pg.evaluate("historyEntries[0].paid=0;historyEntries[1].paid=historyEntries[1].total_services-300")
    expected=pg.evaluate("historyEntries[0].total_services+300")
    t=pg.evaluate(f"computeRangeTotals('{FROM}','{TO}')")
    ok('unpaid = unpaid sale + shortfall',t['unpaid']==expected,(t['unpaid'],expected))
    ok('received + unpaid = sales',t['received']+t['unpaid']==t['sales'])
    ok('Total Cash maths unchanged (net + expenses - utilities)',t['totalCash']==t['net']+t['exp']-t['utilities'])
    pg.evaluate("switchView('revenue')"); pg.wait_for_timeout(300)
    pg.evaluate(f"document.getElementById('rangeFrom').value='{FROM}';document.getElementById('rangeTo').value='{TO}';renderRangeStats()")
    boxes=pg.evaluate("[rangeSales,rangeReceived,rangeUnpaid,rangeTotalCash].map(e=>e.textContent)")
    ok('boxes show the numbers',boxes[2]=='VT '+format(expected,','),boxes)
    ok('Total Cash label explains it counts unpaid sales','even if not paid yet' in pg.evaluate("rangeTotalCash.parentElement.textContent"))
    pg.evaluate("switchView('sync')"); pg.wait_for_timeout(300)   # the range boxes live on the Reports tab
    for mode in ('phone','tablet'):
        if mode=='tablet': pg.evaluate("toggleLayoutMode()")
        r=pg.evaluate("(()=>{const g=e=>document.getElementById(e).parentElement.getBoundingClientRect();const a=g('rangeReceived'),b=g('rangeUnpaid'),t=g('rangeTotalCash');return {l:a.left-t.left,r:t.right-b.right,wa:a.width,wb:b.width}})()")
        ok(f'{mode}: two boxes share the full row evenly',r['wa']>100 and abs(r['l'])<2 and abs(r['r'])<2 and abs(r['wa']-r['wb'])<2,r)
    ok('no page errors',errs==[],errs)
    b.close()
print('ALL PASS' if all(res) else 'SOME FAIL')

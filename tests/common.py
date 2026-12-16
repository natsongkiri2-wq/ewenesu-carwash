"""Shared helpers for the Ewenesu Car Wash tests.

The tests open index.html in a real Chrome (via Playwright), load a made-up
but realistic set of data (no real customer data), and check the app's
behaviour. See README.md in this folder for how to run them.
"""
import json, os, random, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
SHOTS = os.path.join(HERE, 'shots')
os.makedirs(SHOTS, exist_ok=True)
NM = os.path.join(HERE, 'node_modules')
# The report libraries are normally loaded from a CDN; tests serve them from
# node_modules instead so they run offline.
LIB = {
    'xlsx.full.min.js': os.path.join(NM, 'xlsx/dist/xlsx.full.min.js'),
    'jspdf.umd.min.js': os.path.join(NM, 'jspdf/dist/jspdf.umd.min.js'),
    'jspdf.plugin.autotable.min.js': os.path.join(NM, 'jspdf-autotable/dist/jspdf.plugin.autotable.min.js'),
}
BASE = 'file://' + os.path.join(REPO, 'index.html')


def seed(days, today=None):
    """Made-up data for `days` days up to `today`. Returns (data, LIB, BASE)."""
    random.seed(7)
    today = today or datetime.date(2026, 12, 16)
    staff = ['Joe', 'Mere', 'Tom', 'Alice']
    types = ['Car', 'Bus', 'Truck', 'Van']
    plates = [f"{random.randint(100, 9999)}" for _ in range(575)]
    svc = {'full_wash': [1000, 1600], 'exterior_wash': [800, 1000], 'vaccume': [500], 'tire_clean': [300]}
    entries = []; hist = []; exps = []; att = {}; rev = {}
    eid = 1700000000000
    for d in range(days, -1, -1):
        day = today - datetime.timedelta(days=d)
        if day.weekday() == 6:
            continue
        ds = day.isoformat()
        n = random.randint(15, 30)
        rv = {'total': 0, 'paid': 0, 'count': 0, 'services': {}, 'vehicleTypes': {}}
        for _ in range(n):
            eid += 1
            k = random.choice(list(svc)); amt = random.choice(svc[k])
            e = {'date': ds, 'plate': random.choice(plates), 'vehicle_type': random.choice(types),
                 'brand': 'Toyota', 'model': 'Hilux', 'time': f"{random.randint(7, 16)}:{random.randint(10, 59)} AM",
                 'notes': '', 'total_services': amt, 'paid': amt, 'id': eid, k: amt}
            hist.append(e)
            if d <= 45:
                entries.append(e)
            rv['total'] += amt; rv['paid'] += amt; rv['count'] += 1
            rv['services'][k] = rv['services'].get(k, 0) + amt
            vt = e['vehicle_type']; rv['vehicleTypes'][vt] = rv['vehicleTypes'].get(vt, 0) + amt
        rev[ds] = rv
        att[ds] = {s: {'present': True, 'salary': 1500, 'bonus': 0} for s in staff}
        for c, a in [('Lunch', 1500), ('Soap', 850), ('Water', 334), ('Power', 250)]:
            eid += 1
            exps.append({'id': eid, 'date': ds, 'category': c, 'amount': a, 'notes': ''})
    cut = (today - datetime.timedelta(days=45)).isoformat()
    data = {
        'ewenesu_entries': json.dumps(entries), 'ewenesu_history_entries': json.dumps(hist),
        'ewenesu_revenue_log': json.dumps(rev),
        'ewenesu_attendance': json.dumps({k: v for k, v in att.items() if k >= cut}),
        'ewenesu_history_attendance': json.dumps(att),
        'ewenesu_expenses': json.dumps([e for e in exps if e['date'] >= cut]),
        'ewenesu_history_expenses': json.dumps(exps),
        'ewenesu_staff': json.dumps(staff), 'ewenesu_attendant_salaries': json.dumps({s: 1500 for s in staff}),
        'lk_auth': json.dumps({'salt': 'x', 'pin': 'x', 'rec': 'x', 'recSalt': 'y'}),  # fake PIN record so the lock screen is skipped
    }
    return data, LIB, BASE

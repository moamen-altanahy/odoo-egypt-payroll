import json, urllib.request, sys

URL = sys.argv[1] if len(sys.argv) > 1 else 'http://odoo:8069'
DB, USER, PW = 'odoo', 'admin', 'admin'
_id = [0]

def rpc(service, method, args):
    _id[0] += 1
    body = json.dumps({'jsonrpc': '2.0', 'method': 'call',
                       'params': {'service': service, 'method': method, 'args': args},
                       'id': _id[0]}).encode()
    req = urllib.request.Request(URL + '/jsonrpc', data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        out = json.loads(r.read())
    if 'error' in out:
        raise RuntimeError(json.dumps(out['error'])[:600])
    return out.get('result')

def kw(model, method, args, kwargs=None):
    return rpc('object', 'execute_kw', [DB, UID, PW, model, method, args, kwargs or {}])

UID = rpc('common', 'authenticate', [DB, USER, PW, {}])
print('uid', UID)

existing = kw('l10n_eg.payslip', 'search_count', [[]])
if existing:
    print('already seeded: %s payslips' % existing)
    raise SystemExit(0)

company_id = kw('res.company', 'search', [[('id', '=', 1)]])[0]
eg = kw('res.country', 'search', [[('code', '=', 'EG')]])[0]
found = kw('res.currency', 'search', [[('name', '=', 'EGP')]], {'context': {'active_test': False}})
if found:
    egp = found[0]
    kw('res.currency', 'write', [[egp], {'active': True}])
else:
    egp = kw('res.currency', 'create', [{'name': 'EGP', 'symbol': 'E£', 'rounding': 0.01, 'active': True}])
kw('res.company', 'write', [[company_id], {
    'name': 'Nile Textiles Trading (sample data)',
    'country_id': eg,
    'currency_id': egp,
    'l10n_eg_payroll_tax_number': '214-875-336',
    'l10n_eg_payroll_personal_exemption': 20000.0,
}])
print('company set')

chart = kw('res.company', 'read', [[company_id], ['chart_template']])[0]['chart_template']
if not chart:
    rpc('object', 'execute_kw', [DB, UID, PW, 'account.chart.template', 'try_loading', ['eg', company_id, False]])
    print('chart loaded')

expenses = kw('account.account', 'search', [[('account_type', '=', 'expense')]], {'limit': 2})
liabs = kw('account.account', 'search', [[('account_type', '=', 'liability_current')]], {'limit': 3})
journal = kw('account.journal', 'create', [{'name': 'Payroll', 'code': 'PAYR', 'type': 'general'}])
kw('res.company', 'write', [[company_id], {
    'l10n_eg_payroll_expense_account_id': expenses[0],
    'l10n_eg_payroll_insurance_expense_account_id': expenses[1],
    'l10n_eg_payroll_net_payable_account_id': liabs[0],
    'l10n_eg_payroll_tax_payable_account_id': liabs[1],
    'l10n_eg_payroll_insurance_payable_account_id': liabs[2],
    'l10n_eg_payroll_journal_id': journal,
}])
print('accounts set')

depts = {n: kw('hr.department', 'create', [{'name': n}]) for n in ('Sales', 'Finance', 'Operations')}
people = [
    ('Ahmed Mostafa (sample)', '28901150102345', 'Sales Manager', 'Sales', 25000.0, 18000.0),
    ('Mona Selim (sample)', '29506180103456', 'Accountant', 'Finance', 12000.0, 9000.0),
    ('Youssef Abdelrahman (sample)', '29801011234567', 'Warehouse Supervisor', 'Operations', 8500.0, 6000.0),
    ('Nourhan Fathy (sample)', '30003200104567', 'Sales Representative', 'Sales', 6500.0, 5000.0),
    ('Karim El-Sayed (sample)', '29208250105678', 'Finance Director', 'Finance', 45000.0, 30000.0),
]
for name, nid, job, dept, wage, basic in people:
    job_id = kw('hr.job', 'create', [{'name': job}])
    emp = kw('hr.employee', 'create', [{
        'name': name, 'identification_id': nid, 'job_id': job_id,
        'department_id': depts[dept],
    }])
    kw('hr.contract', 'create', [{
        'name': 'CTR/2026/%s' % nid[-4:], 'employee_id': emp, 'wage': wage,
        'l10n_eg_basic_wage': basic, 'date_start': '2026-01-01', 'state': 'open',
    }])
print('people created')

slips = kw('l10n_eg.payslip', 'search', [[('date_from', '=', '2026-12-01')]])
if not slips:
    batch = kw('l10n_eg.payroll.batch', 'create', [{
        'date_from': '2026-12-01', 'date_to': '2026-12-31',
    }])
    kw('l10n_eg.payroll.batch', 'action_generate', [[batch]])
    slips = kw('l10n_eg.payslip', 'search', [[('date_from', '=', '2026-12-01')]])
kw('l10n_eg.payslip', 'action_confirm', [slips])
try:
    kw('l10n_eg.payslip', 'action_create_journal_entry', [slips])
except Exception as e:
    print('journal entry skipped:', str(e)[:120])

kw('res.users', 'write', [[UID], {'password': 'odoo-demo-2026'}])

rows = kw('l10n_eg.payslip', 'search_read', [[], ['name', 'employee_id', 'gross_wage', 'tax_amount', 'net_wage']])
print('payslips:', len(rows))
for r in rows:
    print(' ', r['name'], r['employee_id'][1], r['gross_wage'], r['tax_amount'], r['net_wage'])

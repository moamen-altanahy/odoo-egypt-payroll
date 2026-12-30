from datetime import date

company = env.company
company.write({
    'name': 'Nile Textiles Trading (sample data)',
    'country_id': env.ref('base.eg').id,
    'currency_id': env.ref('base.EGP').id,
    'l10n_eg_payroll_tax_number': '214-875-336',
    'l10n_eg_payroll_personal_exemption': 20000.0,
})

if not company.chart_template:
    env['account.chart.template'].try_loading('eg', company, install_demo=False)

Account = env['account.account']
expenses = Account.search([('company_ids', 'in', company.id), ('account_type', '=', 'expense')], limit=2)
liabs = Account.search([('company_ids', 'in', company.id), ('account_type', '=', 'liability_current')], limit=3)
journal = env['account.journal'].create({'name': 'Payroll', 'code': 'PAYR', 'type': 'general', 'company_id': company.id})
company.write({
    'l10n_eg_payroll_expense_account_id': expenses[0].id,
    'l10n_eg_payroll_insurance_expense_account_id': expenses[1].id,
    'l10n_eg_payroll_net_payable_account_id': liabs[0].id,
    'l10n_eg_payroll_tax_payable_account_id': liabs[1].id,
    'l10n_eg_payroll_insurance_payable_account_id': liabs[2].id,
    'l10n_eg_payroll_journal_id': journal.id,
})

dept_sales = env['hr.department'].create({'name': 'Sales'})
dept_fin = env['hr.department'].create({'name': 'Finance'})
dept_ops = env['hr.department'].create({'name': 'Operations'})

people = [
    ('Ahmed Mostafa (sample)', '28901150102345', 'Sales Manager', dept_sales, 25000.0, 18000.0),
    ('Mona Selim (sample)', '29506180103456', 'Accountant', dept_fin, 12000.0, 9000.0),
    ('Youssef Abdelrahman (sample)', '29801011234567', 'Warehouse Supervisor', dept_ops, 8500.0, 6000.0),
    ('Nourhan Fathy (sample)', '30003200104567', 'Sales Representative', dept_sales, 6500.0, 5000.0),
    ('Karim El-Sayed (sample)', '29208250105678', 'Finance Director', dept_fin, 45000.0, 30000.0),
]
for name, nid, title, dept, wage, basic in people:
    job = env['hr.job'].create({'name': title})
    emp = env['hr.employee'].create({
        'name': name, 'identification_id': nid, 'job_id': job.id,
        'department_id': dept.id, 'company_id': company.id,
    })
    env['hr.contract'].create({
        'name': 'CTR/2026/%s' % nid[-4:], 'employee_id': emp.id, 'wage': wage,
        'l10n_eg_basic_wage': basic, 'date_start': date(2026, 1, 1), 'state': 'open',
        'company_id': company.id,
    })

batch = env['l10n_eg.payroll.batch'].create({
    'date_from': date(2026, 12, 1), 'date_to': date(2026, 12, 31), 'company_id': company.id,
})
batch.action_generate()
slips = env['l10n_eg.payslip'].search([('date_from', '=', date(2026, 12, 1))])
slips.action_confirm()
slips.action_create_journal_entry()

admin = env.ref('base.user_admin')
admin.write({'password': 'odoo-demo-2026'})
env.cr.commit()
print('seeded', len(slips), 'payslips')

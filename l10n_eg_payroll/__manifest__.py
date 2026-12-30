# -*- coding: utf-8 -*-
{
    'name': 'Egypt - Payroll',
    'version': '18.0.1.0.0',
    'summary': 'Egyptian payroll for Odoo Community: salary tax, social insurance, payslips',
    'description': """
Egyptian payroll for Odoo Community
===================================
Odoo Community ships no payroll at all (payroll is an Enterprise feature) and no
Egyptian salary-tax engine. This module adds:

* Salary income tax per Income Tax Law 91/2005, Article 8 as replaced by Law 7/2024,
  including the six-column table with the falling-bracket rule and the EGP 20,000
  personal exemption (Article 13/1).
* Social insurance (NOSI) employee 11% / employer 18.75% with the monthly
  subscription-wage floor and ceiling, kept in a dated rate table so a new
  January decree is a data change, not a code change.
* Monthly payslips with a bilingual (Arabic/English) PDF, a monthly payroll
  register, a balanced salary journal entry and the monthly salary-tax return
  (Form 2) as CSV.
    """,
    'author': 'Moamen Altanahy',
    'website': 'https://github.com/moamen-altanahy/odoo-egypt-payroll',
    'category': 'Human Resources/Payroll',
    'license': 'LGPL-3',
    'depends': ['hr', 'hr_contract', 'account'],
    'data': [
        'security/ir.model.access.csv',
        'data/l10n_eg_insurance_rate_data.xml',
        'data/l10n_eg_payslip_sequence.xml',
        'views/l10n_eg_payslip_views.xml',
        'views/l10n_eg_insurance_rate_views.xml',
        'views/hr_contract_views.xml',
        'views/res_company_views.xml',
        'views/l10n_eg_payroll_batch_views.xml',
        'views/menus.xml',
        'report/payslip_report.xml',
        'report/payslip_templates.xml',
        'report/payroll_register_templates.xml',
    ],
    'installable': True,
    'application': False,
    'auto_install': False,
}

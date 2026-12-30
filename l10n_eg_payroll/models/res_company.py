# -*- coding: utf-8 -*-
from odoo import fields, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    l10n_eg_payroll_tax_number = fields.Char(
        string='Tax Registration Number (Egypt)',
        help='The company tax registration number printed on payslips and on the Form 2 return.',
    )
    l10n_eg_payroll_personal_exemption = fields.Monetary(
        string='Annual Personal Exemption',
        currency_field='currency_id',
        default=20000.0,
        help='Annual personal exemption deducted before the salary tax table is applied '
             '(Income Tax Law 91/2005, Article 13/1, as amended by Law 7/2024).',
    )
    l10n_eg_payroll_journal_id = fields.Many2one(
        'account.journal',
        string='Payroll Journal',
        domain="[('type', '=', 'general')]",
    )
    l10n_eg_payroll_expense_account_id = fields.Many2one(
        'account.account',
        string='Salary Expense Account',
    )
    l10n_eg_payroll_insurance_expense_account_id = fields.Many2one(
        'account.account',
        string='Employer Insurance Expense Account',
    )
    l10n_eg_payroll_net_payable_account_id = fields.Many2one(
        'account.account',
        string='Net Salary Payable Account',
    )
    l10n_eg_payroll_tax_payable_account_id = fields.Many2one(
        'account.account',
        string='Salary Tax Payable Account',
    )
    l10n_eg_payroll_insurance_payable_account_id = fields.Many2one(
        'account.account',
        string='Social Insurance Payable Account',
    )

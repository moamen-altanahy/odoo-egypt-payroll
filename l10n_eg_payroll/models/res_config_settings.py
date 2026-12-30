# -*- coding: utf-8 -*-
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    l10n_eg_payroll_tax_number = fields.Char(
        related='company_id.l10n_eg_payroll_tax_number', readonly=False,
    )
    l10n_eg_payroll_personal_exemption = fields.Monetary(
        related='company_id.l10n_eg_payroll_personal_exemption', readonly=False,
    )
    l10n_eg_payroll_journal_id = fields.Many2one(
        related='company_id.l10n_eg_payroll_journal_id', readonly=False,
    )
    l10n_eg_payroll_expense_account_id = fields.Many2one(
        related='company_id.l10n_eg_payroll_expense_account_id', readonly=False,
    )
    l10n_eg_payroll_insurance_expense_account_id = fields.Many2one(
        related='company_id.l10n_eg_payroll_insurance_expense_account_id', readonly=False,
    )
    l10n_eg_payroll_net_payable_account_id = fields.Many2one(
        related='company_id.l10n_eg_payroll_net_payable_account_id', readonly=False,
    )
    l10n_eg_payroll_tax_payable_account_id = fields.Many2one(
        related='company_id.l10n_eg_payroll_tax_payable_account_id', readonly=False,
    )
    l10n_eg_payroll_insurance_payable_account_id = fields.Many2one(
        related='company_id.l10n_eg_payroll_insurance_payable_account_id', readonly=False,
    )

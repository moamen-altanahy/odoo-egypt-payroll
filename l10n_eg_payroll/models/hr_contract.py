# -*- coding: utf-8 -*-
from odoo import api, fields, models


class HrContract(models.Model):
    _inherit = 'hr.contract'

    l10n_eg_basic_wage = fields.Monetary(
        string='Basic Wage (Egypt)',
        help='The basic part of the gross wage, used for the payslip split and the insurance wage. '
             'Leave empty to treat the whole wage as basic.',
    )
    l10n_eg_allowances = fields.Monetary(
        string='Allowances (Egypt)',
        compute='_compute_l10n_eg_allowances',
        help='Gross wage minus basic wage.',
    )
    l10n_eg_insurance_wage = fields.Monetary(
        string='Insurance Subscription Wage',
        help='Wage registered with the social insurance authority. Leave empty to use the gross wage, '
             'clamped between the NOSI floor and ceiling of the period.',
    )
    l10n_eg_insurance_exempt = fields.Boolean(
        string='Not Subject to Social Insurance',
        help='Tick for employees who are not covered by the Egyptian social insurance scheme.',
    )

    @api.depends('wage', 'l10n_eg_basic_wage')
    def _compute_l10n_eg_allowances(self):
        for contract in self:
            basic = contract.l10n_eg_basic_wage or contract.wage
            contract.l10n_eg_allowances = max(0.0, contract.wage - basic)

    def _l10n_eg_get_basic_wage(self):
        self.ensure_one()
        return self.l10n_eg_basic_wage or self.wage

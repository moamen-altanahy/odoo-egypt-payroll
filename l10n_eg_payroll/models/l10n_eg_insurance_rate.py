# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError


class L10nEgInsuranceRate(models.Model):
    _name = 'l10n_eg.insurance.rate'
    _description = 'Egyptian Social Insurance Rate (NOSI)'
    _order = 'date_from desc'

    name = fields.Char(required=True)
    date_from = fields.Date(required=True)
    date_to = fields.Date()
    employee_rate = fields.Float(string='Employee Share (%)', default=11.0)
    employer_rate = fields.Float(string='Employer Share (%)', default=18.75)
    min_wage = fields.Monetary(string='Minimum Subscription Wage', currency_field='currency_id')
    max_wage = fields.Monetary(string='Maximum Subscription Wage', currency_field='currency_id')
    currency_id = fields.Many2one(
        'res.currency',
        default=lambda self: self.env.company.currency_id,
        required=True,
    )
    note = fields.Text()
    active = fields.Boolean(default=True)

    _sql_constraints = [
        ('date_from_unique', 'unique(date_from)', 'Only one insurance rate record can start on a given date.'),
        ('rates_positive', 'check(employee_rate >= 0 and employer_rate >= 0)',
         'Insurance rates cannot be negative.'),
        ('wages_ordered', 'check(max_wage >= min_wage)', 'The maximum subscription wage must be above the minimum.'),
    ]

    @api.model
    def _find_rate_for_date(self, date):
        """Return the rate record in force on `date`, or an empty recordset."""
        if not date:
            return self.browse()
        return self.search([
            ('date_from', '<=', date),
            '|', ('date_to', '=', False), ('date_to', '>=', date),
        ], limit=1)

    @api.model
    def _get_rate_for_date(self, date):
        """Return the rate record in force on `date`."""
        if not date:
            raise UserError(self.env._('A payslip needs a period to pick the social insurance rates.'))
        rate = self.search([
            ('date_from', '<=', date),
            '|', ('date_to', '=', False), ('date_to', '>=', date),
        ], limit=1)
        if not rate:
            raise UserError(self.env._(
                'No social insurance rates are defined for %(date)s. '
                'Add the NOSI rate record for that period before computing payslips '
                '(Social Insurance > Configuration > Insurance Rates).',
                date=date,
            ))
        return rate

    def _subscription_wage(self, wage):
        """Clamp a wage into the monthly subscription-wage floor and ceiling."""
        self.ensure_one()
        wage = max(0.0, float(wage))
        if self.max_wage and wage > self.max_wage:
            wage = self.max_wage
        if self.min_wage and wage < self.min_wage:
            wage = self.min_wage
        return wage

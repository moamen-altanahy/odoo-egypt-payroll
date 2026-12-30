# -*- coding: utf-8 -*-
import calendar
from datetime import date

from odoo import api, fields, models
from odoo.exceptions import UserError


class L10nEgPayrollBatch(models.TransientModel):
    _name = 'l10n_eg.payroll.batch'
    _description = 'Generate Egyptian Payslips for a Period'

    date_from = fields.Date(required=True)
    date_to = fields.Date(required=True)
    department_id = fields.Many2one('hr.department', string='Department')
    company_id = fields.Many2one('res.company', default=lambda self: self.env.company, required=True)

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        today = fields.Date.context_today(self)
        res.setdefault('date_from', today.replace(day=1))
        res.setdefault('date_to', today.replace(day=calendar.monthrange(today.year, today.month)[1]))
        return res

    def action_generate(self):
        self.ensure_one()
        if self.date_to < self.date_from:
            raise UserError(self.env._('The period end must be after the period start.'))
        domain = [
            ('company_id', '=', self.company_id.id),
            ('contract_id.state', '=', 'open'),
            ('contract_id.date_start', '<=', self.date_to),
        ]
        if self.department_id:
            domain.append(('department_id', '=', self.department_id.id))
        employees = self.env['hr.employee'].search(domain)
        created = self.env['l10n_eg.payslip']
        skipped = self.env['hr.employee']
        for employee in employees:
            existing = self.env['l10n_eg.payslip'].search_count([
                ('employee_id', '=', employee.id),
                ('date_from', '=', self.date_from),
                ('date_to', '=', self.date_to),
            ])
            if existing:
                skipped |= employee
                continue
            created |= self.env['l10n_eg.payslip'].create({
                'employee_id': employee.id,
                'contract_id': employee.contract_id.id,
                'date_from': self.date_from,
                'date_to': self.date_to,
                'company_id': self.company_id.id,
            })
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._('Payslips %(start)s - %(end)s', start=self.date_from, end=self.date_to),
            'res_model': 'l10n_eg.payslip',
            'view_mode': 'list,form',
            'domain': [('id', 'in', created.ids)],
            'context': {'default_date_from': self.date_from, 'default_date_to': self.date_to},
            'target': 'current',
        }

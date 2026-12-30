# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError

from .egypt_tax import TAX_LAW_REFERENCE, compute_annual_tax


class L10nEgPayslip(models.Model):
    _name = 'l10n_eg.payslip'
    _description = 'Egyptian Payslip'
    _inherit = ['mail.thread']
    _order = 'date_from desc, id desc'
    _check_company_auto = True

    name = fields.Char(default='/', copy=False, readonly=True, index=True)
    employee_id = fields.Many2one(
        'hr.employee', string='Employee', required=True, index=True, check_company=True,
        default=lambda self: self.env.context.get('default_employee_id'),
    )
    contract_id = fields.Many2one('hr.contract', string='Contract', check_company=True)
    department_id = fields.Many2one(related='employee_id.department_id', store=True, readonly=True)
    job_id = fields.Many2one(related='employee_id.job_id', store=True, readonly=True)
    company_id = fields.Many2one(
        'res.company', required=True, default=lambda self: self.env.company, index=True,
    )
    currency_id = fields.Many2one(related='company_id.currency_id', readonly=True)
    date_from = fields.Date(string='Period Start', required=True)
    date_to = fields.Date(string='Period End', required=True)
    period_label = fields.Char(compute='_compute_period_label')
    state = fields.Selection(
        [('draft', 'Draft'), ('confirmed', 'Confirmed'), ('paid', 'Paid')],
        default='draft', required=True, copy=False, tracking=True,
    )

    basic_wage = fields.Monetary(compute='_compute_amounts', store=True)
    allowances = fields.Monetary(compute='_compute_amounts', store=True)
    gross_wage = fields.Monetary(compute='_compute_amounts', store=True)

    insurance_rate_id = fields.Many2one('l10n_eg.insurance.rate', compute='_compute_amounts', store=True)
    insurance_missing = fields.Boolean(compute='_compute_amounts', store=True)
    subscription_wage = fields.Monetary(compute='_compute_amounts', store=True)
    employee_insurance = fields.Monetary(compute='_compute_amounts', store=True, tracking=True)
    employer_insurance = fields.Monetary(compute='_compute_amounts', store=True)

    personal_exemption = fields.Monetary(compute='_compute_amounts', store=True)
    annual_taxable_income = fields.Monetary(compute='_compute_amounts', store=True)
    annual_tax = fields.Monetary(compute='_compute_amounts', store=True)
    tax_amount = fields.Monetary(string='Salary Tax', compute='_compute_amounts', store=True, tracking=True)
    tax_breakdown = fields.Json(compute='_compute_amounts', store=True)
    tax_breakdown_text = fields.Text(compute='_compute_tax_breakdown_text', store=True)
    net_wage = fields.Monetary(compute='_compute_amounts', store=True, tracking=True)
    employer_cost = fields.Monetary(compute='_compute_amounts', store=True)

    move_id = fields.Many2one('account.move', string='Journal Entry', copy=False, readonly=True)
    payment_date = fields.Date(copy=False)

    _sql_constraints = [
        ('period_ordered', 'check(date_to >= date_from)', 'The period end must be after the period start.'),
        ('one_payslip_per_employee_period', 'unique(employee_id, date_from, date_to)',
         'This employee already has a payslip for that period.'),
    ]

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------
    @api.depends('date_from', 'date_to')
    def _compute_period_label(self):
        for slip in self:
            if slip.date_from and slip.date_to:
                slip.period_label = '%s - %s' % (
                    slip.date_from.strftime('%Y-%m'), slip.date_to.strftime('%d %b %Y'),
                )
            else:
                slip.period_label = ''

    @api.depends(
        'employee_id', 'contract_id.wage', 'contract_id.l10n_eg_basic_wage',
        'contract_id.l10n_eg_insurance_wage', 'contract_id.l10n_eg_insurance_exempt',
        'date_from', 'company_id.l10n_eg_payroll_personal_exemption',
    )
    def _compute_amounts(self):
        rate_model = self.env['l10n_eg.insurance.rate']
        for slip in self:
            contract = slip.contract_id or slip.employee_id.contract_id
            gross = contract.wage if contract else 0.0
            basic = contract._l10n_eg_get_basic_wage() if contract else 0.0
            basic = min(basic, gross) if gross else basic

            rate = rate_model._find_rate_for_date(slip.date_from)
            insurance_wage = 0.0
            employee_insurance = 0.0
            employer_insurance = 0.0
            if contract and not contract.l10n_eg_insurance_exempt and rate:
                insurance_wage = rate._subscription_wage(
                    contract.l10n_eg_insurance_wage or gross,
                )
                employee_insurance = round(insurance_wage * rate.employee_rate / 100.0, 2)
                employer_insurance = round(insurance_wage * rate.employer_rate / 100.0, 2)

            exemption = slip.company_id.l10n_eg_payroll_personal_exemption or 0.0
            annual_taxable = max(0.0, gross * 12.0 - employee_insurance * 12.0 - exemption)
            tax_result = compute_annual_tax(annual_taxable)
            tax_monthly = round(tax_result['total'] / 12.0, 2)
            net = round(gross - employee_insurance - tax_monthly, 2)

            slip.update({
                'gross_wage': gross,
                'basic_wage': basic,
                'allowances': round(max(0.0, gross - basic), 2),
                'insurance_rate_id': rate.id if rate else False,
                'insurance_missing': not rate,
                'subscription_wage': insurance_wage,
                'employee_insurance': employee_insurance,
                'employer_insurance': employer_insurance,
                'personal_exemption': exemption,
                'annual_taxable_income': tax_result['taxable_base'],
                'annual_tax': tax_result['total'],
                'tax_amount': tax_monthly,
                'tax_breakdown': tax_result['bands'],
                'net_wage': net,
                'employer_cost': round(gross + employer_insurance, 2),
            })

    @api.depends('tax_breakdown')
    def _compute_tax_breakdown_text(self):
        for slip in self:
            lines = []
            for band in (slip.tax_breakdown or []):
                lines.append('%(from)s - %(to)s @ %(rate)s%%: %(amount)s' % {
                    'from': '{:,.0f}'.format(band['from']),
                    'to': '{:,.0f}'.format(band['to']),
                    'rate': ('%g' % (band['rate'] * 100)),
                    'amount': '{:,.2f}'.format(band['amount']),
                })
            slip.tax_breakdown_text = '\n'.join(lines)

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', '/') == '/':
                vals['name'] = self.env['ir.sequence'].next_by_code('l10n_eg.payslip') or '/'
            if not vals.get('contract_id') and vals.get('employee_id'):
                employee = self.env['hr.employee'].browse(vals['employee_id'])
                if employee.contract_id:
                    vals['contract_id'] = employee.contract_id.id
        return super().create(vals_list)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def action_recompute(self):
        self._compute_amounts()
        return True

    def action_confirm(self):
        for slip in self:
            if slip.insurance_missing:
                raise UserError(self.env._(
                    'No social insurance rates exist for %(period)s. Add the NOSI rate record '
                    'for this period before confirming payslips.',
                    period=slip.period_label or slip.date_from,
                ))
            if slip.gross_wage <= 0:
                raise UserError(self.env._('Payslip %s has no wage to pay.', slip.name))
            slip.state = 'confirmed'
        return True

    def action_pay(self):
        for slip in self:
            if slip.state != 'confirmed':
                raise UserError(self.env._('Only confirmed payslips can be marked as paid.'))
            slip.write({'state': 'paid', 'payment_date': fields.Date.context_today(slip)})
        return True

    def action_reset_to_draft(self):
        for slip in self:
            if slip.move_id and slip.move_id.state == 'posted':
                raise UserError(self.env._(
                    'Reset the journal entry %s to draft before resetting payslip %s.',
                    slip.move_id.name, slip.name,
                ))
            slip.state = 'draft'
        return True

    def _l10n_eg_check_accounting_config(self):
        self.ensure_one()
        company = self.company_id
        missing = []
        for field_name, label in (
            ('l10n_eg_payroll_journal_id', 'Payroll Journal'),
            ('l10n_eg_payroll_expense_account_id', 'Salary Expense Account'),
            ('l10n_eg_payroll_insurance_expense_account_id', 'Employer Insurance Expense Account'),
            ('l10n_eg_payroll_net_payable_account_id', 'Net Salary Payable Account'),
            ('l10n_eg_payroll_tax_payable_account_id', 'Salary Tax Payable Account'),
            ('l10n_eg_payroll_insurance_payable_account_id', 'Social Insurance Payable Account'),
        ):
            if not company[field_name]:
                missing.append(label)
        if missing:
            raise UserError(self.env._(
                'Configure the payroll accounting accounts first (Settings > Companies > '
                'Egypt Payroll). Missing: %s', ', '.join(missing),
            ))
        return True

    def _l10n_eg_prepare_move_vals(self):
        self.ensure_one()
        self._l10n_eg_check_accounting_config()
        company = self.company_id
        employee_label = '%s - %s' % (self.name, self.employee_id.name)
        insurance_total = round(self.employee_insurance + self.employer_insurance, 2)
        lines = [
            (company.l10n_eg_payroll_expense_account_id, self.gross_wage, 0.0, employee_label),
            (company.l10n_eg_payroll_insurance_expense_account_id, self.employer_insurance, 0.0, employee_label),
            (company.l10n_eg_payroll_net_payable_account_id, 0.0, self.net_wage, employee_label),
            (company.l10n_eg_payroll_tax_payable_account_id, 0.0, self.tax_amount, employee_label),
            (company.l10n_eg_payroll_insurance_payable_account_id, 0.0, insurance_total, employee_label),
        ]
        debit = round(sum(line[1] for line in lines), 2)
        credit = round(sum(line[2] for line in lines), 2)
        if abs(debit - credit) > 0.01:
            raise UserError(self.env._(
                'The salary journal entry does not balance (debit %(debit)s / credit %(credit)s).',
                debit=debit, credit=credit,
            ))
        return {
            'move_type': 'entry',
            'journal_id': company.l10n_eg_payroll_journal_id.id,
            'date': self.date_to,
            'ref': employee_label,
            'line_ids': [
                (0, 0, {
                    'name': label,
                    'account_id': account.id,
                    'debit': debit_amount,
                    'credit': credit_amount,
                })
                for account, debit_amount, credit_amount, label in lines
            ],
        }

    def action_create_journal_entry(self):
        for slip in self:
            if slip.state == 'draft':
                raise UserError(self.env._('Confirm payslip %s before posting it.', slip.name))
            if slip.move_id:
                continue
            move = self.env['account.move'].create(slip._l10n_eg_prepare_move_vals())
            move.action_post()
            slip.move_id = move
        return True

    # ------------------------------------------------------------------
    # Monthly salary-tax return (Form 2)
    # ------------------------------------------------------------------
    @api.model
    def _l10n_eg_form2_rows(self, date_from, date_to, company=None):
        company = company or self.env.company
        payslips = self.search([
            ('company_id', '=', company.id),
            ('date_from', '<=', date_to),
            ('date_to', '>=', date_from),
            ('state', 'in', ('confirmed', 'paid')),
        ], order='employee_id')
        rows = []
        for slip in payslips:
            rows.append({
                'employee': slip.employee_id.name or '',
                'national_id': slip.employee_id.identification_id or '',
                'gross_wage': slip.gross_wage,
                'subscription_wage': slip.subscription_wage,
                'employee_insurance': slip.employee_insurance,
                'annual_taxable_income': slip.annual_taxable_income,
                'tax_amount': slip.tax_amount,
                'net_wage': slip.net_wage,
            })
        return rows

    @api.model
    def _l10n_eg_form2_csv(self, date_from, date_to, company=None):
        import csv
        import io

        rows = self._l10n_eg_form2_rows(date_from, date_to, company=company)
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow([
            'Employee', 'National ID', 'Gross wage (EGP)', 'Insurance subscription wage (EGP)',
            'Employee insurance (EGP)', 'Annual taxable income (EGP)', 'Salary tax for the month (EGP)',
            'Net wage (EGP)',
        ])
        for row in rows:
            writer.writerow([
                row['employee'], row['national_id'], '%.2f' % row['gross_wage'],
                '%.2f' % row['subscription_wage'], '%.2f' % row['employee_insurance'],
                '%.2f' % row['annual_taxable_income'], '%.2f' % row['tax_amount'],
                '%.2f' % row['net_wage'],
            ])
        totals = {
            'gross_wage': sum(row['gross_wage'] for row in rows),
            'employee_insurance': sum(row['employee_insurance'] for row in rows),
            'tax_amount': sum(row['tax_amount'] for row in rows),
            'net_wage': sum(row['net_wage'] for row in rows),
        }
        writer.writerow([
            'TOTAL (%d employees)' % len(rows), '', '%.2f' % totals['gross_wage'], '',
            '%.2f' % totals['employee_insurance'], '', '%.2f' % totals['tax_amount'],
            '%.2f' % totals['net_wage'],
        ])
        return buffer.getvalue()

    def action_export_form2(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': '/l10n_eg_payroll/form2.csv?date_from=%s&date_to=%s&company_id=%s' % (
                self.date_from, self.date_to, self.company_id.id,
            ),
            'target': 'self',
        }

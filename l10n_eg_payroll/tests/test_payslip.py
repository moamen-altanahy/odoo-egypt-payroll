# -*- coding: utf-8 -*-
from datetime import date

from odoo import fields
from odoo.exceptions import UserError
from odoo.tests import tagged
from odoo.tests.common import TransactionCase


@tagged('post_install', '-at_install')
class TestEgyptPayslip(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.write({'l10n_eg_payroll_personal_exemption': 20000.0})
        cls.employee = cls.env['hr.employee'].create({
            'name': 'Youssef Abdelrahman',
            'identification_id': '29801011234567',
            'company_id': cls.company.id,
        })
        cls.contract = cls.env['hr.contract'].create({
            'name': 'CTR/2026/001',
            'employee_id': cls.employee.id,
            'wage': 10000.0,
            'l10n_eg_basic_wage': 7000.0,
            'date_start': date(2026, 1, 1),
            'state': 'open',
            'company_id': cls.company.id,
        })

    def _make_payslip(self, **kwargs):
        vals = {
            'employee_id': self.employee.id,
            'contract_id': self.contract.id,
            'date_from': date(2026, 12, 1),
            'date_to': date(2026, 12, 31),
            'company_id': self.company.id,
        }
        vals.update(kwargs)
        return self.env['l10n_eg.payslip'].create(vals)

    # ------------------------------------------------------------------
    # Computation
    # ------------------------------------------------------------------
    def test_payslip_amounts(self):
        slip = self._make_payslip()
        self.assertTrue(slip.name.startswith('PS/'), 'a payslip gets a sequence number')
        self.assertAlmostEqual(slip.gross_wage, 10000.0, places=2)
        self.assertAlmostEqual(slip.basic_wage, 7000.0, places=2)
        self.assertAlmostEqual(slip.allowances, 3000.0, places=2)
        self.assertAlmostEqual(slip.subscription_wage, 10000.0, places=2)
        self.assertAlmostEqual(slip.employee_insurance, 1100.0, places=2)
        self.assertAlmostEqual(slip.employer_insurance, 1875.0, places=2)
        # 120,000 annual gross - 13,200 insurance - 20,000 exemption
        self.assertAlmostEqual(slip.annual_taxable_income, 86800.0, places=2)
        self.assertAlmostEqual(slip.annual_tax, 7110.0, places=2)
        self.assertAlmostEqual(slip.tax_amount, 592.50, places=2)
        self.assertAlmostEqual(slip.net_wage, 8307.50, places=2)
        self.assertAlmostEqual(slip.employer_cost, 11875.0, places=2)
        self.assertEqual(slip.state, 'draft')
        self.assertFalse(slip.insurance_missing)
        self.assertEqual(slip.insurance_rate_id.employee_rate, 11.0)

    def test_insurance_ceiling(self):
        self.contract.wage = 30000.0
        self.contract.l10n_eg_basic_wage = 20000.0
        slip = self._make_payslip()
        self.assertAlmostEqual(slip.subscription_wage, 16700.0, places=2)
        self.assertAlmostEqual(slip.employee_insurance, 1837.0, places=2)
        self.assertAlmostEqual(slip.employer_insurance, 3131.25, places=2)
        # 360,000 - 22,044 insurance - 20,000 exemption = 317,956, rounded down to 317,950
        self.assertAlmostEqual(slip.annual_taxable_income, 317950.0, places=2)
        self.assertAlmostEqual(slip.annual_tax, 56288.75, places=2)
        self.assertAlmostEqual(slip.tax_amount, 4690.73, places=2)
        self.assertAlmostEqual(slip.net_wage, 23472.27, places=2)

    def test_insurance_floor(self):
        self.contract.wage = 2000.0
        self.contract.l10n_eg_basic_wage = 2000.0
        slip = self._make_payslip()
        self.assertAlmostEqual(slip.subscription_wage, 2700.0, places=2)
        self.assertAlmostEqual(slip.employee_insurance, 297.0, places=2)
        self.assertAlmostEqual(slip.net_wage, 1703.0, places=2)

    def test_insurance_exempt_employee(self):
        self.contract.l10n_eg_insurance_exempt = True
        slip = self._make_payslip()
        self.assertAlmostEqual(slip.employee_insurance, 0.0, places=2)
        self.assertAlmostEqual(slip.annual_taxable_income, 100000.0, places=2)
        self.assertAlmostEqual(slip.tax_amount, round(3750.0 + 30000 * 0.2, 2) / 12, places=2)

    def test_subscription_wage_override(self):
        self.contract.l10n_eg_insurance_wage = 8000.0
        slip = self._make_payslip()
        self.assertAlmostEqual(slip.subscription_wage, 8000.0, places=2)
        self.assertAlmostEqual(slip.employee_insurance, 880.0, places=2)

    def test_missing_rates_for_2027(self):
        slip = self._make_payslip(date_from=date(2027, 1, 1), date_to=date(2027, 1, 31))
        self.assertTrue(slip.insurance_missing)
        with self.assertRaises(UserError):
            slip.action_confirm()

    def test_one_payslip_per_period(self):
        self._make_payslip()
        with self.assertRaises(Exception):
            self._make_payslip()

    def test_state_machine(self):
        slip = self._make_payslip()
        slip.action_confirm()
        self.assertEqual(slip.state, 'confirmed')
        slip.action_pay()
        self.assertEqual(slip.state, 'paid')
        self.assertTrue(slip.payment_date)
        slip.action_reset_to_draft()
        self.assertEqual(slip.state, 'draft')

    # ------------------------------------------------------------------
    # Accounting
    # ------------------------------------------------------------------
    def _configure_accounting(self):
        Account = self.env['account.account']
        self.env.company.write({
            'l10n_eg_payroll_expense_account_id': Account.create({
                'name': 'Salaries and wages', 'code': '610010', 'account_type': 'expense',
            }).id,
            'l10n_eg_payroll_insurance_expense_account_id': Account.create({
                'name': 'Employer social insurance', 'code': '610020', 'account_type': 'expense',
            }).id,
            'l10n_eg_payroll_net_payable_account_id': Account.create({
                'name': 'Net salaries payable', 'code': '211010', 'account_type': 'liability_current',
            }).id,
            'l10n_eg_payroll_tax_payable_account_id': Account.create({
                'name': 'Salary tax payable', 'code': '211020', 'account_type': 'liability_current',
            }).id,
            'l10n_eg_payroll_insurance_payable_account_id': Account.create({
                'name': 'Social insurance payable', 'code': '211030', 'account_type': 'liability_current',
            }).id,
            'l10n_eg_payroll_journal_id': self.env['account.journal'].create({
                'name': 'Payroll', 'code': 'PAYR', 'type': 'general',
            }).id,
        })

    def test_journal_entry(self):
        self._configure_accounting()
        slip = self._make_payslip()
        slip.action_confirm()
        slip.action_create_journal_entry()
        move = slip.move_id
        self.assertTrue(move)
        self.assertEqual(move.state, 'posted')
        self.assertAlmostEqual(sum(move.line_ids.mapped('debit')), sum(move.line_ids.mapped('credit')), places=2)
        self.assertAlmostEqual(
            sum(move.line_ids.mapped('debit')), 11875.0, places=2,
            msg='gross 10,000 + employer insurance 1,875',
        )
        self.assertAlmostEqual(
            sum(move.line_ids.filtered(lambda l: l.credit > 0).mapped('credit')), 11875.0, places=2,
        )

    def test_journal_entry_requires_accounts(self):
        slip = self._make_payslip()
        slip.action_confirm()
        with self.assertRaises(UserError):
            slip.action_create_journal_entry()

    # ------------------------------------------------------------------
    # Batch and Form 2
    # ------------------------------------------------------------------
    def test_batch_generation(self):
        other = self.env['hr.employee'].create({'name': 'Mona Selim', 'company_id': self.company.id})
        self.env['hr.contract'].create({
            'name': 'CTR/2026/002', 'employee_id': other.id, 'wage': 15000.0,
            'date_start': date(2026, 1, 1), 'state': 'open', 'company_id': self.company.id,
        })
        wizard = self.env['l10n_eg.payroll.batch'].create({
            'date_from': date(2026, 12, 1),
            'date_to': date(2026, 12, 31),
            'company_id': self.company.id,
        })
        action = wizard.action_generate()
        payslips = self.env['l10n_eg.payslip'].search([('id', 'in', action['domain'][0][2])])
        self.assertEqual(len(payslips), 2)
        self.assertEqual(set(payslips.mapped('employee_id')), {self.employee, other})
        # running it again creates nothing new for the same period
        action = wizard.action_generate()
        self.assertEqual(len(self.env['l10n_eg.payslip'].search([('id', 'in', action['domain'][0][2])])), 0)

    def test_form2_csv(self):
        slip = self._make_payslip()
        slip.action_confirm()
        csv_content = self.env['l10n_eg.payslip']._l10n_eg_form2_csv(
            date(2026, 12, 1), date(2026, 12, 31),
        )
        self.assertIn('National ID', csv_content)
        self.assertIn('29801011234567', csv_content)
        self.assertIn('TOTAL (1 employees)', csv_content)
        self.assertIn('8307.50', csv_content)

    def test_form2_ignores_draft_payslips(self):
        self._make_payslip()
        csv_content = self.env['l10n_eg.payslip']._l10n_eg_form2_csv(
            date(2026, 12, 1), date(2026, 12, 31),
        )
        self.assertIn('TOTAL (0 employees)', csv_content)

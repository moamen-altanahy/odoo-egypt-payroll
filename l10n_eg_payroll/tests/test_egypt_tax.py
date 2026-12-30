# -*- coding: utf-8 -*-
from odoo.tests.common import BaseCase, tagged

from odoo.addons.l10n_eg_payroll.models.egypt_tax import (
    compute_annual_tax,
    round_down_to_ten,
    select_bands,
)


@tagged('post_install', '-at_install')
class TestEgyptTax(BaseCase):
    """The table of Article 8 of the Income Tax Law, as replaced by Law 7/2024.

    Every expected value below is worked out by hand from the law text:
    a column is selected by the annual net income, the column's bands apply to
    the whole income, and the income is rounded down to the nearest EGP 10.
    """

    def assertTax(self, income, expected, expected_base=None):
        result = compute_annual_tax(income)
        self.assertAlmostEqual(
            result['total'], expected, places=2,
            msg='tax on %s should be %s, got %s' % (income, expected, result['total']),
        )
        if expected_base is not None:
            self.assertAlmostEqual(result['taxable_base'], expected_base, places=2)
        return result

    def test_rounding_down_to_ten(self):
        self.assertEqual(round_down_to_ten(0), 0)
        self.assertEqual(round_down_to_ten(9.99), 0)
        self.assertEqual(round_down_to_ten(10), 10)
        self.assertEqual(round_down_to_ten(1234.56), 1230)
        self.assertEqual(round_down_to_ten(86800.0), 86800)

    def test_first_column_bands(self):
        self.assertTax(0, 0)
        self.assertTax(40000, 0)
        self.assertTax(55000, 1500)
        self.assertTax(70000, 3750)
        self.assertTax(200000, 29750)
        self.assertTax(400000, 74750)
        self.assertTax(600000, 124750)

    def test_falling_bracket_rule_over_600k(self):
        # At 600,000 the 0% band still applies; one pound above it the whole
        # first 55,000 is charged at 10% instead of 0%.
        self.assertTax(600000, 124750)
        result = self.assertTax(600010, 128752.50, expected_base=600010)
        self.assertEqual(result['bands'][0]['rate'], 0.10)
        self.assertEqual(result['bands'][0]['to'], 55000)

    def test_second_column_ceiling(self):
        self.assertTax(700000, 153750)
        # 700,010 moves to the third column: the first 70,000 at 15%.
        result = self.assertTax(700010, 156502.50)
        self.assertEqual(result['bands'][0]['rate'], 0.15)

    def test_third_column(self):
        self.assertTax(800000, 181500)
        result = self.assertTax(800010, 185002.50)
        self.assertEqual(result['bands'][0]['rate'], 0.20)
        self.assertEqual(result['bands'][0]['to'], 200000)

    def test_fourth_and_fifth_columns(self):
        self.assertTax(900000, 210000)
        self.assertTax(900010, 215002.50)
        self.assertTax(1200000, 290000)

    def test_top_column(self):
        self.assertTax(1200010, 300002.75)
        self.assertTax(1300000, 327500)
        result = compute_annual_tax(1300000)
        self.assertEqual(result['bands'][-1]['rate'], 0.275)

    def test_band_selection_is_monotonic(self):
        previous = 0.0
        for income in (0, 30000, 60000, 90000, 150000, 250000, 350000, 500000,
                       620000, 690000, 750000, 850000, 950000, 1100000, 1250000, 2000000):
            tax = compute_annual_tax(income)['total']
            self.assertGreaterEqual(tax, previous, 'tax must not fall when income rises')
            previous = tax

    def test_band_detail_totals_match(self):
        for income in (55000, 200000, 600000, 700010, 1250000):
            result = compute_annual_tax(income)
            self.assertAlmostEqual(
                sum(band['amount'] for band in result['bands']), result['total'], places=2,
            )

    def test_select_bands_boundaries(self):
        self.assertEqual(select_bands(600000)[0][0], 40000)
        self.assertEqual(select_bands(600010)[0][0], 55000)
        self.assertEqual(select_bands(700010)[0][0], 70000)
        self.assertEqual(select_bands(800010)[0][0], 200000)
        self.assertEqual(select_bands(900010)[0][0], 400000)
        self.assertEqual(select_bands(1200010)[0][0], 1200000)

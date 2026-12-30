# -*- coding: utf-8 -*-
"""Egyptian salary income tax.

Source of the table below: Income Tax Law 91/2005, Article 8, as replaced by
Article 1 of Law 7/2024 (Official Gazette No. 7 bis (A), 21 February 2024),
applicable to salary tax from 1 March 2024. Article 13/1 grants an annual
personal exemption of EGP 20,000. Law 151/2026 did not change either article.

The table is a six-column table, not a plain progressive scale. The column is
chosen by the taxpayer's total annual net income, and each higher column drops
the lowest band entirely: an income of EGP 610,000 is taxed with a 10% first
band up to 55,000, so the whole 0-40,000 slice is charged at 10% instead of 0%.
Every band of the chosen column is then applied to the whole income.

The law also rounds the annual net income down to the nearest EGP 10 before the
tax is computed ("يتم تقريب مجموع صافي الدخل السنوى عند حساب الضريبة لأقرب عشرة
جنيهات أقل").
"""

import math

TAX_LAW_REFERENCE = (
    'Income Tax Law 91/2005, Art. 8 and Art. 13/1, as amended by Law 7/2024 '
    '(salary tax applies from 1 March 2024)'
)

PERSONAL_EXEMPTION = 20000.0

# (income ceiling of the column, [(upper bound of the band, rate), ...])
TAX_BANDS_BY_COLUMN = (
    (600000.0, (
        (40000.0, 0.0),
        (55000.0, 0.10),
        (70000.0, 0.15),
        (200000.0, 0.20),
        (400000.0, 0.225),
        (math.inf, 0.25),
    )),
    (700000.0, (
        (55000.0, 0.10),
        (70000.0, 0.15),
        (200000.0, 0.20),
        (400000.0, 0.225),
        (math.inf, 0.25),
    )),
    (800000.0, (
        (70000.0, 0.15),
        (200000.0, 0.20),
        (400000.0, 0.225),
        (math.inf, 0.25),
    )),
    (900000.0, (
        (200000.0, 0.20),
        (400000.0, 0.225),
        (math.inf, 0.25),
    )),
    (1200000.0, (
        (400000.0, 0.225),
        (math.inf, 0.25),
    )),
    (math.inf, (
        (1200000.0, 0.25),
        (math.inf, 0.275),
    )),
)


def round_down_to_ten(amount):
    """Round an amount down to the nearest EGP 10, as Article 8 requires."""
    return float(math.floor((amount + 1e-9) / 10.0) * 10.0)


def select_bands(annual_income):
    """Return the band list of the column that applies to this annual income."""
    for ceiling, bands in TAX_BANDS_BY_COLUMN:
        if annual_income <= ceiling:
            return bands
    return TAX_BANDS_BY_COLUMN[-1][1]


def compute_annual_tax(annual_taxable_income):
    """Compute the annual salary tax on an annual taxable income.

    Returns a dict with the rounded taxable base, the total tax and the
    per-band detail used by the payslip and the tests.
    """
    base = round_down_to_ten(max(0.0, float(annual_taxable_income)))
    bands = select_bands(base)
    total = 0.0
    lower = 0.0
    detail = []
    for upper, rate in bands:
        portion = max(0.0, min(base, upper) - lower)
        if portion > 0:
            amount = portion * rate
            total += amount
            detail.append({
                'from': lower,
                'to': min(base, upper),
                'rate': rate,
                'amount': round(amount, 2),
            })
        lower = upper
        if base <= upper:
            break
    return {
        'taxable_base': base,
        'total': round(total, 2),
        'bands': detail,
    }

# Egypt Payroll for Odoo Community (`l10n_eg_payroll`)

Payroll for Egyptian companies running **Odoo 18 Community**. Odoo Community ships no
payroll at all (payroll is an Enterprise feature) and nothing in it computes Egyptian
salary tax or social insurance. This module adds both, on the free edition, with no
paid apps and no external service.

What a company gets:

* **Salary tax that follows the law, not a flat scale.** Income Tax Law 91/2005,
  Article 8, as replaced by **Law 7/2024**, is a six-column table: the column is chosen
  by the employee's annual net income, and each higher column drops the lowest band
  *on the whole income*. Above EGP 600,000 the 0% band disappears and the first
  EGP 55,000 is taxed at 10%. Most payroll sheets get this wrong. The module also
  applies the EGP 20,000 personal exemption (Article 13/1) and the law's rule that the
  annual net income is rounded **down to the nearest EGP 10**.
* **Social insurance from a dated rate table.** Employee 11% / employer 18.75% with the
  monthly subscription-wage floor and ceiling, stored as records with an effective
  date. January's NOSI decree is a new record, not a code change, and the old periods
  keep their own rates.
* **Monthly payslips** with a bilingual Arabic/English PDF, a payroll register, a
  balanced salary journal entry in accounting, and the monthly salary-tax return
  (**Form 2**) as a CSV.

See it running: [recorded walkthrough](media/demo.mp4) (65 seconds, silent), the screenshots below, and the
[case study page](https://moamen-altanahy.github.io/odoo-egypt-payroll/) in English and Arabic.

There is **no hosted demo**. The module installs on any Odoo 18 Community instance with the commands under
[Install](#install), and CI proves it: every push installs the module on a clean database and runs the 27 tests.

| | |
|---|---|
| ![Payslip](media/screenshots/05-payslip-report.png) | ![Payroll register](media/screenshots/06-payroll-register.png) |
| Bilingual payslip with the band-by-band tax computation | Monthly payroll register for five employees |

Verified against the published texts: the law itself
([Law 7/2024, Official Gazette](https://www.eta.gov.eg/sites/default/files/2024-03/law_no.7-2024.pdf))
and the NOSI announcement of 30 November 2025 for the 2026 subscription wage.

## Requirements

| | |
|---|---|
| Odoo | 18.0 Community (no Enterprise module is used) |
| Depends on | `hr`, `hr_contract`, `account` |
| Python | 3.10 or newer, no extra package |
| License | LGPL-3 |

## Install

```bash
# 1. put the module in an addons directory
git clone https://github.com/moamen-altanahy/odoo-egypt-payroll.git
ln -s "$PWD/odoo-egypt-payroll/l10n_eg_payroll" /opt/odoo/addons/l10n_eg_payroll

# 2. install it
odoo-bin --addons-path=/opt/odoo/addons -d your_db -i l10n_eg_payroll --stop-after-init

# 3. restart Odoo, then open Employees > Payroll
```

The module installs on a plain Community database. Nothing else is required.

## Configure once

**Employees > Configuration > Settings > Egyptian Payroll**

* Company tax registration number (printed on the payslip).
* Annual personal exemption, default **20,000 EGP**.
* Payroll journal and the five accounts used by the salary journal entry
  (salary expense, employer insurance expense, net payable, salary tax payable,
  social insurance payable).

**Employees > Payroll > Configuration > Insurance Rates** holds the NOSI rate records.
The module ships the 2026 record: employee 11%, employer 18.75%, subscription wage
between EGP 2,700 and EGP 16,700. A payslip whose period has no rate record is flagged
and cannot be confirmed, so a missing January update is visible instead of silently
computed with last year's numbers.

**On each contract** (Employees > Contracts) set the gross wage and, optionally:

* *Basic Wage (Egypt)* - the basic part, for the payslip split (defaults to the whole wage).
* *Insurance Subscription Wage* - when the wage registered with NOSI differs from the
  contract wage (defaults to the contract wage, clamped to the floor and ceiling).
* *Not Subject to Social Insurance* - for employees outside the scheme.

## Monthly run

1. **Employees > Payroll > Generate Payslips** for the period (one payslip per employee
   with an open contract; employees who already have that period are skipped).
2. Check a payslip: gross, employee insurance, salary tax, net, employer cost, and the
   band-by-band tax computation in the *Tax breakdown* tab.
3. **Confirm**, then **Create Journal Entry** (debit salary expense and employer
   insurance, credit net payable, salary tax payable and insurance payable).
4. Print the **payslip** (Arabic/English) and the **Payroll Register**.
5. **Form 2 (CSV)** downloads the monthly salary-tax return for the period.

## Models and API

The module is meant to be readable and callable from other modules. These are the
stable entry points.

### `l10n_eg.payslip`

| Field | Meaning |
|---|---|
| `employee_id`, `contract_id`, `department_id`, `job_id` | who is paid |
| `date_from`, `date_to` | the period |
| `basic_wage`, `allowances`, `gross_wage` | earnings |
| `subscription_wage`, `employee_insurance`, `employer_insurance` | social insurance |
| `personal_exemption`, `annual_taxable_income`, `annual_tax`, `tax_amount` | salary tax, annual and monthly |
| `tax_breakdown` (JSON), `tax_breakdown_text` | band-by-band detail |
| `net_wage`, `employer_cost` | take-home and total cost |
| `state` | `draft` -> `confirmed` -> `paid` |
| `move_id` | the posted journal entry |

Methods: `action_confirm()`, `action_pay()`, `action_reset_to_draft()`,
`action_recompute()`, `action_create_journal_entry()`, `action_export_form2()`,
and the model-level `_l10n_eg_form2_rows(date_from, date_to, company=None)` /
`_l10n_eg_form2_csv(date_from, date_to, company=None)`.

### `l10n_eg.insurance.rate`

`date_from`, `date_to`, `employee_rate`, `employer_rate`, `min_wage`, `max_wage`.
Helpers: `_find_rate_for_date(date)` (record or empty), `_get_rate_for_date(date)`
(record or a clear `UserError`), `_subscription_wage(wage)` (clamped wage).

### `compute_annual_tax(annual_taxable_income)`

The stable computation entry point, in `models/egypt_tax.py`, a plain Python function
with no Odoo dependency:

```python
from odoo.addons.l10n_eg_payroll.models.egypt_tax import compute_annual_tax

result = compute_annual_tax(86800)
# {'taxable_base': 86800.0,
#  'total': 7110.0,
#  'bands': [{'from': 0, 'to': 40000, 'rate': 0.0, 'amount': 0.0}, ...]}
```

It rounds the income down to the nearest EGP 10, selects the Article 8 column and
applies that column's bands. `select_bands(income)` returns the band list of the
column, `round_down_to_ten(amount)` the law's rounding, and `TAX_LAW_REFERENCE`
the citation to print next to a figure.

## Tests

27 tests, run by Odoo itself on a real database:

```bash
odoo-bin --addons-path=/opt/odoo/addons -d test_db -i l10n_eg_payroll \
  --test-enable --test-tags=/l10n_eg_payroll --stop-after-init
```

They cover the tax table at every column boundary (600k, 700k, 800k, 900k, 1.2M), the
falling-bracket rule, the round-down rule, the insurance floor and ceiling, the
subscription-wage override, a period with no rate record, the payslip state machine,
batch generation and its duplicate guard, the journal entry balance, and the Form 2 CSV.
CI runs the same suite on GitHub Actions against Odoo 18.0 Community and PostgreSQL.

## Limitations, stated plainly

* Tax is withheld monthly on an annualised basis (monthly wage x 12), the method most
  Egyptian SMEs use. Cumulative year-to-date reconciliation is not implemented.
* One full month per payslip. Partial months, overtime, bonuses and end-of-service
  benefits are not modelled.
* The insurance rate table ships with the 2026 record only. A payslip dated outside a
  configured period is blocked on purpose until the new NOSI record is added.
* The module produces the Form 2 data as CSV for filing; it does not submit to the ETA
  portal. ETA e-invoicing itself is already in Odoo Community (`l10n_eg_edi_eta`).

## License

LGPL-3, the same license as Odoo Community.

---

## بالعربي

موديول **رواتب مصر** لنسخة Odoo Community 18. أودو المجتمعية ليس فيها رواتب إطلاقاً
(الرواتب في Enterprise)، ولا شيء فيها يحسب ضريبة كسب العمل أو التأمينات الاجتماعية
المصرية. الموديول يضيف:

* ضريبة كسب العمل طبقاً لقانون 91/2005 مادة 8 كما استُبدلت بالقانون 7/2024، بجدول
  الستة أعمدة وقاعدة سقوط الشرائح الأدنى، مع الإعفاء الشخصي 20,000 جنيه وتقريب صافي
  الدخل لأقرب عشرة جنيهات أقل.
* التأمينات الاجتماعية من جدول نسب بتواريخ سريان: 11% على العامل و18.75% على صاحب
  العمل، وأجر اشتراك بين 2,700 و16,700 جنيه من يناير 2026.
* إفادة راتب شهرية بالعربي والإنجليزي، وكشف رواتب، وقيد محاسبي متوازن، ونموذج 2
  كملف CSV.
* 27 اختباراً تعمل على قاعدة بيانات أودو حقيقية.

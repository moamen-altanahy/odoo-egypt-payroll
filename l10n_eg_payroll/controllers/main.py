# -*- coding: utf-8 -*-
import csv
import io
from datetime import date, datetime

from odoo import fields, http
from odoo.http import request


class L10nEgPayrollController(http.Controller):

    @http.route('/l10n_eg_payroll/form2.csv', type='http', auth='user')
    def form2_csv(self, date_from=None, date_to=None, company_id=None, **kwargs):
        if not request.env.user.has_group('hr.group_hr_user'):
            return request.not_found()
        try:
            start = fields.Date.to_date(date_from) if date_from else date.today().replace(day=1)
            end = fields.Date.to_date(date_to) if date_to else start
        except (ValueError, TypeError):
            start = end = None
        if not start or not end:
            return request.not_found()
        company = request.env.company
        if company_id:
            company = request.env['res.company'].browse(int(company_id))
            if company not in request.env.user.company_ids:
                return request.not_found()
        csv_content = request.env['l10n_eg.payslip']._l10n_eg_form2_csv(start, end, company=company)
        filename = 'form2_%s_%s.csv' % (start.strftime('%Y%m%d'), end.strftime('%Y%m%d'))
        return request.make_response(
            csv_content.encode('utf-8-sig'),
            headers=[
                ('Content-Type', 'text/csv; charset=utf-8'),
                ('Content-Disposition', 'attachment; filename="%s"' % filename),
            ],
        )

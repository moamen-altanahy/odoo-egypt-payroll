#!/bin/bash
# Seed the sample Egyptian company once the database answers.
set -u
DB_ARGS="-d odoo --db_host=db --db_user=odoo --db_password=odoo --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons --no-http"

echo "waiting for the payslip model..."
for i in $(seq 1 60); do
  if echo "print(env['ir.model'].search_count([('model','=','l10n_eg.payslip')]))" | odoo shell $DB_ARGS 2>/dev/null | grep -q '^1$'; then
    echo "model ready"
    break
  fi
  sleep 5
done

if echo "print(env['ir.model'].search_count([('model','=','l10n_eg.payslip')]))" | odoo shell $DB_ARGS 2>/dev/null | grep -q '^1$'; then
  if echo "print(env['l10n_eg.payslip'].search_count([]))" | odoo shell $DB_ARGS 2>/dev/null | grep -q '^0$'; then
    echo "seeding"
    odoo shell $DB_ARGS < /workspace/.devcontainer/seed.py
  else
    echo "already seeded"
  fi
fi

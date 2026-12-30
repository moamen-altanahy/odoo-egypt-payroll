#!/bin/bash
# Boot script for the demo Odoo container: install the module, seed the sample
# Egyptian company once, then serve. Runs inside the official odoo:18.0 image.
set -e
ARGS="--addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons -d odoo --db_host=db --db_user=odoo --db_password=odoo"

# wait for postgres
for i in $(seq 1 60); do
  if python3 -c "import socket,sys; s=socket.socket(); s.settimeout(2); sys.exit(0 if s.connect_ex(('db',5432))==0 else 1)"; then break; fi
  sleep 2
done

if [ ! -f /var/lib/odoo/.seeded ]; then
  echo "installing the module"
  odoo $ARGS --init=l10n_eg_payroll --without-demo=all --stop-after-init
  echo "seeding the sample company"
  odoo shell $ARGS --no-http < /workspace/.devcontainer/seed_orm.py || echo "seeding failed"
  touch /var/lib/odoo/.seeded
fi

exec odoo $ARGS --http-interface=0.0.0.0 --http-port=8069 --workers=0

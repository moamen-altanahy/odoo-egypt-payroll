#!/bin/bash
# Seed the sample Egyptian company through Odoo's own JSON-RPC API, so a
# freshly started codespace comes up with data and nobody has to run anything.
set -u
for i in $(seq 1 90); do
  code=$(curl -s -o /dev/null -w '%{http_code}' http://odoo:8069/web/login || true)
  if [ "$code" = "200" ]; then break; fi
  sleep 5
done
python3 /workspace/.devcontainer/seed_api.py http://odoo:8069 || echo "seeding failed, the demo will start empty"

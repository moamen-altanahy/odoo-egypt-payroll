#!/bin/bash
# Make port 8069 publicly reachable every time the container starts.
# Codespaces stores a port's visibility per session, so a stop/start brings the
# port back private. This flips it back with the codespace's own token.
set -u
for i in $(seq 1 40); do
  code=$(curl -s -o /dev/null -w '%{http_code}' http://localhost:8069/web/login || true)
  if [ "$code" = "200" ] || [ "$code" = "303" ]; then break; fi
  sleep 5
done
resp=$(curl -s -X PATCH \
  -H "Authorization: Bearer ${GITHUB_TOKEN}" \
  -H "Accept: application/vnd.github+json" \
  "https://api.github.com/user/codespaces/${CODESPACE_NAME}/ports/8069" \
  -d '{"visibility":"public"}')
echo "port visibility: $resp"

#!/usr/bin/env bash
# Start the three Project Lighthouse agents (ports 9401-9403) in the background, then seed Setu.
set -euo pipefail
cd "$(dirname "$0")/../.."
set -a; . ./.env; set +a
mkdir -p examples/lighthouse/.logs
for role_port in "deal-analyst:9401" "research-analyst:9402" "compliance-reviewer:9403"; do
  role="${role_port%%:*}"
  port="${role_port##*:}"
  if lsof -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then continue; fi
  (cd server && PYTHONPATH=../examples ROLE="$role" \
     nohup .venv/bin/python -m lighthouse.lighthouse_server >"../examples/lighthouse/.logs/$role.log" 2>&1 &)
done
for port in 9401 9402 9403; do
  for _ in $(seq 1 40); do
    curl -sf "http://127.0.0.1:$port/.well-known/agent-card.json" >/dev/null && break
    sleep 0.5
  done
done
if [ "${1:-}" != "--no-seed" ]; then
  (cd server && PYTHONPATH=../examples \
     SETU_URL="${SETU_URL:-http://127.0.0.1:8000}" \
     .venv/bin/python -m lighthouse.lighthouse_seed)
fi

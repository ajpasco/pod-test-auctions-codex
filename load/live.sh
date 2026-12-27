#!/usr/bin/env bash
# Run only in the worktree's fresh disposable test project with k6 on PATH.
set -euo pipefail
cd "$(dirname "$0")/.."
eval "$(bin/setup env test)"
export PGHOSTADDR=127.0.0.1 PYTHONPATH="$PWD/api"
unset SECONDS_LIVE
scratch=$(mktemp -d)
pids=()
cleanup() {
  local pid
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
  for pid in "${pids[@]}"; do wait "$pid" || true; done
  rm -rf "$scratch"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
for port in "$API_PORT" "$((API_PORT+1))"; do
  api/.venv/bin/uvicorn app.main:app --port "$port" --ws-per-message-deflate false \
    --no-access-log --log-level warning >"$scratch/$port.log" 2>&1 &
  pids+=("$!")
done
for i in 1 2; do
  curl --retry 10 --retry-connrefused --retry-delay 1 -fs \
    "http://127.0.0.1:$((WEB_PORT+i))/version" >/dev/null
done
for pid in "${pids[@]}"; do kill -0 "$pid"; done
export LIVE_FIXTURE="$scratch/accounts"
api/.venv/bin/python api/database_test_support.py app.fixtures.live load >"$LIVE_FIXTURE"
result=0
# Leave CPU headroom for PostgreSQL and both replicas on a shared workstation.
# This only bounds the Go scheduler. k6 still starts all 1,040 VUs.
GOMAXPROCS="${GOMAXPROCS:-4}" API_HOST="$API_HOST,http://127.0.0.1:$((API_PORT+1))" \
  k6 run --address "127.0.0.1:$((API_PORT+2))" --quiet --log-format raw \
    --console-output "$scratch/bids" load/record.js || result=$?
api/.venv/bin/python load/reconcile.py "$LIVE_FIXTURE" "$scratch/bids"
exit "$result"

#!/usr/bin/env bash
# Separate web-only build. Never pass deployment settings to the local apps.
set -euo pipefail
cd "$(dirname "$0")/.."
settings=$(bin/setup env test)
eval "$settings"
origin=$APP_HOST
export APP_ENV=production NEXT_TELEMETRY_DISABLED=1
export SENTRY_ALERT_EMAIL="operator-$(date +%s)@lotline.localhost"
export SUPPORT_EMAIL=support@lotline.localhost
export APP_HOST="https://127.0.0.1:$WEB_PORT" API_HOST="https://127.0.0.1:$API_PORT"
export SENTRY_DSN_WEB="https://synthetic@127.0.0.1:$API_PORT/1"
export R2_PUBLIC_BASE_URL="$API_HOST/images" R2_ACCOUNT_ID=00000000000000000000000000000000
node --experimental-strip-types load/preflight.mjs
temp=$(mktemp -d)
web=
cleanup() {
    if [[ -n ${web:-} ]]; then
        kill "$web" 2>/dev/null || true
        wait "$web" || true
    fi
    rm -rf "$temp"
}
trap cleanup EXIT
trap 'exit 130' INT TERM
git archive "$BUILD_SHA" web | tar -xf - -C "$temp"
npm --prefix "$temp/web" ci --no-audit
npm --prefix "$temp/web" run build
(cd "$temp/web" && exec node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port "$WEB_PORT") &
web=$!
curl --retry 10 --retry-connrefused --retry-delay 1 -fs "$origin/healthz" >/dev/null
kill -0 "$web"
node --experimental-strip-types tests/proofs/payload.mjs "$origin"

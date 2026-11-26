#!/usr/bin/env bash
# Stage 2: check everything needed before launch. Prints one JSON line.
# preflight.sh <name>
set -uo pipefail
NAME="${1:?usage: preflight.sh <name>}"
HERE="$(cd "$(dirname "$0")" && pwd)"

fail() { printf '{"ok":false,"check":"%s","fix":"%s"}\n' "$1" "$2"; exit 1; }

for bin in flagsmith git jq python3; do
  command -v "$bin" >/dev/null || fail "$bin" "install $bin"
done
command -v gh >/dev/null || echo '{"warn":"gh missing; cleanup PR will need it"}' >&2

flagsmith auth status >/dev/null 2>&1 || [ -n "${FLAGSMITH_API_KEY:-}" ] \
  || fail "auth" "run: flagsmith login  (or set FLAGSMITH_API_KEY)"
[ -f flagsmith.json ] || [ -n "${FLAGSMITH_ENVIRONMENT:-}" ] \
  || fail "project" "run: flagsmith init"

FLAG="$(python3 "$HERE/state.py" status "$NAME" | jq -r '.plan.flag // empty')"
[ -n "$FLAG" ] || fail "plan" "run scripts/plan.py first"

ENV="$(flagsmith config --json 2>/dev/null | jq -r '.environment // .environment_name // empty')"
EXISTS="$(flagsmith feature list --json 2>/dev/null | jq --arg f "$FLAG" '[.[] | select(.name==$f)] | length')"

python3 "$HERE/state.py" advance "$NAME" preflight "{\"env\":\"$ENV\",\"flag_exists\":${EXISTS:-0}}" >/dev/null \
  || fail "state" "stage is not preflight; run state.py status"
printf '{"ok":true,"env":"%s","flag":"%s","flag_exists":%s,"prod":%s}\n' \
  "$ENV" "$FLAG" "${EXISTS:-0}" "$([[ "${ENV,,}" == *prod* ]] && echo true || echo false)"

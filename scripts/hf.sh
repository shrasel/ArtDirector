#!/usr/bin/env bash
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export HYPERFRAMES_TELEMETRY_DISABLED=1

if [ -z "${HYPERFRAMES_BROWSER_PATH:-}" ] && [ -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" ]; then
  export HYPERFRAMES_BROWSER_PATH="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
fi

if [ -x "${SKILL_DIR}/node_modules/.bin/hyperframes" ]; then
  exec "${SKILL_DIR}/node_modules/.bin/hyperframes" "$@"
elif command -v hyperframes >/dev/null 2>&1; then
  exec hyperframes "$@"
else
  exec npx --yes hyperframes "$@"
fi

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

if command -v pytest >/dev/null 2>&1; then
  exec pytest "$@"
fi

python3 -m pip install -q -r requirements-dev.txt
exec python3 -m pytest "$@"

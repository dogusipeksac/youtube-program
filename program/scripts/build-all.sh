#!/usr/bin/env bash
# Kullanım: ./program/scripts/build-all.sh [meslek-slug]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
SLUG="${1:-bilgisayar-muhendisligi}"
PY="$ROOT/.venv/bin/python"
"$PY" "$ROOT/program/scripts/build-docx.py" "$SLUG"
"$PY" "$ROOT/program/scripts/build-kartlar-html.py" "$SLUG"
echo ""
echo "Bitti. Tarayıcıda aç: program/index.html"

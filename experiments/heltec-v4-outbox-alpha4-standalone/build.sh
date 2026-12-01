#!/bin/bash
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="${HELTEC_PYTHON:-$HOME/meshcore-flash/bin/python}"
[ -x "$PY" ] || { echo "Missing $PY"; exit 1; }
"$PY" -m platformio --version
"$PY" "$HERE/build_heltec_outbox.py" "$@"

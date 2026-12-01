#!/bin/bash
# Upgrade an already prepared v0.5.5 source snapshot, then build Alpha 4.
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${FAKETEC_MESHCORE_ROOT:-$HOME/faketec-v055-persistence}"
PY="${FAKETEC_PYTHON:-$HOME/meshcore-flash/bin/python}"
[ -x "$PY" ] || { echo "STOP: missing Python/PlatformIO environment: $PY"; exit 1; }
ROOT="$(cd "$ROOT" && pwd)"
export FAKETEC_MESHCORE_ROOT="$ROOT" FAKETEC_PYTHON="$PY"
M="$ROOT/examples/companion_radio/MyMesh.cpp"
U="$ROOT/examples/companion_radio/ui-new/UITask.cpp"
grep -q FAKETEC_RELAY_PERSIST_V055 "$M" || { echo 'STOP: prepare v0.5.5 first'; exit 1; }
"$PY" -m platformio --version
"$PY" "$HERE/sync_group_default.py" "$ROOT"
if ! grep -q FAKETEC_ALPHA4_UI "$U"; then
  if ! grep -q FAKETEC_OUTBOX_ALPHA3 "$M"; then
    if ! grep -q FAKETEC_OUTBOX_ALPHA2 "$M"; then
      if ! grep -q FAKETEC_OUTBOX_V056 "$M"; then
        "$PY" "$HERE/alpha1/upgrade_outbox.py" --source "$ROOT"
      fi
      "$PY" "$HERE/alpha2/upgrade_alpha2.py" --source "$ROOT"
    fi
    "$PY" "$HERE/alpha3/upgrade_alpha3.py" --source "$ROOT"
  fi
fi
bash "$HERE/alpha4/build-faketec-alpha4.sh"

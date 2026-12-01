#!/bin/bash
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${FAKETEC_MESHCORE_ROOT:-$HOME/faketec-v055-persistence}"
OUT="${FAKETEC_RELEASE_DIR:-$HOME/Downloads/faketec-v056-release}"
PY="${FAKETEC_PYTHON:-$HOME/meshcore-flash/bin/python}"
[ -x "$PY" ] || { echo "STOP: existing PlatformIO virtual environment missing: $PY"; exit 1; }
"$PY" -m platformio --version
if grep -q FAKETEC_OUTBOX_V056 "$ROOT/examples/companion_radio/MyMesh.cpp"; then
  test -s "$ROOT/examples/companion_radio/OutboxV056.h"
  cmp "$HERE/OutboxV056.h" "$ROOT/examples/companion_radio/OutboxV056.h" || { echo 'STOP: installed header differs'; exit 1; }
else
  "$PY" "$HERE/upgrade_outbox.py" --source "$ROOT"
fi
mkdir -p "$OUT"
cd "$ROOT"
NAME=faketec-meshcore-ui-v0.5.6-outbox-alpha1.uf2
TMP="$OUT/.building-$NAME"
rm -f "$TMP"
UF2_FILE_PATH="$TMP" "$PY" -m platformio run -e ProMicro_companion_radio_ble -t create_uf2
[ -s "$TMP" ] || { echo 'STOP: no new UF2 created'; exit 1; }
if [ -e "$OUT/$NAME" ]; then mv "$OUT/$NAME" "$OUT/$NAME.previous-$(date +%Y%m%d-%H%M%S)"; fi
mv "$TMP" "$OUT/$NAME"
(cd "$OUT" && shasum -a 256 "$NAME" | tee "$NAME.sha256")
echo "SUCCESS: $OUT/$NAME (not flashed)"

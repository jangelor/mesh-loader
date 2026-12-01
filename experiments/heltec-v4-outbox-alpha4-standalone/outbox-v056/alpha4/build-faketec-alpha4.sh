#!/bin/bash
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="${FAKETEC_MESHCORE_ROOT:-$HOME/faketec-v055-persistence}"
OUT="${FAKETEC_RELEASE_DIR:-$HOME/Downloads/faketec-v056-release}"
PY="${FAKETEC_PYTHON:-$HOME/meshcore-flash/bin/python}"
[ -x "$PY" ] || { echo "STOP: PlatformIO venv missing: $PY"; exit 1; }
"$PY" -m platformio --version
"$PY" "$HERE/upgrade_alpha4.py" --source "$ROOT" --check
"$PY" "$HERE/upgrade_alpha4.py" --source "$ROOT"
mkdir -p "$OUT"
cd "$ROOT"
NAME=faketec-meshcore-ui-v0.5.6-outbox-alpha4.uf2
TMP="$OUT/.building-$NAME"
rm -f "$TMP"
UF2_FILE_PATH="$TMP" "$PY" -m platformio run -e ProMicro_companion_radio_ble -t create_uf2
[ -s "$TMP" ] || { echo 'STOP: no new UF2 created'; exit 1; }
if [ -e "$OUT/$NAME" ]; then mv "$OUT/$NAME" "$OUT/$NAME.previous-$(date +%Y%m%d-%H%M%S)"; fi
mv "$TMP" "$OUT/$NAME"
(cd "$OUT" && shasum -a 256 "$NAME" | tee "$NAME.sha256")
echo "SUCCESS: $OUT/$NAME (not flashed)"

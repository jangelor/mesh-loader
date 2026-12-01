#!/bin/bash
set -eu
HERE="$(cd "$(dirname "$0")" && pwd)"
PY="${PYTHON:-python3}"
CXX="${CXX:-c++}"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
for f in alpha1/test_outbox.cpp alpha2/test_outbox.cpp alpha2/test_alpha2.cpp alpha3/test_alpha3.cpp; do
  "$CXX" -std=c++11 -Wall -Wextra "$HERE/$f" -o "$T/test"
  "$T/test"
done
for a in alpha2 alpha3 alpha4; do "$PY" "$HERE/$a/test_installer.py"; done
bash -n "$HERE/build.sh" "$HERE/alpha4/build-faketec-alpha4.sh"
echo 'Host logic and installer fixtures passed; no target firmware build performed.'

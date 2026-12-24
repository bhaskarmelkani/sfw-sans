#!/bin/sh
# Rebuild everything: tier model -> font -> tests -> demo page.
#   ./build.sh          full run (the word-list scan takes several minutes)
#   ./build.sh quick    skip the word-list scan
set -e
cd "$(dirname "$0")"
PY="${PYTHON:-python3}"
[ -x .venv/bin/python ] && PY=.venv/bin/python
$PY src/train_tiers.py
$PY src/build_font.py
$PY src/evaluate.py
[ "$1" = "quick" ] || $PY src/scan_wordlists.py
$PY src/make_demo.py

#!/bin/sh
# Rebuild everything: tier model -> font -> tests.
set -e
cd "$(dirname "$0")"
python3 src/train_tiers.py
python3 src/build_font.py
python3 src/evaluate.py
python3 src/scan_wordlists.py
python3 src/make_demo.py

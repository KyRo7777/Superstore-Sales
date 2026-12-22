#!/usr/bin/env bash
# Rebuild every output from the data and run the tests.
set -euo pipefail
cd "$(dirname "$0")"
python scripts/guide_checks.py | tail -3
python scripts/independent_check.py
python scripts/make_figures.py > /dev/null
python scripts/make_summary_pdf.py
python scripts/render_pdf.py
python scripts/build_notebook.py
python -m pytest -q
echo ALL DONE

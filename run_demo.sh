#!/usr/bin/env bash
# Mac / Linux version of run_demo.bat
set -e
python -m pytest -m smoke --headed --slowmo 700 || true
python -m pytest || true
echo "Report: reports/report.html"

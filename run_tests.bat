@echo off
REM Runs all 50 tests in the background (headless) and opens the HTML report.
python -m pytest
start "" "reports\report.html"

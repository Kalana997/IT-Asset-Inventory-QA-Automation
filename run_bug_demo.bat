@echo off
REM Turns on a planted bug (search becomes case-sensitive) so you can show
REM the suite CATCHING a bug: 1 test fails, with a red-bannered screenshot.
set DEMO_BUG=1
python -m pytest tests/test_search_filter.py --headed --slowmo 500
set DEMO_BUG=
start "" "reports\report.html"

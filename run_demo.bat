@echo off
REM DEMO RUN for screen recording (LinkedIn video).
REM Shows the browser and slows every click/type down so viewers can follow.
REM Part 1: the key "smoke" tests with a visible browser.
python -m pytest -m smoke --headed --slowmo 700

REM Part 2: all 50 tests at full speed, then open the report.
python -m pytest
start "" "reports\report.html"

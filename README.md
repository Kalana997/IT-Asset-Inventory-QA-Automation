# IT Asset Inventory QA Automation

A portfolio test suite for an IT asset inventory workflow. The local Flask and SQLite demo tracks computers and monitors through barcode intake, search, status updates, and role-based access. It uses synthetic records and local test accounts.

## Coverage

| Area | Automated checks |
| --- | --- |
| Authentication | Valid and invalid sign-in, session handling, protected routes |
| Inventory intake | Barcode keyboard input, validation, duplicate serials, cancel behavior |
| Search and filtering | Exact, partial, and case-insensitive matches, asset type, empty states |
| Asset maintenance | Status and location updates, deletion, and role restrictions |
| Tablet UI | Portrait and landscape layouts and asset entry |
| API | Authentication, validation, role restrictions, and API-to-UI consistency |

The 50 cases use Playwright page objects and Pytest fixtures. Each run starts a local application server with a temporary database, resets the demo records between tests, and uses a fresh browser context for each UI case.

## Run locally

Use Python 3.10 or later. From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m playwright install chromium
.venv\Scripts\python.exe -m pytest
```

For a visible walkthrough in VS Code's terminal:

```powershell
.venv\Scripts\python.exe -m pytest -m smoke --headed --slowmo 500
```

## Reports and regression evidence

The default run writes `reports/report.html` and `reports/results.csv`. Failed browser tests collect a screenshot and a Playwright trace. Add `--video` to record UI tests or `--report-dir reports/example` to keep the run's evidence separate. GitHub Actions uploads the report and evidence after the test job.

The demo app includes an optional case-sensitive search regression. To exercise the same assertion against that variant on Windows:

```powershell
$env:DEMO_BUG = '1'
.venv\Scripts\python.exe -m pytest -k test_search_is_not_case_sensitive --report-dir reports/regression
Remove-Item Env:DEMO_BUG
```

Expect this targeted run to fail because lowercase `dell` returns zero results instead of two. Open the HTML report to see the assertion and screenshot. Open the downloaded trace with `python -m playwright show-trace <trace.zip>`.

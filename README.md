# ETL Intelligence - Spreadsheet Automation

A production-oriented Python ETL portfolio project featuring
spreadsheet processing, data quality analysis and a modern web UI.

## Version 0.8.0

### Features

- CSV and XLSX ingestion
- Spreadsheet consolidation
- Automated cleaning and quarantine
- Duplicate and invalid-data detection
- SQLite execution history
- JSON structured logs
- Configurable batch orchestration
- Automatic retry policies
- Exclusive execution lock
- Professional Streamlit dashboard
- File uploads and previews
- Quality metrics and analytics charts
- Filterable result tables
- Downloadable Excel reports
- Automated CI checks

## Start the Professional Dashboard

Install the project:

python -m pip install -e ".[dev]"

Run:

python -m streamlit run src/etl_planilhas/dashboard.py

Open the local address:

http://localhost:8501

## Dashboard Navigation

- Workspace: upload, preview, process and export data
- Quality center: inspect the latest dashboard analysis
- Execution history: review previous CLI batch executions
- About: platform capabilities and technology stack

The dashboard processes files in temporary directories.
Original input files are not modified.

Dashboard uploads are not recorded in SQLite batch history.

## Automated Quality Checks

python -m pytest -q
python -m ruff check .
python -m ruff format --check .

## GitHub

Feature development uses dedicated branches and pull requests.
GitHub Actions validates code changes.


## v0.9.0 ??? Local Automations

Configure daily or interval schedules from the **Automations** page.
Schedules and run history are stored in `data/runtime/schedules.sqlite3`.

Start SheetFlow:

```powershell
python -m streamlit run src/etl_planilhas/dashboard.py
```

Run the scheduler in a **second terminal**:

```powershell
python -m etl_planilhas.scheduler serve
```

The scheduler must remain running for automatic jobs. It does not
run as a Windows service and will stop when the process ends.
Scheduled jobs use `config/pipeline.json`, write CLI reports to its
configured output directory and retain SQLite batch history.
Manual **Run now** uses the same pipeline. Times follow the computer's
local time zone; daily jobs run on the next matching local time.

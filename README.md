# Spreadsheet ETL Automation

Production-oriented spreadsheet ETL system using Python.

## Version 0.7.0

### Features

- CSV and Excel ingestion
- Data consolidation and auditing
- Automated cleaning and quarantine
- Batch processing and SQLite history
- JSON logs and retry policies
- Configuration-driven orchestration
- Streamlit interactive dashboard
- Multiple file uploads
- Interactive data previews
- Excel report downloads
- GitHub Actions CI

## Interactive Dashboard

Install dependencies:

python -m pip install -e ".[dev]"

Run the dashboard:

python -m streamlit run src/etl_planilhas/dashboard.py

Open http://localhost:8501

Select sample spreadsheets or upload your own files.
Click Run Data Cleaning and Audit.
Review the data tables and download the Excel reports.

## Testing

python -m pytest -q
python -m ruff check .
python -m ruff format --check .

## Notes

- The dashboard runs locally.
- Uploaded files are processed in temporary folders.
- Input files are not modified.
- Dashboard processing does not write to SQLite history.
- SQLite history displays previous CLI batch executions.

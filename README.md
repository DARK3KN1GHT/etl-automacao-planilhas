# Spreadsheet ETL Automation

Python application for spreadsheet processing,
consolidation, data quality auditing, and cleaning.

## Version 0.4.0

### Features

- CSV and XLSX ingestion
- Spreadsheet consolidation
- Data quality auditing
- Automated data cleaning
- Duplicate detection within each file
- Rejected records quarantine
- Source file and row tracking
- Excel reports with processing indicators

## Usage

### Process a single file

etl-planilhas --input data/input/vendas.csv --output data/output/report.xlsx

### Consolidate spreadsheets

etl-planilhas --input-dir data/exemplos --output data/output/consolidated.xlsx

### Audit data quality

etl-planilhas --audit-dir data/exemplos --output data/output/audit.xlsx

### Clean and quarantine records

etl-planilhas --clean-dir data/exemplos --output data/output/cleaned.xlsx

The cleaning report contains four worksheets:

- Clean Data
- Rejected Rows
- Summary
- By File

Original input files remain unchanged.

## Quality Checks

python -m pytest -q
python -m ruff check .
python -m ruff format --check .

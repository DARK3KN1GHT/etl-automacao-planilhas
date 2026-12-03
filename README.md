# Spreadsheet ETL Automation

Production-oriented Python application for processing,
auditing, cleaning, and consolidating CSV/XLSX files.

## Version 0.5.0

### Features

- CSV and Excel ingestion
- Automated data quality audits
- Cleaning and rejected-record quarantine
- Batch processing with isolated file failures
- Persistent execution history in SQLite
- Structured JSON Lines event logging
- Individual Excel reports
- Source traceability and automated tests

## Batch Processing

etl-planilhas --batch-dir data/exemplos --output data/output/batch

Each source spreadsheet generates a separate cleaned report.

## Execution History

etl-planilhas --history

## Runtime Files

- data/runtime/history.sqlite3
- data/runtime/executions.jsonl
- data/output/batch/

Runtime files are excluded from Git.

## Other Commands

etl-planilhas --input data/input/vendas.csv --output data/output/report.xlsx

etl-planilhas --input-dir data/exemplos --output data/output/consolidated.xlsx

etl-planilhas --audit-dir data/exemplos --output data/output/audit.xlsx

etl-planilhas --clean-dir data/exemplos --output data/output/cleaned.xlsx

## Tests and Code Quality

python -m pytest -q
python -m ruff check .
python -m ruff format --check .

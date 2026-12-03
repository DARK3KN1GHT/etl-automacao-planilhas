# Spreadsheet ETL Automation

Production-oriented CSV/XLSX processing pipeline built with Python.

## Version 0.6.0

### Features

- CSV and Excel ingestion
- Spreadsheet consolidation
- Data quality auditing
- Automated cleaning and quarantine
- Batch processing with SQLite history
- Structured JSON Lines logs
- Configuration-driven orchestration
- Per-file automatic retries
- Exclusive execution lock
- Dry-run previews
- GitHub Actions CI

## Configuration

Edit `config/pipeline.json` to configure the source directory,
report destination, database, logs and retry policy.

Relative paths are evaluated from the current working directory.
Run the commands below from the project root.

## Preview Without Processing

etl-planilhas --config config/pipeline.json --dry-run

## Run Orchestrated Pipeline

etl-planilhas --config config/pipeline.json

## View Execution History

etl-planilhas --history

## Legacy Commands

etl-planilhas --input data/input/vendas.csv --output data/output/report.xlsx

etl-planilhas --input-dir data/exemplos --output data/output/consolidated.xlsx

etl-planilhas --audit-dir data/exemplos --output data/output/audit.xlsx

etl-planilhas --clean-dir data/exemplos --output data/output/cleaned.xlsx

etl-planilhas --batch-dir data/exemplos --output data/output/batch

## Quality Checks

python -m pytest -q
python -m ruff check .
python -m ruff format --check .

## Notes

The lock prevents concurrent runs using the same lock file.
If a process is terminated unexpectedly, the lock may require
manual verification and cleanup.

Retries are designed for temporary failures.
Permanently invalid files still fail after the configured attempts.
Scheduling is not enabled by default.

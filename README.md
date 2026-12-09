# SheetFlow

### Professional Spreadsheet Automation & Analytics

SheetFlow is a Python-based platform for spreadsheet processing, data validation, business reporting, and workflow automation.

**Current version: v0.9.0**

## Overview

SheetFlow transforms CSV and Excel spreadsheets into validated, structured business data.

The project combines ETL pipelines, data quality analysis, interactive dashboards, automated scheduling, execution monitoring, and professional Excel reporting.

## Key Features

### Data Processing

- CSV and XLSX ingestion
- Spreadsheet consolidation
- Automated cleaning and validation
- Duplicate and invalid-record detection
- Rejected-record quarantine
- Configurable batch processing
- Automatic retry policies
- Exclusive execution locks

### Professional Dashboard

- Streamlit-based web interface
- English-language navigation
- File uploads and previews
- Interactive data quality metrics
- Filterable data tables
- Monthly data organization
- BRL-to-USD conversion

### Excel Reporting

- January-to-December worksheets
- Monthly financial indicators
- BRL and USD values
- Configurable exchange rates
- Data quality reporting
- Consolidated annual summary
- Revenue visualization

### Workflow Automation

- Daily scheduling
- Interval-based scheduling
- Manual execution with Run now
- Pause and resume controls
- Persistent SQLite schedules
- Automated execution history
- Execution status monitoring

## Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13+ | Core application |
| Pandas | Data processing |
| OpenPyXL | Excel reporting |
| Streamlit | Web dashboard |
| SQLite | Execution history and schedules |
| Pytest | Automated testing |
| Ruff | Code quality |
| GitHub Actions | Continuous integration |

## Installation

Clone the repository:

    git clone https://github.com/DARK3KN1GHT/etl-automacao-planilhas.git
    cd etl-automacao-planilhas

Create a virtual environment:

    python -m venv .venv

Activate it on Windows PowerShell:

    .\.venv\Scripts\Activate.ps1

Install the project:

    python -m pip install -e ".[dev]"

## Start SheetFlow

Run the dashboard:

    python -m streamlit run src/etl_planilhas/dashboard.py

Open:

http://localhost:8501

## Dashboard Navigation

| Page | Description |
|---|---|
| Home | Process and export spreadsheets |
| Data quality | Review validation results |
| History | Inspect batch executions |
| Automations | Manage scheduled workflows |
| About | Platform information |

## Automated Scheduling

Start the scheduler in a second terminal:

    python -m etl_planilhas.scheduler serve

Open the Automations page to create and manage scheduled tasks.

Available actions include:

- Create a daily schedule
- Schedule recurring interval-based processing
- Execute a workflow immediately
- Pause or resume schedules
- Inspect recent automated executions

Scheduled jobs use the pipeline configuration in:

    config/pipeline.json

Schedule information is stored in:

    data/runtime/schedules.sqlite3

The scheduler runs locally and must remain active for scheduled jobs to execute.

It does not automatically run as a Windows service.

## Data Integrity

Original input spreadsheets are preserved.

Dashboard uploads use temporary processing.

Batch executions maintain persistent history and structured logs.

Original monetary values remain in BRL. USD values are calculated using a configurable exchange rate.

## Quality Checks

Run automated tests:

    python -m pytest -q

Check code quality:

    python -m ruff check .

Verify formatting:

    python -m ruff format --check .

## Roadmap

| Version | Milestone |
|---|---|
| v0.7.0 | Interactive ETL workflows |
| v0.8.0 | Professional dashboard and annual reporting |
| v0.9.0 | Automated scheduling and monitoring |
| v1.0.0 | Production-readiness improvements |

## Development Workflow

The project uses dedicated Git branches, automated quality checks, and pull requests.

Changes are reviewed before integration into the main branch.
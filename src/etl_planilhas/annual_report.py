"""Monthly-first annual Excel report for SheetFlow."""

import re
from datetime import datetime
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from etl_planilhas.month_labels import MONTHS, month_index
from etl_planilhas.ui_labels import translate_issue

NAVY = "17263F"
BLUE = "3769CB"
WHITE = "FFFFFF"
PALE = "EDF3FA"
DARK = "24364C"
GREEN = "127C67"

CURRENCY_BRL = '"R$" #,##0.00'
CURRENCY_USD = '"$" #,##0.00'


def read_records(book, sheet_name):
    if sheet_name not in book.sheetnames:
        return []

    values = list(book[sheet_name].values)

    if not values:
        return []

    headers = [str(v or "") for v in values[0]]

    return [
        dict(zip(headers, row, strict=False))
        for row in values[1:]
        if any(value is not None for value in row)
    ]


def source_name(record):
    return str(record.get("arquivo_origem") or record.get("arquivo") or "")


def explicit_year(filename):
    match = re.search(r"(?<!\d)(20\d{2})(?!\d)", filename)
    return int(match.group(1)) if match else None


def title(ws, heading, subtitle, last_col=7):
    last = get_column_letter(last_col)

    ws.merge_cells(f"A1:{last}2")
    ws.merge_cells(f"A3:{last}3")

    ws["A1"] = heading
    ws["A3"] = subtitle

    for row in ws.iter_rows(
        min_row=1,
        max_row=3,
        max_col=last_col,
    ):
        for cell in row:
            cell.fill = PatternFill("solid", fgColor=NAVY)

    ws["A1"].font = Font(
        name="Aptos Display",
        size=19,
        bold=True,
        color=WHITE,
    )

    ws["A3"].font = Font(
        name="Aptos",
        size=10,
        color="C6D7F1",
    )

    ws["A1"].alignment = Alignment(vertical="center", indent=1)
    ws["A3"].alignment = Alignment(vertical="center", indent=2)

    ws.row_dimensions[1].height = 27
    ws.row_dimensions[2].height = 18
    ws.row_dimensions[3].height = 27
    ws.sheet_view.showGridLines = False


def header(ws, row_number, labels):
    for index, label in enumerate(labels, start=1):
        cell = ws.cell(row_number, index, label)
        cell.fill = PatternFill("solid", fgColor=BLUE)
        cell.font = Font(
            name="Aptos",
            color=WHITE,
            bold=True,
            size=10,
        )
        cell.alignment = Alignment(
            vertical="center",
            wrap_text=True,
        )

    ws.row_dimensions[row_number].height = 32


def body_style(ws, first_row, last_row, columns):
    for row_number in range(first_row, last_row + 1):
        ws.row_dimensions[row_number].height = 24

        for column in range(1, columns + 1):
            cell = ws.cell(row_number, column)

            cell.font = Font(
                name="Aptos",
                size=10,
                color=DARK,
            )
            cell.alignment = Alignment(vertical="center")

            if row_number % 2 == 0:
                cell.fill = PatternFill(
                    "solid",
                    fgColor=PALE,
                )


def monthly_sheet(wb, name, rows):
    ws = wb.create_sheet(name)
    ws.sheet_properties.tabColor = BLUE if rows else "A4B2C5"

    title(
        ws,
        f"SHEETFLOW  /  {name.upper()}",
        "Monthly sales report · original values in BRL · USD conversion",
    )

    ws["A5"] = "Accepted records"
    ws["B5"] = len(rows)
    ws["C5"] = "Revenue (BRL)"
    ws["D5"] = f"=SUM(E10:E{max(10, 9 + len(rows))})"
    ws["E5"] = "Revenue (USD)"
    ws["F5"] = "=IFERROR(D5/'Exchange Rate'!$B$5,0)"

    ws["D5"].number_format = CURRENCY_BRL
    ws["F5"].number_format = CURRENCY_USD

    for column in ("A", "C", "E"):
        ws[f"{column}5"].font = Font(
            name="Aptos",
            bold=True,
            color=BLUE,
        )

    for column in ("B", "D", "F"):
        ws[f"{column}5"].font = Font(
            name="Aptos",
            size=13,
            bold=True,
            color=GREEN,
        )

    ws["A7"] = "Data available" if rows else "No data available for this month."

    header(
        ws,
        9,
        [
            "Source Row",
            "Product",
            "Quantity",
            "Unit Price (BRL)",
            "Revenue (BRL)",
            "Unit Price (USD)",
            "Revenue (USD)",
        ],
    )

    products = {
        "notebook": "Laptop",
        "teclado": "Keyboard",
        "cadeira": "Chair",
        "mouse": "Mouse",
        "monitor": "Monitor",
    }

    for row_number, record in enumerate(rows, start=10):
        original = str(record.get("produto") or "")

        product = products.get(
            original.casefold(),
            original,
        )

        ws.cell(
            row_number,
            1,
            record.get("linha_origem"),
        )
        ws.cell(row_number, 2, product)
        ws.cell(
            row_number,
            3,
            record.get("quantidade"),
        )
        ws.cell(
            row_number,
            4,
            record.get("preco_unitario"),
        )
        ws.cell(
            row_number,
            5,
            record.get("valor_total"),
        )

        ws.cell(
            row_number,
            6,
            f"=IFERROR(D{row_number}/'Exchange Rate'!$B$5,0)",
        )
        ws.cell(
            row_number,
            7,
            f"=IFERROR(E{row_number}/'Exchange Rate'!$B$5,0)",
        )

    if rows:
        body_style(ws, 10, 9 + len(rows), 7)

    for row_number in range(10, 10 + len(rows)):
        for column in (4, 5):
            ws.cell(row_number, column).number_format = CURRENCY_BRL

        for column in (6, 7):
            ws.cell(row_number, column).number_format = CURRENCY_USD

    for column, width in {
        "A": 17,
        "B": 27,
        "C": 16,
        "D": 23,
        "E": 23,
        "F": 23,
        "G": 23,
    }.items():
        ws.column_dimensions[column].width = width

    ws.freeze_panes = "C10"
    ws.auto_filter.ref = f"A9:G{max(10, 9 + len(rows))}"

    return ws


def quality_sheet(wb, rejected, issues):
    ws = wb.create_sheet("Data Quality")

    title(
        ws,
        "SHEETFLOW  /  DATA QUALITY",
        "Rejected records and audit findings",
    )

    ws["A5"] = "Rejected records"
    ws["B5"] = len(rejected)
    ws["D5"] = "Audit findings"
    ws["E5"] = len(issues)

    header(
        ws,
        8,
        [
            "Source",
            "Source Row",
            "Product",
            "Quantity",
            "Unit Price",
            "Rejection Reasons",
        ],
    )

    for number, record in enumerate(rejected, start=9):
        name = source_name(record)
        index = month_index(name)

        month = MONTHS[index] if index is not None else "Other Data"

        values = [
            month,
            record.get("linha_origem"),
            record.get("produto"),
            record.get("quantidade"),
            record.get("preco_unitario"),
            translate_issue(record.get("motivos") or record.get("motivo") or ""),
        ]

        for col, value in enumerate(values, start=1):
            ws.cell(number, col, value)

    issue_start = max(12, 11 + len(rejected))

    ws.cell(issue_start, 1, "AUDIT FINDINGS")
    ws.cell(issue_start, 1).font = Font(
        bold=True,
        color=BLUE,
        size=12,
    )

    issue_header = issue_start + 2

    header(
        ws,
        issue_header,
        ["Source", "Issue", "Details"],
    )

    for number, record in enumerate(
        issues,
        start=issue_header + 1,
    ):
        name = source_name(record)
        index = month_index(name)
        month = MONTHS[index] if index is not None else "Other Data"

        ws.cell(number, 1, month)
        ws.cell(
            number,
            2,
            translate_issue(record.get("problema") or ""),
        )
        ws.cell(
            number,
            3,
            str(record.get("detalhes") or ""),
        )

    for col, width in {
        "A": 23,
        "B": 35,
        "C": 32,
        "D": 18,
        "E": 20,
        "F": 48,
        "G": 20,
    }.items():
        ws.column_dimensions[col].width = width

    ws.freeze_panes = "A9"
    ws.sheet_properties.tabColor = "D69D5C"


def exchange_sheet(wb, rate, year):
    ws = wb.create_sheet("Exchange Rate")

    title(
        ws,
        "SHEETFLOW  /  EXCHANGE RATE",
        "Currency settings for the entire annual report",
    )

    ws["A5"] = "BRL per 1 USD"
    ws["B5"] = float(rate)
    ws["B5"].number_format = "0.0000"

    ws["B5"].fill = PatternFill(
        "solid",
        fgColor="FFF0CB",
    )

    ws["B5"].font = Font(
        bold=True,
        color=DARK,
        size=14,
    )

    ws["A7"] = "Reporting year"
    ws["B7"] = year

    ws["A9"] = "Source currency"
    ws["B9"] = "BRL"

    ws["A10"] = "Display currency"
    ws["B10"] = "USD"

    ws["A12"] = "Exchange rate information"
    ws["A13"] = "Illustrative rate. Replace with your applicable rate."
    ws["A14"] = "Changes to B5 recalculate the USD formulas in Excel."

    for col in "ABCDEFG":
        ws.column_dimensions[col].width = 22

    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 28
    ws.sheet_properties.tabColor = "E6B85D"


def annual_summary(wb, year):
    ws = wb.create_sheet("Annual Summary")

    title(
        ws,
        f"SHEETFLOW  /  ANNUAL SUMMARY {year}",
        "Monthly performance and consolidated financial results",
    )

    header(
        ws,
        9,
        [
            "Month",
            "Accepted Records",
            "Revenue (BRL)",
            "Revenue (USD)",
        ],
    )

    for number, name in enumerate(MONTHS, start=10):
        ws.cell(number, 1, name)
        ws.cell(number, 2, f"='{name}'!B5")
        ws.cell(number, 3, f"='{name}'!D5")
        ws.cell(number, 4, f"='{name}'!F5")

    body_style(ws, 10, 21, 4)

    ws["A23"] = "Other Data"
    ws["B23"] = "='Other Data'!B5"
    ws["C23"] = "='Other Data'!D5"
    ws["D23"] = "='Other Data'!F5"

    ws["A25"] = "ANNUAL TOTAL"
    ws["B25"] = "=SUM(B10:B21)+B23"
    ws["C25"] = "=SUM(C10:C21)+C23"
    ws["D25"] = "=SUM(D10:D21)+D23"

    for cell in ws[25][:4]:
        cell.fill = PatternFill(
            "solid",
            fgColor=NAVY,
        )
        cell.font = Font(
            bold=True,
            color=WHITE,
            size=12,
        )

    for row in list(range(10, 22)) + [23, 25]:
        ws.cell(row, 3).number_format = CURRENCY_BRL
        ws.cell(row, 4).number_format = CURRENCY_USD

    chart = BarChart()
    chart.type = "col"
    chart.title = "Monthly Revenue (USD)"
    chart.y_axis.title = "USD"
    chart.x_axis.title = "Month"
    chart.width = 19
    chart.height = 9

    data = Reference(
        ws,
        min_col=4,
        min_row=9,
        max_row=21,
    )

    categories = Reference(
        ws,
        min_col=1,
        min_row=10,
        max_row=21,
    )

    chart.add_data(data, titles_from_data=True)
    chart.set_categories(categories)

    ws.add_chart(chart, "F9")

    for col, width in {
        "A": 25,
        "B": 23,
        "C": 25,
        "D": 25,
        "E": 4,
    }.items():
        ws.column_dimensions[col].width = width

    ws.freeze_panes = "B10"
    ws.sheet_properties.tabColor = GREEN


def build_annual_report(
    clean_bytes,
    audit_bytes,
    rate,
    year,
):
    if rate <= 0:
        raise ValueError("Exchange rate must be positive.")

    clean_book = load_workbook(
        BytesIO(clean_bytes),
        data_only=True,
    )

    audit_book = load_workbook(
        BytesIO(audit_bytes),
        data_only=True,
    )

    clean = read_records(clean_book, "Clean Data")
    rejected = read_records(clean_book, "Rejected Rows")
    issues = read_records(audit_book, "Problemas")

    records = clean + rejected + issues

    for record in records:
        detected = explicit_year(source_name(record))

        if detected is not None and detected != year:
            raise ValueError(
                f"File belongs to {detected}, but reporting year is {year}."
            )

    wb = Workbook()
    wb.remove(wb.active)

    for index, month in enumerate(MONTHS):
        monthly = [row for row in clean if month_index(source_name(row)) == index]

        monthly_sheet(wb, month, monthly)

    other = [row for row in clean if month_index(source_name(row)) is None]

    monthly_sheet(wb, "Other Data", other)

    quality_sheet(wb, rejected, issues)
    exchange_sheet(wb, rate, year)
    annual_summary(wb, year)

    try:
        wb.calculation.fullCalcOnLoad = True
        wb.calculation.forceFullCalc = True
    except AttributeError:
        pass

    output = BytesIO()
    wb.save(output)

    return output.getvalue()


def default_year():
    return datetime.now().year

"""Professional Excel export formatting for SheetFlow."""

from io import BytesIO

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from etl_planilhas.month_labels import display_name
from etl_planilhas.ui_labels import translate_issue

NAVY = "17263F"
BLUE = "3568D4"
WHITE = "FFFFFF"
PALE = "EAF1FA"
TEXT = "24364C"
GREEN = "16846D"
RED = "B64B52"

HEADERS = {
    "arquivo_origem": "Source File",
    "linha_origem": "Source Row",
    "arquivo": "Source File",
    "produto": "Product",
    "quantidade": "Quantity",
    "preco_unitario": "Unit Price (BRL)",
    "valor_total": "Total Value (BRL)",
    "motivos": "Rejection Reasons",
    "problema": "Detected Issue",
    "linha_excel": "Source Row",
    "arquivos": "Files",
    "registros_originais": "Original Records",
    "registros_aceitos": "Accepted Records",
    "registros_rejeitados": "Rejected Records",
    "faturamento_valido": "Valid Revenue (BRL)",
}

PRODUCTS = {
    "teclado": "Keyboard",
    "cadeira": "Chair",
    "notebook": "Laptop",
    "monitor": "Monitor",
    "mouse": "Mouse",
}

CURRENCY_COLUMNS = {
    "Unit Price (BRL)": "Unit Price (USD)",
    "Total Value (BRL)": "Total Value (USD)",
    "Valid Revenue (BRL)": "Valid Revenue (USD)",
}


def _header_name(value):
    key = str(value or "").strip()
    return HEADERS.get(key, key.replace("_", " ").title())


def _clean_label(value):
    if not isinstance(value, str):
        return value

    return PRODUCTS.get(value.strip().casefold(), value)


def _prepare_sheet(ws, rate):
    ws.insert_rows(1, amount=3)

    headers = []

    for cell in ws[4]:
        if cell.value is not None:
            cell.value = _header_name(cell.value)
            headers.append((cell.column, cell.value))

    if not headers:
        return

    rows = list(ws.iter_rows(min_row=5, max_row=ws.max_row))

    for col, header in headers:
        for row in rows:
            cell = row[col - 1]

            if header == "Source File" and isinstance(cell.value, str):
                cell.value = display_name(cell.value)

            elif header == "Product":
                cell.value = _clean_label(cell.value)

            elif header in ("Detected Issue", "Rejection Reasons"):
                if isinstance(cell.value, str):
                    cell.value = translate_issue(cell.value)

            if header.endswith("(BRL)") and isinstance(cell.value, (float, int)):
                cell.number_format = '"R$" #,##0.00'

    next_col = len(headers) + 1

    for original_col, header in headers:
        if header not in CURRENCY_COLUMNS:
            continue

        usd_col = next_col
        next_col += 1

        ws.cell(4, usd_col, CURRENCY_COLUMNS[header])

        for row_number in range(5, ws.max_row + 1):
            letter = get_column_letter(original_col)
            target = ws.cell(row_number, usd_col)

            target.value = (
                f"=IF(ISNUMBER({letter}{row_number}),"
                f'{letter}{row_number}/Overview!$B$6,"")'
            )
            target.number_format = '"$" #,##0.00'

    last_col = ws.max_column
    last_letter = get_column_letter(last_col)

    ws.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=last_col,
    )

    ws.merge_cells(
        start_row=2,
        start_column=1,
        end_row=2,
        end_column=last_col,
    )

    ws.cell(1, 1, f"SHEETFLOW  /  {ws.title.upper()}")
    ws.cell(
        2,
        1,
        "Professional data report  ·  USD conversion based on the rate in Overview",
    )

    for row_number in (1, 2):
        for row in ws.iter_rows(
            min_row=row_number,
            max_row=row_number,
            max_col=last_col,
        ):
            for cell in row:
                cell.fill = PatternFill("solid", fgColor=NAVY)

    ws["A1"].font = Font(
        name="Aptos Display",
        size=17,
        bold=True,
        color=WHITE,
    )

    ws["A2"].font = Font(
        name="Aptos",
        size=10,
        color="BDD1EF",
    )

    ws.row_dimensions[1].height = 38
    ws.row_dimensions[2].height = 25
    ws.row_dimensions[3].height = 15
    ws.row_dimensions[4].height = 34

    for cell in ws[4]:
        cell.fill = PatternFill("solid", fgColor=BLUE)
        cell.font = Font(
            name="Aptos",
            size=10,
            bold=True,
            color=WHITE,
        )
        cell.alignment = Alignment(
            vertical="center",
            wrap_text=True,
        )

    for row_number in range(5, ws.max_row + 1):
        ws.row_dimensions[row_number].height = 25

        for cell in ws[row_number]:
            if row_number % 2 == 0:
                cell.fill = PatternFill(
                    "solid",
                    fgColor=PALE,
                )

            cell.font = Font(
                name="Aptos",
                size=10,
                color=TEXT,
            )

            cell.alignment = Alignment(
                vertical="center",
            )

            cell.border = Border(
                bottom=Side(
                    style="hair",
                    color="D8E3F0",
                )
            )

    for column_number in range(1, last_col + 1):
        letter = get_column_letter(column_number)
        header = str(ws.cell(4, column_number).value or "")

        if "Issue" in header or "Reasons" in header:
            width = 36
        elif "File" in header:
            width = 24
        elif "Product" in header:
            width = 22
        elif "Price" in header or "Value" in header:
            width = 23
        else:
            width = max(16, min(26, len(header) + 5))

        ws.column_dimensions[letter].width = width

    ws.freeze_panes = "C5"
    ws.auto_filter.ref = f"A4:{last_letter}{ws.max_row}"
    ws.sheet_view.showGridLines = False

    if "Rejected" in ws.title:
        for row_number in range(5, ws.max_row + 1):
            ws.cell(row_number, 1).font = Font(
                name="Aptos",
                size=10,
                bold=True,
                color=RED,
            )


def _overview(wb, rate, kind, metrics):
    ws = wb.create_sheet("Overview", 0)
    ws.sheet_view.showGridLines = False

    ws.merge_cells("A1:H2")
    ws["A1"] = "SHEETFLOW  |  REPORT OVERVIEW"

    ws["A1"].fill = PatternFill("solid", fgColor=NAVY)
    ws["A1"].font = Font(
        name="Aptos Display",
        size=20,
        bold=True,
        color=WHITE,
    )

    ws["A1"].alignment = Alignment(
        vertical="center",
        indent=1,
    )

    ws.row_dimensions[1].height = 36
    ws.row_dimensions[2].height = 22

    ws["A4"] = "REPORT TYPE"
    ws["B4"] = "Data Cleaning" if kind == "clean" else "Quality Audit"

    ws["A6"] = "BRL PER USD"
    ws["B6"] = float(rate)
    ws["B6"].number_format = "0.0000"

    ws["B6"].fill = PatternFill(
        "solid",
        fgColor="FFF1CD",
    )
    ws["B6"].font = Font(
        bold=True,
        color=TEXT,
        size=12,
    )

    ws["A8"] = "SOURCE CURRENCY"
    ws["B8"] = "BRL"

    ws["A9"] = "DISPLAY CURRENCY"
    ws["B9"] = "USD"

    ws["A11"] = "FILES PROCESSED"
    ws["B11"] = metrics["files"]

    ws["A12"] = "ACCEPTED RECORDS"
    ws["B12"] = metrics["accepted"]

    ws["A13"] = "REJECTED RECORDS"
    ws["B13"] = metrics["rejected"]

    ws["A15"] = "VALID REVENUE (BRL)"
    ws["B15"] = metrics["revenue"]
    ws["B15"].number_format = '"R$" #,##0.00'

    ws["A16"] = "VALID REVENUE (USD)"
    ws["B16"] = "=B15/B6"
    ws["B16"].number_format = '"$" #,##0.00'

    ws["A19"] = "EXCHANGE RATE NOTE"
    ws["A20"] = (
        "The exchange rate is configurable. "
        "The initial value is illustrative, not a live market quote."
    )

    ws["A22"] = "DATA INTEGRITY"
    ws["A23"] = (
        "Original monetary values remain in BRL. "
        "USD values are calculated using the exchange rate above."
    )

    for row_number in (4, 6, 8, 9, 11, 12, 13, 15, 16, 19, 22):
        cell = ws.cell(row_number, 1)
        cell.font = Font(
            name="Aptos",
            size=10,
            bold=True,
            color=BLUE,
        )

    for row_number in (11, 12, 13, 15, 16):
        ws.cell(row_number, 2).font = Font(
            name="Aptos",
            size=13,
            bold=True,
            color=GREEN,
        )

    for col in "ABCDEFGH":
        ws.column_dimensions[col].width = 21

    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 35


def format_export(data: bytes, kind: str, brl_per_usd: float) -> bytes:
    """Build a styled Excel report without changing source files."""
    if brl_per_usd <= 0:
        raise ValueError("Exchange rate must be positive.")

    workbook = load_workbook(BytesIO(data))

    metrics = {
        "files": 0,
        "accepted": 0,
        "rejected": 0,
        "revenue": 0.0,
    }

    if "Summary" in workbook.sheetnames:
        ws = workbook["Summary"]
        headers = [cell.value for cell in ws[1]]

        values = [cell.value for cell in ws[2]]

        summary = dict(zip(headers, values, strict=False))

        metrics = {
            "files": summary.get("arquivos", 0),
            "accepted": summary.get("registros_aceitos", 0),
            "rejected": summary.get("registros_rejeitados", 0),
            "revenue": summary.get("faturamento_valido", 0),
        }

    for sheet in list(workbook.worksheets):
        _prepare_sheet(sheet, brl_per_usd)

    _overview(workbook, brl_per_usd, kind, metrics)

    result = BytesIO()
    workbook.save(result)
    return result.getvalue()

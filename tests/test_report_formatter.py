"""Tests for professional Excel exports."""

from io import BytesIO

from openpyxl import Workbook, load_workbook

from etl_planilhas.report_formatter import format_export


def source_workbook():
    wb = Workbook()
    ws = wb.active
    ws.title = "Clean Data"
    ws.append(
        [
            "arquivo_origem",
            "linha_origem",
            "produto",
            "quantidade",
            "preco_unitario",
            "valor_total",
        ]
    )
    ws.append(["001_janeiro.csv", 2, "Teclado", 2, 100, 200])

    summary = wb.create_sheet("Summary")
    summary.append(
        [
            "arquivos",
            "registros_originais",
            "registros_aceitos",
            "registros_rejeitados",
            "faturamento_valido",
        ]
    )
    summary.append([1, 1, 1, 0, 200])

    stream = BytesIO()
    wb.save(stream)
    return stream.getvalue()


def test_professional_export():
    data = format_export(
        source_workbook(),
        "clean",
        5.0,
    )

    wb = load_workbook(BytesIO(data))
    ws = wb["Clean Data"]

    assert wb.sheetnames[0] == "Overview"
    assert ws["A4"].value == "Source File"
    assert ws["A5"].value == "January"
    assert ws["C5"].value == "Keyboard"
    assert ws["G4"].value == "Unit Price (USD)"
    assert ws["H4"].value == "Total Value (USD)"
    assert ws["H5"].value.startswith("=IF(")
    assert wb["Overview"]["B6"].value == 5.0
    assert ws.freeze_panes == "C5"
    assert ws.auto_filter.ref is not None


def test_invalid_exchange_rate():
    try:
        format_export(source_workbook(), "clean", 0)
    except ValueError:
        pass
    else:
        raise AssertionError("Exchange rate validation failed.")

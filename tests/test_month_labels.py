"""Tests for chronological spreadsheet month organization."""

from etl_planilhas.month_labels import (
    MONTHS,
    calendar_groups,
    display_name,
    month_index,
    month_sort_key,
)


def test_full_year():
    assert len(MONTHS) == 12
    assert MONTHS[0] == "January"
    assert MONTHS[-1] == "December"


def test_portuguese_months():
    assert display_name("janeiro.csv") == "January"
    assert display_name("fevereiro.xlsx") == "February"
    assert display_name("março.csv") == "March"
    assert display_name("dezembro.csv") == "December"


def test_english_lowercase():
    assert display_name("november.csv") == "November"
    assert display_name("august.xlsx") == "August"


def test_numbered_uploads():
    assert display_name("001_janeiro.csv") == "January"


def test_year_month_pattern():
    assert display_name("vendas_2027_04.xlsx") == "April"
    assert month_index("report_2028-12.csv") == 11


def test_quality_dataset():
    assert display_name("qualidade_problemas.csv") == "Quality Issues"


def test_chronological_order():
    names = [
        "dezembro.csv",
        "marco.csv",
        "janeiro.csv",
        "fevereiro.csv",
    ]

    ordered = sorted(names, key=month_sort_key)

    assert [display_name(name) for name in ordered] == [
        "January",
        "February",
        "March",
        "December",
    ]


def test_empty_months_remain_visible():
    groups = calendar_groups([("janeiro.csv", b"data")])

    assert len(groups) == 12
    assert groups[0]["ready"] is True
    assert groups[1]["ready"] is False
    assert groups[11]["month"] == "December"


def test_multiple_files_for_same_month():
    groups = calendar_groups(
        [
            ("janeiro.csv", b"a"),
            ("january.xlsx", b"b"),
        ]
    )

    assert groups[0]["count"] == 2

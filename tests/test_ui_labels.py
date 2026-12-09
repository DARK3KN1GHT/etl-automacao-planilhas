"""Tests for English UI issue labels."""

from etl_planilhas.ui_labels import translate_issue


def test_duplicate():
    assert translate_issue("Possível registro duplicado") == "Possible duplicate record"


def test_negative_quantity():
    assert translate_issue("Quantidade negativa") == "Negative quantity"


def test_missing_product():
    assert translate_issue("Produto sem nome") == "Missing product name"


def test_invalid_price():
    assert translate_issue("Preço ausente ou inválido") == "Missing or invalid price"


def test_multiple_reasons():
    result = translate_issue("Quantidade negativa; Produto sem nome")

    assert result == "Negative quantity; Missing product name"


def test_unknown_label_is_preserved():
    assert translate_issue("Custom client issue") == "Custom client issue"

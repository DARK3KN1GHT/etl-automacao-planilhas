"""English presentation labels for data quality findings."""

import re

ISSUE_TRANSLATIONS = {
    "Possível registro duplicado": "Possible duplicate record",
    "Possivel registro duplicado": "Possible duplicate record",
    "Registro duplicado": "Duplicate record",
    "Quantidade negativa": "Negative quantity",
    "Produto sem nome": "Missing product name",
    "Preço ausente ou inválido": "Missing or invalid price",
    "Preco ausente ou invalido": "Missing or invalid price",
    "Preço negativo": "Negative price",
    "Preco negativo": "Negative price",
    "Quantidade inválida": "Invalid quantity",
    "Quantidade invalida": "Invalid quantity",
    "Produto duplicado": "Duplicate product",
    "Valor inválido": "Invalid value",
    "Valor invalido": "Invalid value",
}


def translate_issue(value: object) -> str:
    """Translate known audit labels without changing stored data."""
    result = str(value)

    for original, english in sorted(
        ISSUE_TRANSLATIONS.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    ):
        result = re.sub(
            re.escape(original),
            lambda match, translation=english: translation,
            result,
            flags=re.IGNORECASE,
        )

    return result

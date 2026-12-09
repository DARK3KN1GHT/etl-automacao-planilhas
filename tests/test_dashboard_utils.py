"""Tests for dashboard analytics helpers."""

import pandas as pd

from etl_planilhas.dashboard_utils import (
    agrupar_problemas,
    percentual_qualidade,
)


def test_qualidade_total():
    assert percentual_qualidade(10, 0) == 100.0


def test_qualidade_parcial():
    assert percentual_qualidade(7, 4) == 63.6


def test_qualidade_sem_registros():
    assert percentual_qualidade(0, 0) == 0.0


def test_agrupa_problemas():
    dados = pd.DataFrame(
        {
            "problema": [
                "Produto sem nome",
                "Preco negativo",
                "Produto sem nome",
            ]
        }
    )

    resultado = agrupar_problemas(dados)

    assert resultado.iloc[0]["Issue"] == "Produto sem nome"
    assert resultado.iloc[0]["Count"] == 2


def test_agrupa_lista_vazia():
    dados = pd.DataFrame(columns=["problema"])

    resultado = agrupar_problemas(dados)

    assert resultado.empty

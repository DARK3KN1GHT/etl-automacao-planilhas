"""Testes iniciais do projeto."""

from pathlib import Path

import pandas as pd
import pytest

from etl_planilhas.pipeline import executar, extrair, transformar


def exemplo():
    return pd.DataFrame(
        {
            "produto": ["Notebook", "Mouse"],
            "quantidade": [2, 5],
            "preco_unitario": [3500, 80],
        }
    )


def test_calcula_total():
    assert transformar(exemplo())["valor_total"].tolist() == [7000, 400]


def test_coluna_ausente():
    with pytest.raises(ValueError, match="Colunas ausentes"):
        transformar(exemplo().drop(columns=["quantidade"]))


def test_quantidade_negativa():
    dados = exemplo()
    dados.loc[0, "quantidade"] = -2

    with pytest.raises(ValueError, match="Valores negativos"):
        transformar(dados)


def test_importa_csv(tmp_path: Path):
    arquivo = tmp_path / "dados.csv"
    exemplo().to_csv(arquivo, index=False)
    assert len(extrair(arquivo)) == 2


def test_importa_excel(tmp_path: Path):
    arquivo = tmp_path / "dados.xlsx"
    exemplo().to_excel(arquivo, index=False)
    assert len(extrair(arquivo)) == 2


def test_gera_excel(tmp_path: Path):
    origem = tmp_path / "dados.csv"
    destino = tmp_path / "relatorio.xlsx"
    exemplo().to_csv(origem, index=False)

    resultado = executar(origem, destino)

    assert resultado["registros"] == 2
    assert resultado["faturamento"] == 7400
    assert destino.is_file()
    resumo = pd.read_excel(destino, sheet_name="Resumo")
    assert resumo.loc[0, "faturamento_total"] == 7400

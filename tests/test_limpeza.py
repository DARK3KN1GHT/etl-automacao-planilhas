"""Testes de limpeza e quarentena."""

import pandas as pd
import pytest

from etl_planilhas.limpeza import (
    converter_numero,
    limpar_pasta,
    normalizar_nome,
)


def criar_csv(pasta, nome, dados):
    pd.DataFrame(dados).to_csv(pasta / nome, index=False)


def exemplo():
    return {
        "produto": [" Notebook ", "Mouse"],
        "quantidade": [2, 3],
        "preco_unitario": [3500, 80],
    }


def test_normaliza_nome():
    assert normalizar_nome("  NOTEBOOK   GAMER ") == "Notebook Gamer"


def test_valida_numeros():
    assert converter_numero("150") == 150
    assert converter_numero("abc") is None
    assert converter_numero(float("inf")) is None


def test_limpa_planilha_valida(tmp_path):
    criar_csv(tmp_path, "dados.csv", exemplo())

    saida = tmp_path / "resultado.xlsx"
    resultado = limpar_pasta(tmp_path, saida)

    assert resultado["aceitos"] == 2
    assert resultado["rejeitados"] == 0
    assert resultado["faturamento"] == 7240

    dados = pd.read_excel(saida, sheet_name="Clean Data")

    assert dados.loc[0, "produto"] == "Notebook"
    assert dados.loc[0, "linha_origem"] == 2


def test_detecta_duplicados(tmp_path):
    criar_csv(
        tmp_path,
        "duplicados.csv",
        {
            "produto": ["Mouse", " mouse  "],
            "quantidade": [2, 2],
            "preco_unitario": [50, 50],
        },
    )

    saida = tmp_path / "resultado.xlsx"
    resultado = limpar_pasta(tmp_path, saida)

    assert resultado["aceitos"] == 1
    assert resultado["rejeitados"] == 1

    rejeitados = pd.read_excel(saida, sheet_name="Rejected Rows")
    assert rejeitados.loc[0, "motivos"] == "Registro duplicado"


def test_quarentena_valores_invalidos(tmp_path):
    criar_csv(
        tmp_path,
        "erros.csv",
        {
            "produto": ["Mouse", "", "Monitor"],
            "quantidade": [1, 2, -1],
            "preco_unitario": [50, 80, "abc"],
        },
    )

    saida = tmp_path / "resultado.xlsx"
    resultado = limpar_pasta(tmp_path, saida)

    assert resultado["aceitos"] == 1
    assert resultado["rejeitados"] == 2

    rejeitados = pd.read_excel(saida, sheet_name="Rejected Rows")
    assert len(rejeitados) == 2


def test_consolida_csv_e_excel(tmp_path):
    criar_csv(tmp_path, "a.csv", exemplo())

    pd.DataFrame(
        {
            "produto": ["Teclado"],
            "quantidade": [2],
            "preco_unitario": [100],
        }
    ).to_excel(tmp_path / "b.xlsx", index=False)

    resultado = limpar_pasta(
        tmp_path,
        tmp_path / "resultado.xlsx",
    )

    assert resultado["arquivos"] == 2
    assert resultado["aceitos"] == 3
    assert resultado["faturamento"] == 7440


def test_quarentena_colunas_ausentes(tmp_path):
    criar_csv(
        tmp_path,
        "incompleto.csv",
        {"produto": ["Mouse"], "quantidade": [2]},
    )

    saida = tmp_path / "resultado.xlsx"
    resultado = limpar_pasta(tmp_path, saida)

    assert resultado["aceitos"] == 0
    assert resultado["rejeitados"] == 1


def test_rejeita_formato_invalido(tmp_path):
    criar_csv(tmp_path, "a.csv", exemplo())

    with pytest.raises(ValueError, match="XLSX"):
        limpar_pasta(tmp_path, tmp_path / "resultado.csv")


def test_rejeita_pasta_inexistente(tmp_path):
    with pytest.raises(FileNotFoundError):
        limpar_pasta(
            tmp_path / "inexistente",
            tmp_path / "resultado.xlsx",
        )

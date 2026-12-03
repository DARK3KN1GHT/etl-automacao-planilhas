"""Testes de qualidade de dados."""

import pandas as pd
import pytest

from etl_planilhas.auditoria import auditar_pasta


def salvar(pasta, nome, dados):
    pd.DataFrame(dados).to_csv(pasta / nome, index=False)


def dados_validos():
    return {
        "produto": ["Notebook", "Mouse"],
        "quantidade": [2, 3],
        "preco_unitario": [3000, 80],
    }


def test_arquivo_valido(tmp_path):
    salvar(tmp_path, "bom.csv", dados_validos())
    saida = tmp_path / "auditoria.xlsx"

    resultado = auditar_pasta(tmp_path, saida)

    assert resultado["problemas"] == 0
    assert resultado["registros"] == 2
    assert saida.exists()


def test_detecta_produto_vazio(tmp_path):
    dados = dados_validos()
    dados["produto"][0] = ""
    salvar(tmp_path, "vazio.csv", dados)

    resultado = auditar_pasta(tmp_path, tmp_path / "saida.xlsx")

    assert resultado["problemas"] == 1


def test_detecta_quantidade_negativa(tmp_path):
    dados = dados_validos()
    dados["quantidade"][0] = -5
    salvar(tmp_path, "negativo.csv", dados)

    resultado = auditar_pasta(tmp_path, tmp_path / "saida.xlsx")

    assert resultado["problemas"] == 1


def test_detecta_valor_invalido(tmp_path):
    dados = dados_validos()
    dados["preco_unitario"][0] = "abc"
    salvar(tmp_path, "invalido.csv", dados)

    resultado = auditar_pasta(tmp_path, tmp_path / "saida.xlsx")

    assert resultado["problemas"] == 1


def test_detecta_duplicatas(tmp_path):
    salvar(
        tmp_path,
        "duplicado.csv",
        {
            "produto": ["Mouse", " mouse  "],
            "quantidade": [2, 2],
            "preco_unitario": [50, 50],
        },
    )

    saida = tmp_path / "saida.xlsx"
    resultado = auditar_pasta(tmp_path, saida)

    assert resultado["problemas"] == 1

    problemas = pd.read_excel(saida, sheet_name="Problemas")
    assert problemas.loc[0, "linha_excel"] == 3


def test_colunas_ausentes(tmp_path):
    salvar(
        tmp_path,
        "incompleto.csv",
        {"produto": ["Mouse"], "quantidade": [2]},
    )

    resultado = auditar_pasta(tmp_path, tmp_path / "saida.xlsx")

    assert resultado["problemas"] == 1


def test_rejeita_saida_csv(tmp_path):
    salvar(tmp_path, "bom.csv", dados_validos())

    with pytest.raises(ValueError, match="XLSX"):
        auditar_pasta(tmp_path, tmp_path / "saida.csv")

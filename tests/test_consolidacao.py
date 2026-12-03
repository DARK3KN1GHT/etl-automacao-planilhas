"""Testes da consolidacao."""

import pandas as pd
import pytest

from etl_planilhas.consolidacao import consolidar, listar_arquivos


def criar(pasta, nome, preco):
    pd.DataFrame(
        {
            "produto": ["Notebook"],
            "quantidade": [2],
            "preco_unitario": [preco],
        }
    ).to_csv(pasta / nome, index=False)


def test_arquivos_ordenados(tmp_path):
    criar(tmp_path, "b.csv", 100)
    criar(tmp_path, "a.csv", 200)
    assert [p.name for p in listar_arquivos(tmp_path)] == ["a.csv", "b.csv"]


def test_pasta_vazia(tmp_path):
    with pytest.raises(ValueError, match="Nenhuma planilha"):
        listar_arquivos(tmp_path)


def test_pasta_inexistente(tmp_path):
    with pytest.raises(FileNotFoundError):
        listar_arquivos(tmp_path / "inexistente")


def test_consolidacao_csv(tmp_path):
    pasta = tmp_path / "entrada"
    pasta.mkdir()
    criar(pasta, "a.csv", 100)
    criar(pasta, "b.csv", 200)

    saida = tmp_path / "resultado.xlsx"
    resultado = consolidar(pasta, saida)

    assert resultado["arquivos_processados"] == 2
    assert resultado["registros"] == 2
    assert resultado["faturamento"] == 600
    assert saida.is_file()

    dados = pd.read_excel(saida, sheet_name="Dados")
    assert "arquivo_origem" in dados.columns

    resumo = pd.read_excel(saida, sheet_name="Resumo")
    assert resumo.loc[0, "faturamento_total"] == 600


def test_dados_invalidos(tmp_path):
    pasta = tmp_path / "entrada"
    pasta.mkdir()
    criar(pasta, "a.csv", 100)
    (pasta / "b.csv").write_text("produto,quantidade\nMouse,1\n", encoding="utf-8")

    saida = tmp_path / "resultado.xlsx"

    with pytest.raises(ValueError, match="Colunas ausentes"):
        consolidar(pasta, saida)

    assert not saida.exists()


def test_csv_e_excel(tmp_path):
    pasta = tmp_path / "entrada"
    pasta.mkdir()
    criar(pasta, "a.csv", 100)

    pd.DataFrame(
        {
            "produto": ["Mouse"],
            "quantidade": [3],
            "preco_unitario": [50],
        }
    ).to_excel(pasta / "b.xlsx", index=False)

    resultado = consolidar(pasta, tmp_path / "resultado.xlsx")

    assert resultado["arquivos_processados"] == 2
    assert resultado["faturamento"] == 350

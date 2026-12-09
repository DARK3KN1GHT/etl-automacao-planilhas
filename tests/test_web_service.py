"""Tests for the dashboard processing service."""

from io import BytesIO

import pandas as pd
import pytest

from etl_planilhas.web_service import processar_uploads


def exemplo(produtos, quantidades, precos):
    return (
        pd.DataFrame(
            {
                "produto": produtos,
                "quantidade": quantidades,
                "preco_unitario": precos,
            }
        )
        .to_csv(index=False)
        .encode("utf-8")
    )


def test_upload_valido():
    resultado = processar_uploads([("vendas.csv", exemplo(["Mouse"], [2], [50]))])

    assert resultado["limpeza"]["aceitos"] == 1
    assert resultado["limpeza"]["rejeitados"] == 0
    assert resultado["auditoria"]["problemas"] == 0

    tabela = pd.read_excel(
        BytesIO(resultado["excel_limpeza"]),
        sheet_name="Clean Data",
    )
    assert tabela.loc[0, "valor_total"] == 100


def test_quarentena():
    resultado = processar_uploads(
        [
            (
                "erros.csv",
                exemplo(["Mouse", ""], [2, -1], [50, 30]),
            )
        ]
    )

    assert resultado["limpeza"]["aceitos"] == 1
    assert resultado["limpeza"]["rejeitados"] == 1
    assert resultado["auditoria"]["problemas"] >= 1


def test_varios_arquivos():
    dados = exemplo(["Mouse"], [2], [50])

    resultado = processar_uploads([("janeiro.csv", dados), ("fevereiro.csv", dados)])

    assert resultado["limpeza"]["arquivos"] == 2
    assert resultado["limpeza"]["aceitos"] == 2


def test_rejeita_extensao():
    with pytest.raises(ValueError, match="Unsupported file"):
        processar_uploads([("arquivo.txt", b"texto")])


def test_rejeita_lista_vazia():
    with pytest.raises(ValueError, match="Select at least one"):
        processar_uploads([])


def test_rejeita_arquivo_vazio():
    with pytest.raises(ValueError, match="Empty file"):
        processar_uploads([("vazio.csv", b"")])


def test_rejeita_mais_de_vinte():
    arquivos = [("a.csv", b"abc")] * 21

    with pytest.raises(ValueError, match="Maximum 20"):
        processar_uploads(arquivos)


def test_preserva_conteudo_original():
    original = exemplo(["Notebook"], [1], [2500])

    processar_uploads([("vendas.csv", original)])

    assert b"Notebook" in original

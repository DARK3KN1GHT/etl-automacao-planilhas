"""Tests for production-style batch processing."""

import json
import sqlite3

import pandas as pd
import pytest

from etl_planilhas.batch import (
    consultar_historico,
    executar_lote,
    iniciar_banco,
    registrar_log,
)


def criar_csv(pasta, nome, quantidade=2):
    pd.DataFrame(
        {
            "produto": ["Mouse"],
            "quantidade": [quantidade],
            "preco_unitario": [50],
        }
    ).to_csv(pasta / nome, index=False)


def executar(tmp_path, entrada):
    return executar_lote(
        entrada,
        tmp_path / "reports",
        tmp_path / "history.sqlite3",
        tmp_path / "events.jsonl",
    )


def test_cria_banco_sqlite(tmp_path):
    banco = tmp_path / "database.sqlite3"
    iniciar_banco(banco)

    with sqlite3.connect(banco) as conexao:
        tabelas = conexao.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()

    nomes = {tabela[0] for tabela in tabelas}

    assert "executions" in nomes
    assert "file_results" in nomes


def test_processa_dois_arquivos(tmp_path):
    entrada = tmp_path / "input"
    entrada.mkdir()

    criar_csv(entrada, "janeiro.csv")
    criar_csv(entrada, "fevereiro.csv", 3)

    resultado = executar(tmp_path, entrada)

    assert resultado["status"] == "SUCCESS"
    assert resultado["files_total"] == 2
    assert resultado["succeeded"] == 2
    assert resultado["failed"] == 0
    assert resultado["accepted_rows"] == 2
    assert resultado["rejected_rows"] == 0

    relatorios = list((tmp_path / "reports").glob("*.xlsx"))
    assert len(relatorios) == 2


def test_falha_isolada_nao_interrompe_lote(tmp_path):
    entrada = tmp_path / "input"
    entrada.mkdir()

    criar_csv(entrada, "correto.csv")
    (entrada / "quebrado.xlsx").write_bytes(b"not an excel file")

    resultado = executar(tmp_path, entrada)

    assert resultado["status"] == "PARTIAL_FAILURE"
    assert resultado["succeeded"] == 1
    assert resultado["failed"] == 1

    with sqlite3.connect(tmp_path / "history.sqlite3") as conexao:
        estados = conexao.execute("SELECT status FROM file_results").fetchall()

    assert {linha[0] for linha in estados} == {
        "SUCCESS",
        "FAILED",
    }


def test_guarda_historico_de_execucoes(tmp_path):
    entrada = tmp_path / "input"
    entrada.mkdir()
    criar_csv(entrada, "vendas.csv")

    executar(tmp_path, entrada)
    executar(tmp_path, entrada)

    historico = consultar_historico(tmp_path / "history.sqlite3")

    assert len(historico) == 2
    assert all(item["status"] == "SUCCESS" for item in historico)
    assert len({item["execution_id"] for item in historico}) == 2


def test_logs_json_validos(tmp_path):
    entrada = tmp_path / "input"
    entrada.mkdir()
    criar_csv(entrada, "vendas.csv")

    executar(tmp_path, entrada)

    linhas = (tmp_path / "events.jsonl").read_text(encoding="utf-8").splitlines()

    eventos = [json.loads(linha) for linha in linhas]

    assert [evento["event"] for evento in eventos] == [
        "batch_started",
        "file_processed",
        "batch_finished",
    ]

    assert all("timestamp" in evento for evento in eventos)


def test_preserva_arquivo_original(tmp_path):
    entrada = tmp_path / "input"
    entrada.mkdir()
    criar_csv(entrada, "vendas.csv")

    origem = entrada / "vendas.csv"
    conteudo = origem.read_bytes()

    executar(tmp_path, entrada)

    assert origem.read_bytes() == conteudo


def test_rejeita_pasta_sem_planilhas(tmp_path):
    entrada = tmp_path / "input"
    entrada.mkdir()

    with pytest.raises(ValueError, match="Nenhuma planilha"):
        executar(tmp_path, entrada)


def test_registra_log_independente(tmp_path):
    caminho = tmp_path / "logs" / "events.jsonl"

    registrar_log(caminho, "test_event", status="OK")

    evento = json.loads(caminho.read_text(encoding="utf-8"))

    assert evento["event"] == "test_event"
    assert evento["status"] == "OK"

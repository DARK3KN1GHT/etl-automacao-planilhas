"""Tests for configuration, retries and concurrency protection."""

import json

import pandas as pd
import pytest

from etl_planilhas import batch
from etl_planilhas.orquestracao import (
    bloqueio_exclusivo,
    carregar_configuracao,
    executar_configuracao,
)


def criar_entrada(tmp_path):
    pasta = tmp_path / "entrada"
    pasta.mkdir()
    pd.DataFrame(
        {
            "produto": ["Mouse"],
            "quantidade": [2],
            "preco_unitario": [50],
        }
    ).to_csv(pasta / "vendas.csv", index=False)
    return pasta


def criar_config(tmp_path, entrada, **alteracoes):
    config = {
        "input_dir": str(entrada),
        "output_dir": str(tmp_path / "reports"),
        "database": str(tmp_path / "history.sqlite3"),
        "log_file": str(tmp_path / "events.jsonl"),
        "lock_file": str(tmp_path / "pipeline.lock"),
        "retries": 1,
        "retry_delay_seconds": 0,
    }
    config.update(alteracoes)
    caminho = tmp_path / "config.json"
    caminho.write_text(json.dumps(config), encoding="utf-8")
    return caminho


def test_carrega_configuracao(tmp_path):
    entrada = criar_entrada(tmp_path)
    caminho = criar_config(tmp_path, entrada)

    config = carregar_configuracao(caminho)

    assert config["retries"] == 1
    assert config["input_dir"] == str(entrada)


def test_rejeita_campo_obrigatorio(tmp_path):
    entrada = criar_entrada(tmp_path)
    caminho = criar_config(tmp_path, entrada, input_dir="")

    with pytest.raises(ValueError, match="input_dir"):
        carregar_configuracao(caminho)


def test_rejeita_tentativas_invalidas(tmp_path):
    entrada = criar_entrada(tmp_path)
    caminho = criar_config(tmp_path, entrada, retries=-1)

    with pytest.raises(ValueError, match="retries"):
        carregar_configuracao(caminho)


def test_dry_run_nao_processa(tmp_path):
    entrada = criar_entrada(tmp_path)
    caminho = criar_config(tmp_path, entrada)

    resultado = executar_configuracao(caminho, dry_run=True)

    assert resultado["mode"] == "DRY_RUN"
    assert resultado["files_total"] == 1
    assert not (tmp_path / "history.sqlite3").exists()
    assert not (tmp_path / "reports").exists()


def test_execucao_configurada(tmp_path):
    entrada = criar_entrada(tmp_path)
    caminho = criar_config(tmp_path, entrada)

    resultado = executar_configuracao(caminho)

    assert resultado["status"] == "SUCCESS"
    assert resultado["succeeded"] == 1
    assert (tmp_path / "history.sqlite3").is_file()
    assert not (tmp_path / "pipeline.lock").exists()


def test_bloqueio_impede_segunda_execucao(tmp_path):
    caminho = tmp_path / "pipeline.lock"

    with bloqueio_exclusivo(caminho):
        assert caminho.exists()

        with pytest.raises(RuntimeError, match="outra execucao"):
            with bloqueio_exclusivo(caminho):
                pass

    assert not caminho.exists()


def test_retenta_falha_temporaria(tmp_path, monkeypatch):
    entrada = criar_entrada(tmp_path)
    caminho = criar_config(tmp_path, entrada)
    original = batch.limpar_pasta
    chamadas = 0

    def instavel(pasta, destino):
        nonlocal chamadas
        chamadas += 1
        if chamadas == 1:
            raise OSError("Falha temporaria")
        return original(pasta, destino)

    monkeypatch.setattr(batch, "limpar_pasta", instavel)
    resultado = executar_configuracao(caminho)

    assert resultado["status"] == "SUCCESS"
    assert chamadas == 2

    logs = (tmp_path / "events.jsonl").read_text(encoding="utf-8")
    eventos = [json.loads(linha) for linha in logs.splitlines()]
    assert any(item["event"] == "file_retry" for item in eventos)


def test_esgota_tentativas(tmp_path, monkeypatch):
    entrada = criar_entrada(tmp_path)
    caminho = criar_config(tmp_path, entrada)
    chamadas = 0

    def sempre_falha(pasta, destino):
        nonlocal chamadas
        chamadas += 1
        raise OSError("Falha persistente")

    monkeypatch.setattr(batch, "limpar_pasta", sempre_falha)
    resultado = executar_configuracao(caminho)

    assert resultado["status"] == "FAILED"
    assert resultado["failed"] == 1
    assert chamadas == 2
    assert not (tmp_path / "pipeline.lock").exists()


def test_rejeita_diretorio_vazio(tmp_path):
    entrada = tmp_path / "entrada"
    entrada.mkdir()
    caminho = criar_config(tmp_path, entrada)

    with pytest.raises(ValueError, match="Nenhuma planilha"):
        executar_configuracao(caminho, dry_run=True)

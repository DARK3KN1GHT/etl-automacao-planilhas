"""Batch processing with retries, SQLite history and JSON logs."""

import json
import shutil
import sqlite3
import tempfile
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from etl_planilhas.consolidacao import listar_arquivos
from etl_planilhas.limpeza import limpar_pasta


def agora() -> str:
    return datetime.now(UTC).isoformat()


def registrar_log(
    caminho: str | Path,
    evento: str,
    **dados: object,
) -> None:
    arquivo = Path(caminho)
    arquivo.parent.mkdir(parents=True, exist_ok=True)

    mensagem = {"timestamp": agora(), "event": evento, **dados}

    with arquivo.open("a", encoding="utf-8") as destino:
        destino.write(json.dumps(mensagem, ensure_ascii=False) + "\n")


def iniciar_banco(caminho: str | Path) -> None:
    banco = Path(caminho)
    banco.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(banco) as conexao:
        conexao.execute(
            """
            CREATE TABLE IF NOT EXISTS executions (
                execution_id TEXT PRIMARY KEY,
                started_at TEXT NOT NULL,
                finished_at TEXT,
                status TEXT NOT NULL,
                files_total INTEGER NOT NULL,
                succeeded INTEGER NOT NULL DEFAULT 0,
                failed INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conexao.execute(
            """
            CREATE TABLE IF NOT EXISTS file_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                execution_id TEXT NOT NULL,
                source_file TEXT NOT NULL,
                status TEXT NOT NULL,
                accepted_rows INTEGER NOT NULL DEFAULT 0,
                rejected_rows INTEGER NOT NULL DEFAULT 0,
                report_path TEXT,
                error_message TEXT,
                FOREIGN KEY (execution_id)
                    REFERENCES executions(execution_id)
            )
            """
        )


def executar_lote(
    entrada: str | Path,
    saida: str | Path,
    banco: str | Path,
    logs: str | Path,
    retries: int = 0,
    retry_delay_seconds: float = 0,
) -> dict:
    """Process files independently and retry failures."""
    if isinstance(retries, bool) or not isinstance(retries, int) or retries < 0:
        raise ValueError("retries precisa ser inteiro >= 0.")

    if retry_delay_seconds < 0:
        raise ValueError("retry_delay_seconds deve ser >= 0.")

    arquivos = listar_arquivos(entrada)
    destino = Path(saida)
    destino.mkdir(parents=True, exist_ok=True)

    iniciar_banco(banco)
    identificador = uuid.uuid4().hex
    inicio = agora()

    with sqlite3.connect(banco) as conexao:
        conexao.execute(
            """
            INSERT INTO executions (
                execution_id, started_at, status, files_total
            ) VALUES (?, ?, ?, ?)
            """,
            (identificador, inicio, "RUNNING", len(arquivos)),
        )

    registrar_log(
        logs,
        "batch_started",
        execution_id=identificador,
        files_total=len(arquivos),
    )

    sucessos = 0
    falhas = 0
    aceitos = 0
    rejeitados = 0

    for arquivo in arquivos:
        relatorio = destino / (arquivo.name.replace(".", "_") + "_cleaned.xlsx")
        erro = None
        resultado = None
        tentativas_realizadas = 0

        for tentativa in range(1, retries + 2):
            tentativas_realizadas = tentativa
            try:
                with tempfile.TemporaryDirectory() as pasta:
                    temporaria = Path(pasta)
                    shutil.copy2(arquivo, temporaria / arquivo.name)
                    resultado = limpar_pasta(temporaria, relatorio)

                break

            except Exception as exc:
                erro = f"{type(exc).__name__}: {exc}"

                if tentativa <= retries:
                    registrar_log(
                        logs,
                        "file_retry",
                        execution_id=identificador,
                        source_file=arquivo.name,
                        attempt=tentativa,
                        error=erro,
                    )
                    if retry_delay_seconds:
                        time.sleep(retry_delay_seconds)

        if resultado is None:
            status = "FAILED"
            relatorio_salvo = None
            aceitos_arquivo = 0
            rejeitados_arquivo = 0
            falhas += 1
        else:
            status = "SUCCESS"
            erro = None
            relatorio_salvo = str(relatorio)
            aceitos_arquivo = resultado["aceitos"]
            rejeitados_arquivo = resultado["rejeitados"]
            sucessos += 1
            aceitos += aceitos_arquivo
            rejeitados += rejeitados_arquivo

        with sqlite3.connect(banco) as conexao:
            conexao.execute(
                """
                INSERT INTO file_results (
                    execution_id, source_file, status,
                    accepted_rows, rejected_rows,
                    report_path, error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    identificador,
                    arquivo.name,
                    status,
                    aceitos_arquivo,
                    rejeitados_arquivo,
                    relatorio_salvo,
                    erro,
                ),
            )

        registrar_log(
            logs,
            "file_processed",
            execution_id=identificador,
            source_file=arquivo.name,
            status=status,
            accepted_rows=aceitos_arquivo,
            rejected_rows=rejeitados_arquivo,
            attempts=tentativas_realizadas,
            error=erro,
        )

    situacao = (
        "SUCCESS" if falhas == 0 else "PARTIAL_FAILURE" if sucessos > 0 else "FAILED"
    )

    with sqlite3.connect(banco) as conexao:
        conexao.execute(
            """
            UPDATE executions
            SET finished_at = ?, status = ?,
                succeeded = ?, failed = ?
            WHERE execution_id = ?
            """,
            (agora(), situacao, sucessos, falhas, identificador),
        )

    registrar_log(
        logs,
        "batch_finished",
        execution_id=identificador,
        status=situacao,
        succeeded=sucessos,
        failed=falhas,
    )

    return {
        "execution_id": identificador,
        "status": situacao,
        "files_total": len(arquivos),
        "succeeded": sucessos,
        "failed": falhas,
        "accepted_rows": aceitos,
        "rejected_rows": rejeitados,
        "database": str(banco),
        "logs": str(logs),
        "output_dir": str(destino),
    }


def consultar_historico(
    banco: str | Path,
    limite: int = 10,
) -> list[dict]:
    arquivo = Path(banco)

    if not arquivo.is_file():
        return []

    with sqlite3.connect(arquivo) as conexao:
        conexao.row_factory = sqlite3.Row
        linhas = conexao.execute(
            """
            SELECT execution_id, started_at, status,
                   files_total, succeeded, failed
            FROM executions
            ORDER BY started_at DESC
            LIMIT ?
            """,
            (limite,),
        ).fetchall()

    return [dict(linha) for linha in linhas]

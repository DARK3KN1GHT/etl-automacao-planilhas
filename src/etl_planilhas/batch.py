"""Batch processing with SQLite history and JSON logs."""

import json
import shutil
import sqlite3
import tempfile
import uuid
from datetime import UTC, datetime
from pathlib import Path

from etl_planilhas.consolidacao import listar_arquivos
from etl_planilhas.limpeza import limpar_pasta


def agora() -> str:
    """Return current UTC timestamp."""
    return datetime.now(UTC).isoformat()


def registrar_log(
    caminho: str | Path,
    evento: str,
    **dados: object,
) -> None:
    """Append one structured JSON event."""
    arquivo = Path(caminho)
    arquivo.parent.mkdir(parents=True, exist_ok=True)

    mensagem = {
        "timestamp": agora(),
        "event": evento,
        **dados,
    }

    with arquivo.open("a", encoding="utf-8") as destino:
        destino.write(json.dumps(mensagem, ensure_ascii=False) + "\n")


def iniciar_banco(caminho: str | Path) -> None:
    """Create the SQLite execution history tables."""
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
) -> dict:
    """Process files independently and persist results."""
    arquivos = listar_arquivos(entrada)
    destino = Path(saida)
    destino.mkdir(parents=True, exist_ok=True)

    iniciar_banco(banco)

    identificador = uuid.uuid4().hex[:12]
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
        nome_saida = arquivo.name.replace(".", "_") + "_cleaned.xlsx"

        relatorio = destino / nome_saida

        try:
            with tempfile.TemporaryDirectory() as temporaria:
                pasta_temporaria = Path(temporaria)

                shutil.copy2(
                    arquivo,
                    pasta_temporaria / arquivo.name,
                )

                resultado = limpar_pasta(
                    pasta_temporaria,
                    relatorio,
                )

            status = "SUCCESS"
            erro = None
            aceitos_arquivo = resultado["aceitos"]
            rejeitados_arquivo = resultado["rejeitados"]

            sucessos += 1
            aceitos += aceitos_arquivo
            rejeitados += rejeitados_arquivo

        except Exception as exc:
            status = "FAILED"
            erro = f"{type(exc).__name__}: {exc}"
            aceitos_arquivo = 0
            rejeitados_arquivo = 0
            relatorio = None
            falhas += 1

        with sqlite3.connect(banco) as conexao:
            conexao.execute(
                """
                INSERT INTO file_results (
                    execution_id,
                    source_file,
                    status,
                    accepted_rows,
                    rejected_rows,
                    report_path,
                    error_message
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    identificador,
                    arquivo.name,
                    status,
                    aceitos_arquivo,
                    rejeitados_arquivo,
                    str(relatorio) if relatorio else None,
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
            error=erro,
        )

    situacao = (
        "SUCCESS" if falhas == 0 else "PARTIAL_FAILURE" if sucessos > 0 else "FAILED"
    )

    with sqlite3.connect(banco) as conexao:
        conexao.execute(
            """
            UPDATE executions
            SET finished_at = ?,
                status = ?,
                succeeded = ?,
                failed = ?
            WHERE execution_id = ?
            """,
            (
                agora(),
                situacao,
                sucessos,
                falhas,
                identificador,
            ),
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
    """Read the latest saved batch executions."""
    arquivo = Path(banco)

    if not arquivo.is_file():
        return []

    with sqlite3.connect(arquivo) as conexao:
        conexao.row_factory = sqlite3.Row

        linhas = conexao.execute(
            """
            SELECT
                execution_id,
                started_at,
                status,
                files_total,
                succeeded,
                failed
            FROM executions
            ORDER BY started_at DESC
            LIMIT ?
            """,
            (limite,),
        ).fetchall()

    return [dict(linha) for linha in linhas]

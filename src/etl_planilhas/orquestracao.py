"""Configuration-driven pipeline orchestration."""

import json
import os
from contextlib import contextmanager
from pathlib import Path

from etl_planilhas.batch import executar_lote
from etl_planilhas.consolidacao import listar_arquivos

CAMPOS = ("input_dir", "output_dir", "database", "log_file")


def carregar_configuracao(caminho: str | Path) -> dict:
    """Load and validate pipeline settings."""
    arquivo = Path(caminho)

    with arquivo.open(encoding="utf-8") as origem:
        config = json.load(origem)

    if not isinstance(config, dict):
        raise ValueError("A configuracao precisa ser um objeto JSON.")

    for campo in CAMPOS:
        valor = config.get(campo)
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"Campo obrigatorio invalido: {campo}")

    retries = config.get("retries", 1)
    delay = config.get("retry_delay_seconds", 0)

    if isinstance(retries, bool) or not isinstance(retries, int):
        raise ValueError("retries precisa ser inteiro.")

    if retries < 0 or retries > 10:
        raise ValueError("retries precisa estar entre 0 e 10.")

    if isinstance(delay, bool) or not isinstance(delay, (int, float)):
        raise ValueError("retry_delay_seconds precisa ser numerico.")

    if not 0 <= delay <= 60:
        raise ValueError("retry_delay_seconds deve estar entre 0 e 60.")

    config["retries"] = retries
    config["retry_delay_seconds"] = delay
    config.setdefault("lock_file", "data/runtime/pipeline.lock")

    if not isinstance(config["lock_file"], str) or not config["lock_file"]:
        raise ValueError("lock_file invalido.")

    return config


@contextmanager
def bloqueio_exclusivo(caminho: str | Path):
    """Prevent overlapping executions using an exclusive lock file."""
    arquivo = Path(caminho)
    arquivo.parent.mkdir(parents=True, exist_ok=True)

    try:
        descritor = os.open(
            arquivo,
            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
        )
    except FileExistsError as erro:
        raise RuntimeError("Ja existe outra execucao ou um lock pendente.") from erro

    try:
        with os.fdopen(descritor, "w", encoding="utf-8") as destino:
            destino.write(str(os.getpid()))

        yield
    finally:
        arquivo.unlink(missing_ok=True)


def executar_configuracao(
    caminho: str | Path,
    dry_run: bool = False,
) -> dict:
    """Preview or execute a configurable batch."""
    config = carregar_configuracao(caminho)
    arquivos = listar_arquivos(config["input_dir"])

    if dry_run:
        return {
            "mode": "DRY_RUN",
            "files_total": len(arquivos),
            "files": [arquivo.name for arquivo in arquivos],
            "retries": config["retries"],
            "output_dir": config["output_dir"],
        }

    with bloqueio_exclusivo(config["lock_file"]):
        return executar_lote(
            entrada=config["input_dir"],
            saida=config["output_dir"],
            banco=config["database"],
            logs=config["log_file"],
            retries=config["retries"],
            retry_delay_seconds=config["retry_delay_seconds"],
        )

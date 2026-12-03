"""Consolidacao automatica de planilhas."""

import os
import tempfile
from pathlib import Path

import pandas as pd

from etl_planilhas.pipeline import extrair, transformar


def listar_arquivos(pasta: str | Path) -> list[Path]:
    diretorio = Path(pasta)

    if not diretorio.is_dir():
        raise FileNotFoundError(f"Pasta inexistente: {diretorio}")

    arquivos = sorted(
        (
            arquivo
            for arquivo in diretorio.iterdir()
            if arquivo.is_file() and arquivo.suffix.lower() in {".csv", ".xlsx"}
        ),
        key=lambda arquivo: arquivo.name.lower(),
    )

    if not arquivos:
        raise ValueError("Nenhuma planilha encontrada.")

    return arquivos


def consolidar(pasta: str | Path, destino: str | Path) -> dict:
    saida = Path(destino)

    if saida.suffix.lower() != ".xlsx":
        raise ValueError("A saida deve ser XLSX.")

    arquivos = [
        arquivo
        for arquivo in listar_arquivos(pasta)
        if arquivo.resolve() != saida.resolve()
    ]

    if not arquivos:
        raise ValueError("Nenhuma planilha de entrada disponivel.")

    tabelas = []
    resumos = []

    for arquivo in arquivos:
        dados = transformar(extrair(arquivo))
        dados.insert(0, "arquivo_origem", arquivo.name)

        resumos.append(
            {
                "arquivo": arquivo.name,
                "registros": len(dados),
                "faturamento": float(dados["valor_total"].sum()),
            }
        )
        tabelas.append(dados)

    unidos = pd.concat(tabelas, ignore_index=True)
    total = float(unidos["valor_total"].sum())

    geral = pd.DataFrame(
        [
            {
                "arquivos": len(arquivos),
                "registros": len(unidos),
                "faturamento_total": total,
            }
        ]
    )

    saida.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        suffix=".xlsx",
        prefix=".etl-",
        dir=saida.parent,
        delete=False,
    ) as temp:
        temporario = Path(temp.name)

    try:
        with pd.ExcelWriter(temporario, engine="openpyxl") as writer:
            unidos.to_excel(writer, sheet_name="Dados", index=False)
            geral.to_excel(writer, sheet_name="Resumo", index=False)
            pd.DataFrame(resumos).to_excel(
                writer, sheet_name="Por arquivo", index=False
            )

        os.replace(temporario, saida)
    finally:
        temporario.unlink(missing_ok=True)

    return {
        "arquivo": str(saida),
        "arquivos_processados": len(arquivos),
        "registros": len(unidos),
        "faturamento": total,
    }

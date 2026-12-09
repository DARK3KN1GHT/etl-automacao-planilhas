"""Process browser-uploaded spreadsheets using the existing ETL."""

from pathlib import Path
from tempfile import TemporaryDirectory

from etl_planilhas.auditoria import auditar_pasta
from etl_planilhas.limpeza import limpar_pasta

MAX_FILES = 20
MAX_FILE_SIZE = 20 * 1024 * 1024


def processar_uploads(arquivos: list[tuple[str, bytes]]) -> dict:
    """Return Excel reports and metrics without changing uploaded files."""
    if not arquivos:
        raise ValueError("Select at least one spreadsheet.")

    if len(arquivos) > MAX_FILES:
        raise ValueError("Maximum 20 files per execution.")

    with TemporaryDirectory() as diretorio:
        raiz = Path(diretorio)
        entrada = raiz / "input"
        saida = raiz / "output"
        entrada.mkdir()
        saida.mkdir()

        for indice, (nome, conteudo) in enumerate(arquivos, 1):
            nome_seguro = Path(nome.replace("\\", "/").split("/")[-1]).name

            extensao = Path(nome_seguro).suffix.lower()

            if extensao not in {".csv", ".xlsx"}:
                raise ValueError(f"Unsupported file: {nome_seguro}")

            if not conteudo:
                raise ValueError(f"Empty file: {nome_seguro}")

            if len(conteudo) > MAX_FILE_SIZE:
                raise ValueError(f"File exceeds 20 MB: {nome_seguro}")

            nome_final = f"{indice:03d}_{nome_seguro}"
            (entrada / nome_final).write_bytes(conteudo)

        excel_limpeza = saida / "cleaned.xlsx"
        excel_auditoria = saida / "audit.xlsx"

        limpeza = limpar_pasta(entrada, excel_limpeza)
        auditoria = auditar_pasta(entrada, excel_auditoria)

        return {
            "limpeza": limpeza,
            "auditoria": auditoria,
            "excel_limpeza": excel_limpeza.read_bytes(),
            "excel_auditoria": excel_auditoria.read_bytes(),
        }

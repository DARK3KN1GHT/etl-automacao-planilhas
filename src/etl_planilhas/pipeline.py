"""Extracao, transformacao e exportacao de planilhas."""

from pathlib import Path

import pandas as pd

COLUNAS = {"produto", "quantidade", "preco_unitario"}


def extrair(caminho: str | Path) -> pd.DataFrame:
    arquivo = Path(caminho)

    if not arquivo.is_file():
        raise FileNotFoundError(f"Arquivo nao encontrado: {arquivo}")

    if arquivo.suffix.lower() == ".csv":
        return pd.read_csv(arquivo)

    if arquivo.suffix.lower() == ".xlsx":
        return pd.read_excel(arquivo)

    raise ValueError("Use CSV ou XLSX.")


def transformar(dados: pd.DataFrame) -> pd.DataFrame:
    faltantes = COLUNAS - set(dados.columns)

    if faltantes:
        raise ValueError("Colunas ausentes: " + ", ".join(sorted(faltantes)))

    resultado = dados.copy()

    if resultado.empty:
        raise ValueError("Planilha vazia.")

    if resultado["produto"].isna().any():
        raise ValueError("Produto sem nome.")

    if (resultado["produto"].astype(str).str.strip() == "").any():
        raise ValueError("Produto sem nome.")

    for coluna in ("quantidade", "preco_unitario"):
        resultado[coluna] = pd.to_numeric(resultado[coluna], errors="raise")

        if resultado[coluna].isna().any():
            raise ValueError(f"Valores ausentes em {coluna}.")

        if (resultado[coluna] < 0).any():
            raise ValueError(f"Valores negativos em {coluna}.")

    resultado["valor_total"] = resultado["quantidade"] * resultado["preco_unitario"]

    return resultado


def executar(origem: str | Path, destino: str | Path) -> dict:
    dados = transformar(extrair(origem))
    saida = Path(destino)

    if saida.suffix.lower() != ".xlsx":
        raise ValueError("Saida deve ser XLSX.")

    saida.parent.mkdir(parents=True, exist_ok=True)

    faturamento = float(dados["valor_total"].sum())

    resumo = pd.DataFrame([{"registros": len(dados), "faturamento_total": faturamento}])

    with pd.ExcelWriter(saida, engine="openpyxl") as writer:
        dados.to_excel(writer, sheet_name="Dados", index=False)
        resumo.to_excel(writer, sheet_name="Resumo", index=False)

    return {
        "arquivo": str(saida),
        "registros": len(dados),
        "faturamento": faturamento,
    }

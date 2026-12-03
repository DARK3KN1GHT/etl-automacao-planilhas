"""Auditoria de qualidade de planilhas CSV e Excel."""

from pathlib import Path

import pandas as pd

from etl_planilhas.consolidacao import listar_arquivos
from etl_planilhas.pipeline import COLUNAS, extrair


def auditar_pasta(pasta: str | Path, destino: str | Path) -> dict:
    """Analisa arquivos e cria um relatorio sem modificar os originais."""
    saida = Path(destino)

    if saida.suffix.lower() != ".xlsx":
        raise ValueError("O relatorio precisa ser XLSX.")

    arquivos = [
        arquivo
        for arquivo in listar_arquivos(pasta)
        if arquivo.resolve() != saida.resolve()
    ]

    if not arquivos:
        raise ValueError("Nenhuma planilha disponivel.")

    diagnosticos = []
    problemas = []
    total_registros = 0

    for arquivo in arquivos:
        dados = extrair(arquivo)
        total_registros += len(dados)
        inicio = len(problemas)

        faltantes = COLUNAS - set(dados.columns)

        if faltantes:
            problemas.append(
                {
                    "arquivo": arquivo.name,
                    "linha_excel": "-",
                    "problema": "Colunas ausentes: " + ", ".join(sorted(faltantes)),
                }
            )
        else:
            produtos = (
                dados["produto"]
                .fillna("")
                .astype(str)
                .str.strip()
                .str.replace(r"\s+", " ", regex=True)
            )

            quantidades = pd.to_numeric(dados["quantidade"], errors="coerce")
            precos = pd.to_numeric(dados["preco_unitario"], errors="coerce")

            chaves = pd.DataFrame(
                {
                    "produto": produtos.str.casefold(),
                    "quantidade": quantidades,
                    "preco": precos,
                }
            )

            duplicadas = chaves.duplicated(keep="first")

            for indice in range(len(dados)):
                erros = []

                if not produtos.iloc[indice]:
                    erros.append("Produto sem nome")

                quantidade = quantidades.iloc[indice]
                preco = precos.iloc[indice]

                if pd.isna(quantidade):
                    erros.append("Quantidade ausente ou invalida")
                elif quantidade < 0:
                    erros.append("Quantidade negativa")

                if pd.isna(preco):
                    erros.append("Preco ausente ou invalido")
                elif preco < 0:
                    erros.append("Preco negativo")

                if (
                    duplicadas.iloc[indice]
                    and produtos.iloc[indice]
                    and pd.notna(quantidade)
                    and pd.notna(preco)
                ):
                    erros.append("Possivel registro duplicado")

                for erro in erros:
                    problemas.append(
                        {
                            "arquivo": arquivo.name,
                            "linha_excel": indice + 2,
                            "problema": erro,
                        }
                    )

        quantidade_problemas = len(problemas) - inicio

        diagnosticos.append(
            {
                "arquivo": arquivo.name,
                "registros": len(dados),
                "problemas": quantidade_problemas,
                "situacao": ("REVISAR" if quantidade_problemas else "OK"),
            }
        )

    resumo = pd.DataFrame(
        [
            {
                "arquivos": len(arquivos),
                "registros": total_registros,
                "problemas": len(problemas),
                "situacao": "REVISAR" if problemas else "OK",
            }
        ]
    )

    detalhes = pd.DataFrame(
        problemas,
        columns=["arquivo", "linha_excel", "problema"],
    )

    saida.parent.mkdir(parents=True, exist_ok=True)

    with pd.ExcelWriter(saida, engine="openpyxl") as writer:
        resumo.to_excel(writer, sheet_name="Resumo", index=False)
        pd.DataFrame(diagnosticos).to_excel(
            writer, sheet_name="Por arquivo", index=False
        )
        detalhes.to_excel(writer, sheet_name="Problemas", index=False)

    return {
        "arquivo": str(saida),
        "arquivos": len(arquivos),
        "registros": total_registros,
        "problemas": len(problemas),
    }

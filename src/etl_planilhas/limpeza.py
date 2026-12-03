"""Limpeza, quarentena e rastreabilidade de dados."""

import math
import os
import tempfile
from pathlib import Path

import pandas as pd

from etl_planilhas.consolidacao import listar_arquivos
from etl_planilhas.pipeline import COLUNAS, extrair

COLUNAS_LIMPAS = [
    "arquivo_origem",
    "linha_origem",
    "produto",
    "quantidade",
    "preco_unitario",
    "valor_total",
]

COLUNAS_REJEITADAS = [
    "arquivo_origem",
    "linha_origem",
    "produto",
    "quantidade",
    "preco_unitario",
    "motivos",
]


def normalizar_nome(valor: object) -> str:
    """Remove espacos extras e padroniza o nome."""
    if pd.isna(valor):
        return ""

    return " ".join(str(valor).split()).title()


def converter_numero(valor: object) -> float | None:
    """Converte numeros ou devolve None quando invalidos."""
    numero = pd.to_numeric(valor, errors="coerce")

    if pd.isna(numero):
        return None

    numero = float(numero)

    if not math.isfinite(numero):
        return None

    return numero


def limpar_pasta(pasta: str | Path, destino: str | Path) -> dict:
    """Limpa planilhas e separa registros rejeitados."""
    saida = Path(destino)

    if saida.suffix.lower() != ".xlsx":
        raise ValueError("O relatorio deve ser XLSX.")

    diretorio = Path(pasta)

    if not diretorio.is_dir():
        raise FileNotFoundError(f"Pasta inexistente: {diretorio}")

    if saida.resolve() == diretorio.resolve():
        raise ValueError("Destino invalido.")

    arquivos = [
        arquivo
        for arquivo in listar_arquivos(diretorio)
        if arquivo.resolve() != saida.resolve()
    ]

    if not arquivos:
        raise ValueError("Nenhuma planilha para processar.")

    limpos = []
    rejeitados = []
    indicadores = []

    for arquivo in arquivos:
        dados = extrair(arquivo)
        faltantes = COLUNAS - set(dados.columns)
        chaves_vistas = set()

        aceitos_arquivo = 0
        rejeitados_arquivo = 0

        for indice, registro in dados.reset_index(drop=True).iterrows():
            nome = normalizar_nome(registro.get("produto"))
            quantidade = converter_numero(registro.get("quantidade"))
            preco = converter_numero(registro.get("preco_unitario"))

            motivos = []

            if faltantes:
                motivos.append("Colunas ausentes: " + ", ".join(sorted(faltantes)))

            if not nome:
                motivos.append("Produto sem nome")

            if quantidade is None:
                motivos.append("Quantidade invalida ou ausente")
            elif quantidade < 0:
                motivos.append("Quantidade negativa")

            if preco is None:
                motivos.append("Preco invalido ou ausente")
            elif preco < 0:
                motivos.append("Preco negativo")

            if not motivos:
                chave = (nome.casefold(), quantidade, preco)

                if chave in chaves_vistas:
                    motivos.append("Registro duplicado")
                else:
                    chaves_vistas.add(chave)

            if motivos:
                rejeitados.append(
                    {
                        "arquivo_origem": arquivo.name,
                        "linha_origem": indice + 2,
                        "produto": nome,
                        "quantidade": quantidade,
                        "preco_unitario": preco,
                        "motivos": "; ".join(motivos),
                    }
                )
                rejeitados_arquivo += 1
                continue

            limpos.append(
                {
                    "arquivo_origem": arquivo.name,
                    "linha_origem": indice + 2,
                    "produto": nome,
                    "quantidade": quantidade,
                    "preco_unitario": preco,
                    "valor_total": quantidade * preco,
                }
            )

            aceitos_arquivo += 1

        indicadores.append(
            {
                "arquivo": arquivo.name,
                "registros_originais": len(dados),
                "registros_aceitos": aceitos_arquivo,
                "registros_rejeitados": rejeitados_arquivo,
            }
        )

    tabela_limpa = pd.DataFrame(limpos, columns=COLUNAS_LIMPAS)
    tabela_rejeitada = pd.DataFrame(
        rejeitados,
        columns=COLUNAS_REJEITADAS,
    )

    total = float(tabela_limpa["valor_total"].sum())
    registros = len(tabela_limpa) + len(tabela_rejeitada)

    resumo = pd.DataFrame(
        [
            {
                "arquivos": len(arquivos),
                "registros_originais": registros,
                "registros_aceitos": len(tabela_limpa),
                "registros_rejeitados": len(tabela_rejeitada),
                "faturamento_valido": total,
            }
        ]
    )

    saida.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.NamedTemporaryFile(
        suffix=".xlsx",
        prefix=".limpeza-",
        dir=saida.parent,
        delete=False,
    ) as temporario:
        caminho_temporario = Path(temporario.name)

    try:
        with pd.ExcelWriter(
            caminho_temporario,
            engine="openpyxl",
        ) as writer:
            tabela_limpa.to_excel(
                writer,
                sheet_name="Clean Data",
                index=False,
            )

            tabela_rejeitada.to_excel(
                writer,
                sheet_name="Rejected Rows",
                index=False,
            )

            resumo.to_excel(
                writer,
                sheet_name="Summary",
                index=False,
            )

            pd.DataFrame(indicadores).to_excel(
                writer,
                sheet_name="By File",
                index=False,
            )

        os.replace(caminho_temporario, saida)

    finally:
        caminho_temporario.unlink(missing_ok=True)

    return {
        "arquivo": str(saida),
        "arquivos": len(arquivos),
        "registros": registros,
        "aceitos": len(tabela_limpa),
        "rejeitados": len(tabela_rejeitada),
        "faturamento": total,
    }

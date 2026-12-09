"""Interactive dashboard for the Spreadsheet ETL platform."""

from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from etl_planilhas.batch import consultar_historico
from etl_planilhas.web_service import processar_uploads

st.set_page_config(
    page_title="Spreadsheet ETL Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Spreadsheet ETL Dashboard")
st.caption("Project 3 | Version 0.7.0")

st.write(
    "Upload CSV or Excel files, inspect data quality, "
    "clean records and download reports."
)

st.subheader("1. Select spreadsheets")

usar_exemplos = st.checkbox(
    "Use sample spreadsheets",
    value=True,
)

arquivos = []

if usar_exemplos:
    pasta = Path("data/exemplos")

    if pasta.is_dir():
        arquivos = [
            (arquivo.name, arquivo.read_bytes())
            for arquivo in sorted(pasta.iterdir())
            if arquivo.is_file() and arquivo.suffix.lower() in {".csv", ".xlsx"}
        ]

    st.info(f"{len(arquivos)} sample files selected.")

else:
    uploads = st.file_uploader(
        "Upload your CSV or Excel files",
        type=["csv", "xlsx"],
        accept_multiple_files=True,
    )

    if uploads:
        arquivos = [(arquivo.name, arquivo.getvalue()) for arquivo in uploads]

st.subheader("2. Run processing")

if st.button(
    "Run Data Cleaning and Audit",
    type="primary",
    disabled=not arquivos,
):
    st.session_state.pop("etl_resultado", None)

    try:
        with st.spinner("Processing spreadsheets..."):
            resultado = processar_uploads(arquivos)
            st.session_state["etl_resultado"] = resultado

        st.success("Processing completed successfully!")

    except (ValueError, OSError, KeyError) as erro:
        st.error(f"Processing failed: {erro}")

resultado = st.session_state.get("etl_resultado")

if resultado:
    limpeza = resultado["limpeza"]
    auditoria = resultado["auditoria"]

    st.subheader("3. Processing results")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Files", limpeza["arquivos"])
    col2.metric("Accepted rows", limpeza["aceitos"])
    col3.metric("Rejected rows", limpeza["rejeitados"])
    col4.metric("Audit issues", auditoria["problemas"])

    aba1, aba2, aba3, aba4 = st.tabs(
        ["Clean Data", "Rejected Rows", "Audit Issues", "Summary"]
    )

    with aba1:
        dados = pd.read_excel(
            BytesIO(resultado["excel_limpeza"]),
            sheet_name="Clean Data",
        )
        st.dataframe(dados, width="stretch")

    with aba2:
        rejeitados = pd.read_excel(
            BytesIO(resultado["excel_limpeza"]),
            sheet_name="Rejected Rows",
        )
        st.dataframe(rejeitados, width="stretch")

    with aba3:
        problemas = pd.read_excel(
            BytesIO(resultado["excel_auditoria"]),
            sheet_name="Problemas",
        )
        st.dataframe(problemas, width="stretch")

    with aba4:
        resumo = pd.read_excel(
            BytesIO(resultado["excel_limpeza"]),
            sheet_name="Summary",
        )
        st.dataframe(resumo, width="stretch")

    st.subheader("4. Download reports")

    esquerda, direita = st.columns(2)

    with esquerda:
        st.download_button(
            "Download Cleaned Excel",
            data=resultado["excel_limpeza"],
            file_name="cleaned_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

    with direita:
        st.download_button(
            "Download Audit Excel",
            data=resultado["excel_auditoria"],
            file_name="audit_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

st.divider()

with st.expander("Previous CLI Batch Executions"):
    historico = consultar_historico("data/runtime/history.sqlite3")

    if historico:
        st.dataframe(pd.DataFrame(historico), width="stretch")
    else:
        st.info("No previous CLI batch executions found.")

st.caption(
    "Uploads are processed locally using temporary directories. "
    "Original files remain unchanged."
)

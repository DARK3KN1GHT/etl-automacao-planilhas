"""Professional interactive workspace for spreadsheet ETL."""

import hashlib
from html import escape
from io import BytesIO
from pathlib import Path

import pandas as pd
import streamlit as st

from etl_planilhas.annual_report import build_annual_report, default_year
from etl_planilhas.batch import consultar_historico
from etl_planilhas.dashboard_utils import carregar_resultados
from etl_planilhas.month_labels import (
    calendar_groups,
    display_name,
    month_index,
    month_sort_key,
)
from etl_planilhas.schedule_page import show_schedule_page
from etl_planilhas.ui_labels import translate_issue
from etl_planilhas.web_service import processar_uploads

st.set_page_config(
    page_title="SheetFlow | Spreadsheet Workspace",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS = """
<style>
.stApp {
    background: #090e19;
    color: #ebf0fa;
}

.block-container {
    max-width: 1520px;
    padding: 2rem 2.8rem 4rem;
}

section[data-testid="stSidebar"] {
    background: #101a2c;
    border-right: 1px solid #23334c;
}

h1, h2, h3 {
    letter-spacing: -.035em;
    font-weight: 700;
}

h1 {font-size: 2.15rem !important;}
h2 {font-size: 1.4rem !important;}
h3 {font-size: 1.1rem !important;}

div[data-testid="stVerticalBlockBorderWrapper"] {
    border-color: #263751;
}

div[data-testid="stDataFrame"] {
    border-radius: 12px;
    overflow: hidden;
}

div[data-testid="stTabs"] button {
    font-weight: 600;
}

div[data-testid="stFileUploader"] {
    border-radius: 14px;
}

.stButton button[kind="primary"] {
    background: #4d7cf0;
    border: 1px solid #6b94fa;
    border-radius: 9px;
    font-weight: 700;
    min-height: 48px;
}

.stDownloadButton button {
    border-radius: 9px;
    min-height: 44px;
    font-weight: 650;
}

.brand-mark {
    width: 38px;
    height: 38px;
    border-radius: 11px;
    background: linear-gradient(140deg, #5185ff, #3256aa);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-weight: 800;
    font-size: 17px;
    color: white;
}

.brand-title {
    font-size: 1.1rem;
    font-weight: 800;
    margin: 12px 0 4px;
    color: #f2f6ff;
}

.brand-caption {
    color: #91a3bf;
    font-size: .73rem;
    letter-spacing: .1em;
    margin-bottom: 24px;
}

.hero {
    border: 1px solid #2b4269;
    background: linear-gradient(115deg, #182d50, #101b2e 80%);
    border-radius: 18px;
    padding: 30px 34px;
    margin-bottom: 25px;
}

.eyebrow {
    font-size: .75rem;
    letter-spacing: .13em;
    text-transform: uppercase;
    color: #9cbaff;
    font-weight: 800;
}

.hero-title {
    font-size: clamp(1.6rem, 2.5vw, 2.5rem);
    color: white;
    font-weight: 790;
    letter-spacing: -.04em;
    margin: 12px 0 8px;
    line-height: 1.18;
}

.hero-description {
    font-size: .98rem;
    color: #b4c5df;
    line-height: 1.6;
    max-width: 680px;
}

.section-header {
    margin: 24px 0 14px;
}

.section-kicker {
    color: #83a8ff;
    letter-spacing: .12em;
    font-size: .72rem;
    font-weight: 800;
    text-transform: uppercase;
}

.section-title {
    color: #f1f5ff;
    font-size: 1.45rem;
    font-weight: 750;
    margin-top: 5px;
    letter-spacing: -.03em;
}

.section-description {
    color: #9dacC5;
    font-size: .92rem;
    margin-top: 4px;
    line-height: 1.55;
}

.kpi {
    border: 1px solid #273a55;
    border-radius: 14px;
    background: #141f32;
    padding: 20px 19px;
    min-height: 132px;
}

.kpi-label {
    font-size: .72rem;
    font-weight: 750;
    letter-spacing: .08em;
    text-transform: uppercase;
    color: #a0b0ca;
}

.kpi-value {
    font-size: clamp(1.45rem, 2vw, 2rem);
    line-height: 1.22;
    font-weight: 800;
    color: #f7f9ff;
    margin: 13px 0 7px;
    letter-spacing: -.035em;
}

.kpi-note {
    color: #8b9ebc;
    font-size: .79rem;
}

.kpi-value.blue {color: #9dc0ff;}
.kpi-value.green {color: #7ee0bc;}
.kpi-value.amber {color: #ffc78d;}

.panel {
    border: 1px solid #273a55;
    background: #111b2c;
    border-radius: 14px;
    padding: 22px;
    margin-bottom: 14px;
}

.panel-heading {
    color: #e9f0ff;
    font-size: 1rem;
    font-weight: 740;
    margin-bottom: 6px;
}

.panel-caption {
    color: #8fa1bd;
    font-size: .82rem;
    margin-bottom: 19px;
}

.bar-item {
    margin-bottom: 19px;
}

.bar-top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 8px;
}

.bar-label {
    color: #d6e1f3;
    font-size: .83rem;
    overflow-wrap: anywhere;
    line-height: 1.4;
}

.bar-number {
    color: #f4f7ff;
    font-weight: 750;
    font-size: .86rem;
    white-space: nowrap;
}

.bar-track {
    background: #23324a;
    border-radius: 6px;
    height: 10px;
    overflow: hidden;
}

.bar-fill {
    height: 100%;
    background: #5689f7;
    border-radius: 6px;
}

.bar-fill.amber {
    background: #e3a76f;
}

.empty-state {
    padding: 28px 18px;
    border: 1px dashed #304461;
    border-radius: 12px;
    color: #9baec9;
    text-align: center;
}

.footer {
    border-top: 1px solid #26364e;
    color: #8396b3;
    font-size: .8rem;
    padding-top: 18px;
    margin-top: 44px;
}

@media (max-width: 850px) {
    .block-container {padding: 1.2rem 1rem 3rem;}
    .hero {padding: 21px;}
    .kpi {min-height: 110px;}
}

.month-tile {
    border: 1px solid #273a55;
    border-radius: 12px;
    padding: 15px 17px;
    min-height: 102px;
    background: #121d30;
    margin-bottom: 4px;
}

.month-active {
    border-color: #3866a1;
    background: #172b48;
}

.month-empty {
    background: #101929;
    opacity: .80;
}

.month-label {
    font-size: 1.03rem;
    font-weight: 760;
    letter-spacing: -.02em;
    color: #eef4ff;
    margin-bottom: 9px;
}

.month-status {
    font-size: .78rem;
    color: #9db5d5;
}

.month-meta {
    font-size: .70rem;
    color: #7489a9;
    margin-top: 5px;
}

.sidebar-status {
    display: flex;
    align-items: center;
    gap: 9px;
    border: 1px solid #2b415d;
    border-radius: 10px;
    padding: 13px;
    background: #14243a;
    color: #bfd0e8;
    font-size: .81rem;
    margin-bottom: 16px;
}

.sidebar-status strong {
    color: #8ce2be;
    font-size: .74rem;
    margin-left: auto;
}

.status-dot {
    width: 8px;
    height: 8px;
    background: #66d3a9;
    border-radius: 50%;
    flex-shrink: 0;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label {
    padding: 9px 11px;
    border-radius: 9px;
    margin-bottom: 3px;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background: #1e3049;
}


.brand-mark {
    width: 42px;
    height: 42px;
    border-radius: 13px;
    background: linear-gradient(135deg, #6d9aff, #4168cc);
    box-shadow: 0 7px 18px rgba(65, 104, 204, .18);
    font-size: 19px;
}

.brand-title {
    font-size: 1.25rem;
    font-weight: 780;
    letter-spacing: -.035em;
    margin-top: 12px;
}

.brand-caption {
    letter-spacing: .015em;
    text-transform: none;
    font-size: .82rem;
    margin-bottom: 25px;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label {
    border: 1px solid transparent;
    padding: 10px 12px;
    margin-bottom: 4px;
    border-radius: 9px;
    transition: background-color .15s ease;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background: #20314a;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
    background: #203858;
    border-color: #355984;
}

.sidebar-status {
    background: transparent;
    border-color: #30445f;
    padding: 12px;
}

.hero-title {
    font-size: clamp(1.7rem, 2.5vw, 2.35rem);
}

.hero-description {
    max-width: 650px;
}

</style>
"""


def section(number, title, description):
    st.markdown(
        f"""
        <div class="section-header">
            <div class="section-kicker">{escape(number)}</div>
            <div class="section-title">{escape(title)}</div>
            <div class="section-description">{escape(description)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric(label, value, note, color=""):
    st.markdown(
        f"""
        <div class="kpi">
            <div class="kpi-label">{escape(label)}</div>
            <div class="kpi-value {color}">{escape(str(value))}</div>
            <div class="kpi-note">{escape(note)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def money(value):
    rate = st.session_state.get("brl_per_usd", 5.0)
    amount_usd = float(value) / float(rate)
    return f"${amount_usd:,.2f}"


def clean_filename(filename):
    return display_name(str(filename))


def bar_panel(title, caption, items, variant="blue"):
    if not items:
        conteudo = '<div class="empty-state">Sem dados para exibir.</div>'
    else:
        maior = max(float(valor) for _, valor in items) or 1.0
        linhas = []

        for nome, valor in items:
            largura = 100 * float(valor) / maior
            largura = min(max(largura, 0), 100)
            nome_html = escape(translate_issue(nome))
            numero = int(valor) if float(valor).is_integer() else valor

            linhas.append(
                f'<div class="bar-item">'
                f'<div class="bar-top">'
                f'<span class="bar-label">{nome_html}</span>'
                f'<span class="bar-number">{numero}</span>'
                f"</div>"
                f'<div class="bar-track">'
                f'<div class="bar-fill {variant}" '
                f'style="width:{largura:.1f}%"></div>'
                f"</div></div>"
            )

        conteudo = "".join(linhas)

    st.markdown(
        f"""
        <div class="panel">
            <div class="panel-heading">{escape(title)}</div>
            <div class="panel-caption">{escape(caption)}</div>
            {conteudo}
        </div>
        """,
        unsafe_allow_html=True,
    )


def signature(files):
    digest = hashlib.sha256()

    for name, content in files:
        digest.update(name.encode("utf-8"))
        digest.update(hashlib.sha256(content).digest())

    return digest.hexdigest()


def sample_files():
    folder = Path("data/exemplos")

    if not folder.exists():
        return []

    paths = [
        p
        for p in folder.iterdir()
        if p.is_file() and p.suffix.lower() in {".csv", ".xlsx"}
    ]

    paths.sort(key=lambda p: month_sort_key(p.name))

    return [(p.name, p.read_bytes()) for p in paths]


def rename_columns(df):
    return df.rename(
        columns={
            "arquivo_origem": "Source File",
            "linha_origem": "Source Row",
            "arquivo": "Arquivo",
            "linha_excel": "Row",
            "produto": "Product",
            "quantidade": "Quantity",
            "preco_unitario": "Unit Price (BRL)",
            "valor_total": "Total Value (BRL)",
            "motivos": "Rejection Reasons",
            "problema": "Detected Issue",
            "registros": "Records",
            "arquivos": "Files",
            "registros_originais": "Original Records",
            "registros_aceitos": "Accepted Records",
            "registros_rejeitados": "Rejected Records",
            "faturamento_valido": "Valid Revenue (BRL)",
        }
    )


def table(df):
    display = rename_columns(df.copy())

    usd_columns = {
        "Unit Price (BRL)": "Unit Price (USD)",
        "Total Value (BRL)": "Total Value (USD)",
        "Valid Revenue (BRL)": "Valid Revenue (USD)",
        "preco_unitario": "Unit Price (USD)",
        "valor_total": "Total Value (USD)",
        "faturamento_valido": "Valid Revenue (USD)",
    }

    rate = st.session_state.get("brl_per_usd", 5.0)

    for old_name, new_name in usd_columns.items():
        if old_name in display.columns:
            display[old_name] = (
                pd.to_numeric(display[old_name], errors="coerce") / rate
            ).round(2)

            display = display.rename(columns={old_name: new_name})

    if "Product" in display.columns:
        translations = {
            "teclado": "Keyboard",
            "cadeira": "Chair",
            "notebook": "Laptop",
            "mouse": "Mouse",
            "monitor": "Monitor",
        }

        display["Product"] = display["Product"].map(
            lambda value: (
                translations.get(value.strip().casefold(), value)
                if isinstance(value, str)
                else value
            )
        )

    issue_columns = (
        "Detected Issue",
        "Rejection Reasons",
        "Issue",
        "Motivos da rejeição",
        "Problema identificado",
    )

    for column in issue_columns:
        if column in display.columns:
            display[column] = display[column].map(
                lambda value: (
                    translate_issue(value) if isinstance(value, str) else value
                )
            )

    for column in ("Arquivo", "Source File"):
        if column in display.columns:
            display[column] = display[column].map(clean_filename)

    st.dataframe(
        display,
        width="stretch",
        hide_index=True,
        height=min(520, max(180, 45 + len(display) * 36)),
    )


def overview(result):
    cleaned = result["limpeza"]
    audited = result["auditoria"]
    accepted = int(cleaned["aceitos"])
    rejected = int(cleaned["rejeitados"])
    total = accepted + rejected
    quality = 100 * accepted / total if total else 0

    section(
        "OVERVIEW",
        "Processing Results",
        "Metrics calculated from the selected spreadsheets.",
    )

    a, b, c, d = st.columns(4)

    with a:
        metric("Files", cleaned["arquivos"], "Processed Sources", "blue")
    with b:
        metric("Valid Records", accepted, "Accepted During Cleaning", "green")
    with c:
        metric("Rejected Records", rejected, "Available for Review", "amber")
    with d:
        metric("Data quality", f"{quality:.1f}%", "Acceptance Rate", "blue")

    a, b = st.columns([1, 1])

    with a:
        metric(
            "Valid Revenue",
            money(cleaned["faturamento"]),
            "Accepted Records Only",
            "green",
        )

    with b:
        metric(
            "Detected Issues",
            audited["problemas"],
            "Audit Findings",
            "amber",
        )

    st.caption(
        "Financial values shown in USD using the exchange rate "
        "configured in the sidebar. Original spreadsheets "
        "and Excel exports remain in BRL."
    )

    return quality


def analytics(tables):
    section(
        "ANALYTICS",
        "Data Quality by Source",
        "Clear comparisons across source files.",
    )

    by_file = tables["by_file"]
    issues = tables["issues"]

    records = []

    for _, row in by_file.iterrows():
        records.append(
            (
                clean_filename(row["arquivo"]),
                int(row["registros_aceitos"]),
            )
        )

    problems = []

    if not issues.empty and "problema" in issues.columns:
        for name, count in issues["problema"].value_counts().items():
            problems.append((str(name), int(count)))

    left, right = st.columns(2, gap="medium")

    with left:
        bar_panel(
            "Accepted Records by File",
            "Accepted records for each data source",
            records,
        )

    with right:
        bar_panel(
            "Issue Categories",
            "Issues identified during auditing",
            problems,
            variant="amber",
        )


def explorer(tables):
    section(
        "DATA EXPLORER",
        "Data and Diagnostics",
        "Explore records, apply filters and investigate issues.",
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        ["Clean Data", "Rejected Records", "Issues", "Summary"]
    )

    with tab1:
        clean = tables["clean"]
        if not clean.empty:
            names = sorted(clean["arquivo_origem"].unique())
            chosen = st.selectbox(
                "Filter by File",
                ["All Files", *names],
                format_func=lambda name: (
                    clean_filename(name) if name != "All Files" else name
                ),
            )
            if chosen != "All Files":
                clean = clean[clean["arquivo_origem"] == chosen]
        table(clean)

    with tab2:
        st.caption("Rejected records are preserved with their reasons.")
        table(tables["rejected"])

    with tab3:
        table(tables["issues"])

    with tab4:
        st.markdown("**Overall Summary**")
        table(tables["summary"])
        st.markdown("**Breakdown by File**")
        table(tables["by_file"])


def downloads(result):
    section(
        "EXPORT",
        "Download annual report",
        "Monthly worksheets followed by the annual summary.",
    )

    rate = st.session_state.get("brl_per_usd", 5.0)
    year = st.session_state.get("reporting_year", default_year())

    try:
        data = build_annual_report(
            result["excel_limpeza"],
            result["excel_auditoria"],
            float(rate),
            int(year),
        )

    except (ValueError, KeyError, TypeError) as exc:
        st.error(f"Unable to generate report: {exc}")
        return

    st.download_button(
        "Download Annual Excel Report",
        data=data,
        file_name=f"SheetFlow_Annual_Report_{year}.xlsx",
        mime=("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
        type="primary",
        width="stretch",
        key="annual_report_download",
    )

    st.caption(
        "12 monthly sheets · Other Data · Data Quality · Exchange Rate · Annual Summary"
    )


def workspace():
    section(
        "STEP 01",
        "Annual Spreadsheet Overview",
        "All 12 months are displayed in chronological order.",
    )

    source = st.radio(
        "Data Source",
        ["Sample Data", "Upload Files"],
        horizontal=True,
        key="data_source",
    )

    if source == "Sample Data":
        files = sample_files()
    else:
        uploads = st.file_uploader(
            "Select CSV or Excel spreadsheets",
            type=["csv", "xlsx"],
            accept_multiple_files=True,
            help="Up to 20 files, 20 MB per file.",
        )
        files = [(item.name, item.getvalue()) for item in (uploads or [])]

    files.sort(key=lambda item: month_sort_key(item[0]))

    groups = calendar_groups(files)

    st.caption(
        f"{len(files)} files selected | "
        f"{sum(group['ready'] for group in groups)} months with data"
    )

    for start in range(0, 12, 4):
        columns = st.columns(4, gap="small")

        for column, group in zip(
            columns,
            groups[start : start + 4],
            strict=True,
        ):
            with column:
                label = escape(group["month"])
                count = group["count"]

                if group["ready"]:
                    status = "Data Available"
                    extra = "1 Spreadsheet" if count == 1 else f"{count} spreadsheets"
                    class_name = "month-active"
                else:
                    status = "Awaiting Data"
                    extra = "No Spreadsheet"
                    class_name = "month-empty"

                st.markdown(
                    f'<div class="month-tile {class_name}">'
                    f'<div class="month-label">{label}</div>'
                    f'<div class="month-status">{status}</div>'
                    f'<div class="month-meta">{extra}</div>'
                    f"</div>",
                    unsafe_allow_html=True,
                )

    unclassified = [(name, body) for name, body in files if month_index(name) is None]

    if unclassified:
        labels = ", ".join(display_name(name) for name, _ in unclassified)
        st.caption("Other files without an identified month: " + labels)

    if files:
        with st.expander("Preview Spreadsheet"):
            indexes = list(range(len(files)))

            selected = st.selectbox(
                "File to Preview",
                indexes,
                format_func=lambda i: display_name(files[i][0]),
                key="preview_file",
            )

            name, body = files[selected]

            try:
                if name.lower().endswith(".csv"):
                    preview = pd.read_csv(BytesIO(body), nrows=8)
                else:
                    preview = pd.read_excel(BytesIO(body), nrows=8)

                table(preview)

            except Exception as exc:
                st.warning(f"Preview unavailable: {exc}")

    section(
        "STEP 02",
        "Processing",
        "Clean and audit the selected spreadsheets.",
    )

    current_signature = signature(files) if files else None

    with st.popover("⚙ Display Options"):
        st.toggle(
            "Show Results",
            value=True,
            key="show_results",
        )
        st.caption(
            "Use o botão Restore Results para voltar "
            "a visualizar as informações ocultas."
        )

    if not st.session_state.get("show_results", True):
        st.info("Results are hidden but remain available.")

        st.button(
            "↩ Restore Results",
            key="restore_in_workspace",
            on_click=restore_results,
        )

    if st.button(
        "Process Spreadsheets",
        type="primary",
        width="stretch",
        disabled=not files,
    ):
        st.session_state.pop("etl_resultado", None)
        st.session_state.pop("etl_assinatura", None)

        try:
            with st.spinner("Processing files..."):
                result = processar_uploads(files)

            st.session_state["etl_resultado"] = result
            st.session_state["etl_assinatura"] = current_signature

            st.success("Processing completed successfully.")

        except Exception as exc:
            st.error(f"Processing failed: {exc}")

    result = st.session_state.get("etl_resultado")
    previous_signature = st.session_state.get("etl_assinatura")

    if result and previous_signature != current_signature:
        st.warning(
            "Source files have changed. Run the pipeline again to refresh the analysis."
        )

    elif result and st.session_state.get("show_results", True):
        tables = carregar_resultados(result)
        overview(result)
        analytics(tables)
        explorer(tables)
        downloads(result)


def quality_center():
    result = st.session_state.get("etl_resultado")

    section(
        "MONITORING",
        "Data Quality Center",
        "Detailed analysis of the latest dashboard execution.",
    )

    if not result:
        st.info("Run a pipeline in the Workspace first.")
        return

    tables = carregar_resultados(result)
    overview(result)
    analytics(tables)
    explorer(tables)


def history():
    section(
        "HISTORY",
        "Previous Executions",
        "Persistent history of CLI batch operations.",
    )

    rows = consultar_historico(
        "data/runtime/history.sqlite3",
        limite=30,
    )

    if not rows:
        st.info("No executions recorded in SQLite.")
        return

    df = pd.DataFrame(rows)
    a, b, c = st.columns(3)

    with a:
        metric("Executions", len(df), "Recorded Runs")
    with b:
        metric(
            "Successful Runs",
            int((df["status"] == "SUCCESS").sum()),
            "Status SUCCESS",
            "green",
        )
    with c:
        metric(
            "Runs with Failures",
            int((df["failed"] > 0).sum()),
            "Failed Executions",
            "amber",
        )

    df = df.rename(
        columns={
            "execution_id": "Execution ID",
            "started_at": "Started At (UTC)",
            "status": "Status",
            "files_total": "Files",
            "succeeded": "Succeeded",
            "failed": "Failed",
        }
    )
    st.dataframe(df, width="stretch", hide_index=True)
    st.caption(
        "SQLite stores CLI execution history. "
        "Dashboard uploads are processed temporarily."
    )


def about():
    section(
        "PLATFORM",
        "About SheetFlow",
        "Spreadsheet automation and analytics platform.",
    )

    st.markdown(
        """
        O projeto utiliza Python para importar, validar, limpar,
        consolidar e auditar dados CSV e Excel.

        **Tecnologias:** Python, Pandas, OpenPyXL, SQLite,
        Streamlit, Pytest, Ruff e GitHub Actions.

        **Funcionalidades:** auditoria, quarentena de registros,
        processamento em lote, logs, histórico e relatórios Excel.
        """
    )


def restore_results():
    st.session_state["show_results"] = True


def main():
    st.markdown(CSS, unsafe_allow_html=True)

    with st.sidebar:
        st.markdown(
            """
            <div class="brand-mark">S</div>
<div class="brand-title">SheetFlow</div>
<div class="brand-caption">Spreadsheet workspace</div>
            """,
            unsafe_allow_html=True,
        )

        st.caption("MENU")

        page = st.radio(
            "Menu",
            ["Home", "Automations", "Data quality", "History", "About"],
            label_visibility="collapsed",
            key="navigation",
        )

        st.divider()

        st.markdown(
            """
            <div class="sidebar-status">
                <span class="status-dot"></span>
                Workspace
                <strong>Ready</strong>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if "etl_resultado" in st.session_state:
            st.button(
                "↩ Restore Results",
                key="sidebar_restore",
                width="stretch",
                on_click=restore_results,
            )

        st.markdown("**Display currency**")

        st.number_input(
            "BRL per USD",
            min_value=0.01,
            max_value=100.0,
            value=5.0,
            step=0.05,
            format="%.2f",
            key="brl_per_usd",
            help="Illustrative exchange rate. Set the applicable rate.",
        )

        st.caption("USD display · Original data preserved")
        st.caption("Release 0.9.0")

    st.markdown(
        """
        <div class="hero">
            <div class="eyebrow">YOUR SPREADSHEET WORKSPACE</div>
            <div class="hero-title">
                Your spreadsheets, all in one place.
            </div>
            <div class="hero-description">
                Upload your spreadsheets, spot data issues and
                create reliable reports with less effort.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if page == "Home":
        workspace()
    elif page == "Automations":
        show_schedule_page()
    elif page == "Data quality":
        quality_center()
    elif page == "History":
        history()
    else:
        about()

    st.markdown(
        """
        <div class="footer">
            SheetFlow · Version 0.9.0 ·
            Local Processing · Original Files Preserved
        </div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()

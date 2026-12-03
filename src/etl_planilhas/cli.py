"""Command-line interface for spreadsheet automation."""

import argparse

from etl_planilhas.auditoria import auditar_pasta
from etl_planilhas.batch import consultar_historico, executar_lote
from etl_planilhas.consolidacao import consolidar
from etl_planilhas.limpeza import limpar_pasta
from etl_planilhas.pipeline import executar


def main() -> int:
    parser = argparse.ArgumentParser(description="Spreadsheet ETL Automation")

    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--input")
    grupo.add_argument("--input-dir")
    grupo.add_argument("--audit-dir")
    grupo.add_argument("--clean-dir")
    grupo.add_argument("--batch-dir")
    grupo.add_argument("--history", action="store_true")

    parser.add_argument("--output")
    parser.add_argument(
        "--db",
        default="data/runtime/history.sqlite3",
    )
    parser.add_argument(
        "--log",
        default="data/runtime/executions.jsonl",
    )

    args = parser.parse_args()

    if args.history:
        historico = consultar_historico(args.db)

        if not historico:
            print("Nenhuma execucao registrada.")

        for execucao in historico:
            print(
                execucao["execution_id"],
                execucao["status"],
                f"OK={execucao['succeeded']}",
                f"FAILED={execucao['failed']}",
            )

        return 0

    if not args.output:
        parser.error("--output e obrigatorio para processar arquivos")

    if args.batch_dir:
        resultado = executar_lote(
            args.batch_dir,
            args.output,
            args.db,
            args.log,
        )

        print("BATCH PROCESSING FINISHED")
        print(f"Execution ID: {resultado['execution_id']}")
        print(f"Status: {resultado['status']}")
        print(f"Files: {resultado['files_total']}")
        print(f"Successful: {resultado['succeeded']}")
        print(f"Failed: {resultado['failed']}")
        print(f"Accepted rows: {resultado['accepted_rows']}")
        print(f"Rejected rows: {resultado['rejected_rows']}")
        print(f"SQLite: {resultado['database']}")
        print(f"JSON logs: {resultado['logs']}")
        print(f"Reports: {resultado['output_dir']}")

        return 1 if resultado["failed"] else 0

    if args.clean_dir:
        resultado = limpar_pasta(args.clean_dir, args.output)
        print("CLEANING FINISHED")
        print(f"Accepted: {resultado['aceitos']}")
        print(f"Rejected: {resultado['rejeitados']}")

    elif args.audit_dir:
        resultado = auditar_pasta(args.audit_dir, args.output)
        print("AUDIT FINISHED")
        print(f"Issues: {resultado['problemas']}")

    elif args.input_dir:
        resultado = consolidar(args.input_dir, args.output)
        print("CONSOLIDATION FINISHED")
        print(f"Files: {resultado['arquivos_processados']}")

    else:
        resultado = executar(args.input, args.output)
        print("ETL FINISHED")
        print(f"Records: {resultado['registros']}")

    print(f"Report: {resultado['arquivo']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

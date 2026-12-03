"""Command-line interface for spreadsheet automation."""

import argparse

from etl_planilhas.auditoria import auditar_pasta
from etl_planilhas.batch import consultar_historico, executar_lote
from etl_planilhas.consolidacao import consolidar
from etl_planilhas.limpeza import limpar_pasta
from etl_planilhas.orquestracao import executar_configuracao
from etl_planilhas.pipeline import executar


def main() -> int:
    parser = argparse.ArgumentParser(description="Spreadsheet ETL Automation")

    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--input")
    grupo.add_argument("--input-dir")
    grupo.add_argument("--audit-dir")
    grupo.add_argument("--clean-dir")
    grupo.add_argument("--batch-dir")
    grupo.add_argument("--config")
    grupo.add_argument("--history", action="store_true")

    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--output")
    parser.add_argument("--db", default="data/runtime/history.sqlite3")
    parser.add_argument("--log", default="data/runtime/executions.jsonl")

    args = parser.parse_args()

    if args.dry_run and not args.config:
        parser.error("--dry-run requer --config")

    if args.history:
        historico = consultar_historico(args.db)
        if not historico:
            print("No executions recorded.")

        for item in historico:
            print(
                item["execution_id"],
                item["status"],
                f"OK={item['succeeded']}",
                f"FAILED={item['failed']}",
            )
        return 0

    if args.config:
        resultado = executar_configuracao(args.config, dry_run=args.dry_run)

        if args.dry_run:
            print("DRY RUN - NO FILES PROCESSED")
            print(f"Files: {resultado['files_total']}")
            for nome in resultado["files"]:
                print(f"  {nome}")
            return 0

        print("ORCHESTRATED BATCH FINISHED")
        print(f"Status: {resultado['status']}")
        print(f"Successful: {resultado['succeeded']}")
        print(f"Failed: {resultado['failed']}")
        print(f"Execution ID: {resultado['execution_id']}")
        return 1 if resultado["failed"] else 0

    if not args.output:
        parser.error("--output e obrigatorio")

    if args.batch_dir:
        resultado = executar_lote(args.batch_dir, args.output, args.db, args.log)
        print("BATCH PROCESSING FINISHED")
        print(f"Status: {resultado['status']}")
        print(f"Files: {resultado['files_total']}")
        print(f"Successful: {resultado['succeeded']}")
        print(f"Failed: {resultado['failed']}")
        print(f"Accepted rows: {resultado['accepted_rows']}")
        print(f"Rejected rows: {resultado['rejected_rows']}")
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

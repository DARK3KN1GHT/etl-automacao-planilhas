"""Interface de terminal para processamento de planilhas."""

import argparse

from etl_planilhas.auditoria import auditar_pasta
from etl_planilhas.consolidacao import consolidar
from etl_planilhas.limpeza import limpar_pasta
from etl_planilhas.pipeline import executar


def main() -> int:
    parser = argparse.ArgumentParser(description="ETL e Automacao de Planilhas")

    grupo = parser.add_mutually_exclusive_group(required=True)

    grupo.add_argument("--input", help="Processar um arquivo")
    grupo.add_argument("--input-dir", help="Consolidar uma pasta")
    grupo.add_argument("--audit-dir", help="Auditar uma pasta")
    grupo.add_argument("--clean-dir", help="Limpar uma pasta")

    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    if args.clean_dir:
        resultado = limpar_pasta(args.clean_dir, args.output)

        print("LIMPEZA EXECUTADA COM SUCESSO!")
        print(f"Arquivos: {resultado['arquivos']}")
        print(f"Registros originais: {resultado['registros']}")
        print(f"Aceitos: {resultado['aceitos']}")
        print(f"Rejeitados: {resultado['rejeitados']}")
        print(f"Faturamento valido: R$ {resultado['faturamento']:.2f}")

    elif args.audit_dir:
        resultado = auditar_pasta(args.audit_dir, args.output)

        print("AUDITORIA EXECUTADA COM SUCESSO!")
        print(f"Arquivos: {resultado['arquivos']}")
        print(f"Registros: {resultado['registros']}")
        print(f"Problemas: {resultado['problemas']}")

    elif args.input_dir:
        resultado = consolidar(args.input_dir, args.output)

        print("CONSOLIDACAO EXECUTADA COM SUCESSO!")
        print(f"Arquivos: {resultado['arquivos_processados']}")
        print(f"Registros: {resultado['registros']}")
        print(f"Faturamento: R$ {resultado['faturamento']:.2f}")

    else:
        resultado = executar(args.input, args.output)

        print("ETL EXECUTADO COM SUCESSO!")
        print(f"Registros: {resultado['registros']}")
        print(f"Faturamento: R$ {resultado['faturamento']:.2f}")

    print(f"Relatorio: {resultado['arquivo']}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

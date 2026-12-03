"""Interface de terminal para planilhas."""

import argparse

from etl_planilhas.consolidacao import consolidar
from etl_planilhas.pipeline import executar


def main() -> int:
    parser = argparse.ArgumentParser(description="ETL e Automacao de Planilhas")
    grupo = parser.add_mutually_exclusive_group(required=True)
    grupo.add_argument("--input")
    grupo.add_argument("--input-dir")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    if args.input_dir:
        resultado = consolidar(args.input_dir, args.output)
        print("CONSOLIDACAO EXECUTADA COM SUCESSO!")
        print(f"Arquivos: {resultado['arquivos_processados']}")
    else:
        resultado = executar(args.input, args.output)
        print("ETL EXECUTADO COM SUCESSO!")

    print(f"Registros: {resultado['registros']}")
    print(f"Faturamento: R$ {resultado['faturamento']:.2f}")
    print(f"Relatorio: {resultado['arquivo']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

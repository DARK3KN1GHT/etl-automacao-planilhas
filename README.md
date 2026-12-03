# Projeto 3 - ETL e Automacao de Planilhas

## Versao 0.2.0

Processa arquivos CSV e XLSX individualmente ou em conjunto.

### Arquivo unico

etl-planilhas --input data/input/vendas.csv --output data/output/relatorio.xlsx

### Multiplos arquivos

etl-planilhas --input-dir data/exemplos --output data/output/consolidado.xlsx

O Excel consolidado possui tres abas:
Dados, Resumo e Por arquivo.

## Testes

python -m pytest -q
python -m ruff check .

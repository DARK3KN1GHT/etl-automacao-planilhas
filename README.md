# Projeto 3 - ETL e Automacao de Planilhas

## Versao 0.3.0

Sistema Python para processar, consolidar e auditar planilhas.

### Processar arquivo unico

etl-planilhas --input data/input/vendas.csv --output data/output/relatorio.xlsx

### Consolidar varias planilhas

etl-planilhas --input-dir data/exemplos --output data/output/consolidado.xlsx

### Auditar qualidade dos dados

etl-planilhas --audit-dir data/exemplos --output data/output/auditoria.xlsx

A auditoria identifica:
- Produtos sem nome
- Quantidades negativas ou invalidas
- Precos negativos ou invalidos
- Possiveis registros duplicados
- Colunas obrigatorias ausentes

Relatorio com abas Resumo, Por arquivo e Problemas.
A auditoria nao altera as planilhas originais.

## Testes

python -m pytest -q
python -m ruff check .

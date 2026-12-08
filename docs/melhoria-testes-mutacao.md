# Testes de mutação — melhoria da suíte (Grupo G5)

## Linha de base (08/12/2026)

Mutmut 2.5.1: 366 mutantes processados, 246 mortos, 120 sobreviventes,
zero timeouts, suspeitos ou ignorados. Tempo do job: 12m30s.
Mutation Score = 246 / 366 × 100 = 67,21%.

| Módulo | Sobreviventes |
|---|---:|
| core/services.py | 89 |
| core/stock_lots.py | 31 |

Fonte: artefato evidencia-mutacao, arquivos mutation-results.txt e mutation-results.xml.

## Melhorias propostas

Testes de regressão de fronteiras (estoque mínimo, validade hoje e em 15 dias,
prioridades), contratos de retorno, cálculos e limites do dashboard, custos e
saldos por lote, FEFO, estoque insuficiente e falha de atualização concorrente.
Exemplos de mutantes alvo: 14, 15, 17, 53, 54, 75, 76, 106, 133, 170, 171,
218, 269, 275, 279, 300, 325, 331, 340, 348 e 356.

## Reexecução

Resultado da nova suíte: pendente de execução no GitHub Actions.
Não se afirma aumento de pontuação antes de uma nova medição.
Mutantes equivalentes ou redundantes devem ser investigados individualmente,
não excluídos para melhorar artificialmente a métrica.

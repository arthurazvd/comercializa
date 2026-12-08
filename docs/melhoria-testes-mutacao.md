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

## Resultados finais — 08/12/2026

| Execução válida | Total | Mortos | Sobreviventes | Score |
|---|---:|---:|---:|---:|
| Baseline | 366 | 246 | 120 | 67,21% |
| Primeira melhoria | 366 | 356 | 10 | 97,27% |
| Melhoria final | 366 | 361 | 5 | 98,63% |

O ganho é de 31,42 pontos percentuais e a redução de sobreviventes é de 95,83%.
Não houve timeout, suspeitos ou ignorados. O XML final confirma 366 casos, cinco falhas
`bad_survived` e zero erros. O código de saída 2 do Mutmut indica sobreviventes;
o gate interno de 95% é satisfeito (aprovação do workflow informada pela equipe).
Esse limiar é uma decisão técnica do projeto, não exigência confirmada da disciplina.
A métrica cobre somente os dois módulos selecionados, não o sistema inteiro.

### Análise dos sobreviventes finais

| ID | Módulo / linha | Mutação | Interpretação |
|---|---|---|---|
| 65 | services.py:61 | Sentinela 16 → 17 | Ambas fora da janela 0–15; candidato a equivalente |
| 118 | services.py:101 | max_digits 14 → 15 | Precisão SQL; investigar limites e outros bancos |
| 119 | services.py:102 | decimal_places 2 → 3 | Precisão SQL; investigar arredondamento e outros bancos |
| 207 | services.py:200 | Prioridade baixa 2 → 3 | Ordem relativa preservada; candidato a equivalente |
| 351 | stock_lots.py:74 | Ordenação de lote recebido 1 → 2 | Ordem relativa preservada; candidato a equivalente |

Não se excluíram os sobreviventes do denominador, nem se declarou equivalência formal.
A repetição acidental do workflow antigo (246 mortos) não constitui uma etapa de melhoria;
a branch desse artefato não foi confirmada.

### Evidências e rastreabilidade

- [Log final](evidencias-mutacao/final/mutation-run.log)
- [Resumo final](evidencias-mutacao/final/mutation-results.txt)
- [XML final](evidencias-mutacao/final/mutation-results.xml)
- [Código de saída](evidencias-mutacao/final/mutation-exit-code.txt)
- [Workflow de mutação](../.github/workflows/mutation.yml)
- [Histórico de execuções](https://github.com/arthurazvd/comercializa/actions/workflows/mutation.yml)
- [Issue #16](https://github.com/arthurazvd/comercializa/issues/16)
- Commits de melhoria informados: `28d8787` e `8bfb86e`. O ZIP final não contém SHA ou URL da execução; conferir no GitHub antes de atribuir a evidência a um commit específico.

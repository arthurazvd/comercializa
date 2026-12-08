# Segunda análise de mutação — Comercializa

Execução 1: 246/366 mortos (67,21%), 120 sobreviventes. Execução 2: 356/366 mortos (97,27%), 10 sobreviventes, zero timeouts, suspeitos ou ignorados. Ganho de 30,05 pontos percentuais (valores não arredondados); redução de 91,67% nos sobreviventes. O XML confirma 366 casos, 10 falhas de tipo bad_survived, zero erros.

| ID | Diagnóstico | Ação |
|---|---|---|
|65|Sentinela 16 → 17, ambas fora da janela 0–15|Candidato a equivalente|
|71|Estoque > 0 → >= 0|Teste defensivo com lote residual|
|109|Janela 15 → 16 dias|Teste do contrato de janela passado ao serviço|
|118/119|Precisão DecimalField da expressão SQL|Possível equivalência no ambiente testado; investigar outros bancos e limites monetários|
|144|Inclui saldo zero na seleção|Teste defensivo com lote residual|
|207|Prioridade baixa 2 → 3; ordem relativa intacta|Candidato a equivalente|
|292|Conjunção → disjunção para validade de saldo legado|Testes com saldo totalmente rastreado e saldo legado sem validade|
|346|break → continue após consumir o necessário|Teste de interrupção da iteração, contrato de eficiência|
|351|Ordenação de lote recebido 1 → 2, mesma ordem relativa|Candidato a equivalente|

Nenhum mutante foi excluído. Meta interna proposta de 95% (não é exigência confirmada da disciplina), aplicada ao total bruto, inclusive candidatos a equivalência. O gate exige execução completa, XML consistente, código de saída esperado e ausência de timeouts, suspeitos e ignorados. Resultados abaixo de 95% e erros reais continuam falhando. A execução final fornecida confirmou o efeito das melhorias. Cinco mutantes adicionais foram mortos.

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

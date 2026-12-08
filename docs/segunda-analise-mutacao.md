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

Nenhum mutante foi excluído. Meta interna proposta de 95% (não é exigência confirmada da disciplina), aplicada ao total bruto, inclusive candidatos a equivalência. O gate exige execução completa, XML consistente, código de saída esperado e ausência de timeouts, suspeitos e ignorados. Resultados abaixo de 95% e erros reais continuam falhando. Os novos testes não foram executados com Django neste ambiente; a terceira execução deve confirmar seu efeito.

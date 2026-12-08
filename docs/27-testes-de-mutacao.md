# Plano e execução de Testes de Mutação

## Objetivo

Avaliar a **capacidade dos testes de detectar defeitos**. Cobertura de linhas elevada não garante eficácia: o teste de mutação modifica propositalmente pequenas regras e observa se algum teste reprova.

## Escopo e ferramenta

- **Ferramenta:** `mutmut` 2.5.1 (Python, versão fixada para testes Django).
- **Escopo piloto:** `backend/core/services.py` (cálculos e dashboard/SAD) e `backend/core/stock_lots.py` (estoque por lote), configurados em `backend/pyproject.toml`.
- **Testes executados:** `backend/tests/` com `pytest`; o banco de teste deve ser isolado, usando `DEBUG=True` e SQLite local.
- **Não estão no escopo inicial:** frontend e outras partes do backend. Ampliar progressivamente após interpretar mutantes sobreviventes.

## Método

1. Garantir que todos os testes de referência passem.
2. Criar mutantes (alterações em operações, expressões e condições) com `mutmut`.
3. Executar os testes para cada mutante e classificar: **morto** (teste detectou), **sobrevivente** (teste não detectou), **timeout/inválido** (analisar separadamente).
4. Registrar os resultados e criar novos testes para mutantes sobreviventes que representem defeitos reais.
5. Repetir os testes normais e a mutação; anexar evidências e relacionar a issue/PR ao milestone **Testes de Mutação**.

**Indicador:** taxa de mutação = mutantes mortos ÷ (mortos + sobreviventes) × 100, excluindo mutantes tecnicamente inválidos após revisão. Não confundir com **cobertura de código mínima de 70%**. Os resultados medidos constam abaixo.

## Executar localmente (Linux / WSL)

> A versão 3.x apresentou no GitHub Actions **156 testes aprovados, mas zero testes associados aos mutantes** (problema de importação/instrumentação em projeto Django). A configuração atual fixa `mutmut==2.5.1`, que aplica a mutação no arquivo original durante a execução e o restaura. Execute em Linux/WSL ou no GitHub Actions, em branch de trabalho e sem mudanças locais não commitadas. A execução final fornecida confirmou a classificação dos 366 mutantes.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-mutation.txt
python -m pytest tests --no-cov -q
mutmut run
mutmut results
# opcional: investigação interativa
mutmut show all
# opcional: relatório XML para evidência
mutmut junitxml > mutation-results.xml
```

**GitHub Actions:** abra **Actions → Testes de mutação (sob demanda) → Run workflow** na branch de trabalho. O primeiro push em `feature/testes-mutacao` também dispara esse job; o botão manual fica disponível após o workflow ser incorporado à branch padrão. O job mantém resultado e eventuais artefatos; uma execução de mutação pode levar mais tempo que a suíte habitual. O `mutmut` não é acionado a cada push para não bloquear alterações comuns por seu custo computacional.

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

## Riscos e cuidados

- Nunca rodar contra a base Neon de produção. Garanta que `DATABASE_URL` não esteja definido na sessão usada nos testes.
- Falhas de `mutmut` por configuração devem ser corrigidas antes de tratar scores como evidência válida. A execução anterior com 156 testes aprovados NÃO produziu taxa de mutação válida.
- Mutantes equivalentes à lógica original precisam de análise e justificativa; resultados automáticos não são prova de qualidade isoladamente.

Ver também [Plano de Testes](07-plano-de-testes.md), [CI e GitFlow](29-ci-sonarqube-gitflow.md) e [Manual de Execução](28-manual-de-execucao.md).


## Histórico das melhorias (consolidado)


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


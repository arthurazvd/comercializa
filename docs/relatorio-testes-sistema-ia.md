# Relatório de testes de sistema e não funcionais — Comercializa (G5)

## Identificação e escopo
Atividades T4 e P5. Relatório consolidado em 08/12/2026. O cadastro de integrantes da disciplina deve ser confirmado pela equipe.

## Ferramentas e abordagem
Selenium automatiza navegadores por WebDriver; Cypress oferece execução e depuração integradas de testes web; Playwright oferece espera automática e contextos isolados. O projeto utiliza Playwright, adequado aos fluxos web com frontend e backend integrados. Não houve benchmark comparativo documentado.

## Sistema e resultados
O arquivo `frontend/tests/e2e/system-flows.spec.js` automatiza o fluxo cadastro de produto → entrada de lote → venda no PDV → atualização do SAD. O job de sistema passou na [execução CI/CD](https://github.com/arthurazvd/comercializa/actions/runs/48049689476). Contagens individuais e tempos por cenário não foram extraídos.

## Testes não funcionais
| Dimensão | Verificação |
|---|---|
| Usabilidade | Navegação por Tab, tema quando disponível |
| Responsividade | Ausência de overflow horizontal nas rotas selecionadas |
| Acessibilidade | axe-core, critérios WCAG 2.1 A/AA, violações sérias/críticas |
| Desempenho básico | Carregamento com networkidle abaixo de 3 segundos nas rotas testadas |
| Disponibilidade | `/health`, banco e revisão publicada |

Os testes de interface estão em `frontend/tests/e2e/usability-a11y.spec.js`. A aprovação do job E2E evidencia os critérios automatizados, não auditoria completa de Nielsen, ISO/IEC 25010 ou conformidade WCAG 2.2. Não há evidência de teste de carga, auditoria humana completa ou medições antes/depois de duas melhorias de interface.

## Instrumentação e IA
`frontend/tests/e2e/ai-instrumental.spec.js` verifica a instrumentação semântica da tela principal e PDV. A CI utiliza oráculo estrutural determinístico e telemetria DOM sem chave Gemini. Não há evidência fornecida de execução com agente externo, prompts ou resultados de auditoria por IA externa.

## Conclusão
A esteira aprovada demonstra execução automatizada dos cenários selecionados. A melhoria de testes de mutação, documentada separadamente, elevou a taxa de 67,21% a 98,63%, sem reduzir o conjunto de 366 mutantes.

## Referências e evidências
- [Relatório CI/CD](relatorio-ci-cd.md)
- [Relatório de mutação](27-testes-de-mutacao.md)
- https://playwright.dev/
- https://www.selenium.dev/
- https://www.cypress.io/
- https://www.w3.org/TR/WCAG22/
- https://www.nngroup.com/articles/ten-usability-heuristics/

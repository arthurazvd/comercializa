# Rastreabilidade dos testes — Comercializa

Relação entre [visão](01-visao-do-projeto.md), [requisitos](02-requisitos.md), [casos de uso](03-casos-de-uso.md), [PTG](15-plano-teste-geral.md) e [PTI](16-plano-teste-iteracoes-01-02.md). A visão prioriza apoio à decisão para pequenos comércios: reduzir ruptura, excesso e perda por validade.

| Caso de uso | Requisitos | Comportamento | Arquivos em backend/tests | Exemplos de testes |
|---|---|---|---|---|
| UC01 | RF01–04 | Cadastro e estoque inicial | test_models.py; test_api.py | teste_criar_produto_valido; teste_create_product_missing_required_field |
| UC02 | RF05–08; RN01; RNF03 | Venda, desconto, baixa e rejeição de saldo insuficiente | test_models.py; test_api.py; test_acceptance.py | teste_venda_reduz_estoque; teste_venda_rejeita_estoque_insuficiente |
| UC03 | RF09; RF15 | Dashboard, faturamento, ranking e alertas | test_sad.py; test_services_unit.py | teste_painel_revenue_calculation; teste_painel_top_products |
| UC04 | RF10–12; RN03; RN06 | Reposição, estoque crítico e baixa saída | test_sad.py; test_services_unit.py | teste_reposicao_considera_estoque_minimo; teste_recomendacao_low_velocity |
| UC05 | RF13–14; RN04–05 | Validade, promoção e justificativa | test_sad.py; test_acceptance.py | teste_recomendacao_expiration_alert; teste_recomendacoes_com_justificativa |
| UC10/11 (V1.2) | RF21–24 | Foto, substituição, exclusão e validação | test_product_images.py | test_upload_requires_valid_image_and_100kb_limit |
| UC13 (V1.2); UC15 (V1.3) | RN02; RNF08; RF-LOTE-CUSTO | Estorno, FEFO e custo histórico | test_sale_reversal.py; test_stock_lots.py; test_cost_lots_v130.py | test_lot_reversal_returns_quantities_to_original_lots; test_sale_books_historical_cost_and_preserves_sale_price |
| UC-FIN-01 a 04 | Extensão V1.4 | Lucro, despesas, investimento e exportação | test_financial_v140.py | test_opex_resultado_e_capex_nao_duplicam_cmvs; test_export_financeiro_gera_sete_abas_e_nao_executa_formulas |

## Sistema e qualidade

- UC01–UC05: `frontend/tests/e2e/system-flows.spec.js` verifica cadastro → entrada de lote → venda → atualização SAD. Não significa que todas as alternativas dos cinco casos foram exercitadas pelo navegador.
- RNF01/02 (base): navegação por teclado e responsividade; acessibilidade V1.2: axe-core; RNF04 (base): carregamento inferior a 3 s nas rotas selecionadas. Arquivo `frontend/tests/e2e/usability-a11y.spec.js`.
- RNF03: integridade do estoque por testes de integração; RNF06: justificativa das recomendações; RNF08: preservação de valores históricos.
- RNF07: testes de autenticação e acesso a fotos privadas (`test_deploy_auth.py`, `test_product_images.py`); não equivale a auditoria de segurança. RNF05: separação arquitetural, não comprovada por um único teste.
- Disponibilidade: `test_health_tarefa04.py` e smoke público.
- Mutação: `services.py` e `stock_lots.py`, 361/366 mortos (98,63%). [Resultado e evidências](27-testes-de-mutacao.md).

## Evidências e limites

- [CI/CD aprovada](https://github.com/arthurazvd/comercializa/actions/runs/48049689476); [relatório CI/CD](relatorio-ci-cd.md); [relatório de sistema](relatorio-testes-sistema-ia.md).
- O baseline de 73 testes e 72% de cobertura é histórico, conforme [estado inicial](13-estado-atual-testes.md); o gate atual exige 70%, não representa a cobertura efetivamente medida.
- Mapeamento seletivo elaborado a partir da documentação entregue e dos nomes de testes no pacote do projeto disponível. A aprovação é por job; não foram extraídos resultados individuais da última execução. Não há evidência de cobertura integral de todos os requisitos, teste de carga ou auditoria de acessibilidade completa. RF16/17 eram evoluções previstas na especificação original; não são declarados aprovados aqui. IDs UC13/14 foram reutilizados em versões diferentes; a versão foi explicitada quando necessário.

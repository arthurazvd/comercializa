# Relatório técnico — Implantação de DevOps, CI e CD

**UFRN / CERES — DCT2304 Teste de Software — 2026.2**  
**Grupo G5 — Comercializa**  
**Arthur José dos Santos Azevedo — @arthurazvd** (conforme cadastro público da disciplina; confirmar composição final com a equipe).
**T4 / P5 — atualização de 08/12/2026.**

## 1. Visão geral e arquitetura

O Comercializa é uma aplicação de gestão comercial com Vue/Vite, Django REST Framework, Gunicorn e PostgreSQL em produção. A proposta reaproveita o trabalho da Tarefa 04 e incorpora os testes de sistema já existentes. O GitHub Actions é responsável pela integração e implantação contínuas.

```mermaid
flowchart TD
  A[Push ou PR para main] --> B[Lint, testes Node e build Vue]
  A --> C[Pytest unitário e integração + cobertura]
  A --> D[Playwright headless]
  B --> E[SonarQube LABENS]
  C --> E
  D --> E
  E --> F[Docker Compose + PostgreSQL 18 + smoke local]
  F --> G{Quality Gate agregado}
  G -->|Falha| H[CD bloqueado]
  G -->|Sucesso e push main| I[Render: deploy do SHA aprovado]
  G -->|Sucesso em PR| J[Aguardar revisão e merge]
  I --> K[Smoke HTTPS: HTTP 200, banco e SHA]
  K -->|Falha| L[Pipeline reprovada; investigar]
```

- Setup: Node 22 e Python 3.12 com cache; npm ci, Ruff e lint JS/Vue.
- Unidade: execução explícita de test_services_unit.py, incluindo mocks; testes Node.
- Integração: suíte completa pytest com banco de teste SQLite, cobertura backend >=70% e XML. O smoke local usa PostgreSQL 18 real, complementando a diferença de infraestrutura.
- Sistema: Playwright headless, Chromium e WebKit, incluindo fluxos, usabilidade, acessibilidade e oráculo estrutural determinístico (sem chave Gemini neste gate).
- SonarQube: análise do backend com cobertura XML, espera obrigatória pela decisão do Quality Gate. Ausência de secrets causa falha, não aprovação.
- Docker: imagem multi-stage, usuário appuser não-root, porta 8000, migrações automáticas; Compose valida aplicação e banco.
- CD: somente push em main após todos os jobs aprovados. Render recebe o SHA explícito; o script aguarda Live e confere revisão. Smoke público exige HTTPS, 200, JSON de saúde e SHA correto. Uma falha pós-deploy sinaliza erro, mas não executa rollback automático.

## 2. Cultura DevOps e testes contínuos

A automação reduz divergências entre computadores e torna o feedback rastreável. Shift-left antecipa lint, testes de unidade, integração, E2E e análise estática. Shift-right valida o serviço real após publicação. A pirâmide de testes apresentada nas aulas orienta a concentração de verificações em unidades, seguida de integração e sistema. O smoke não substitui testes de aceitação nem garante ausência de defeitos: SELECT 1 confirma conectividade, não a integridade de todos os dados. O PostgreSQL no Compose reduz diferenças em relação à produção, enquanto a suíte de integração existente continua usando SQLite. O escopo de cobertura Sonar é o backend; não se afirma cobertura global do frontend.

## 3. Ambiente escolhido

Opção B: Render (serviço Docker) e Neon (PostgreSQL gerenciado), reaproveitando a infraestrutura prevista no projeto. Essa escolha dispensa acesso SSH ao DCT. O Render deve estar associado à main com Auto-Deploy Off, para não contornar o gate. A URL do banco deve exigir TLS. O serviço publicado é https://comercializa-api.onrender.com. A execução de 08/12/2026 confirmou a publicação e o smoke público. O Compose local usa PostgreSQL 18; o provedor e a versão exata do banco remoto devem ser confirmados no painel, assim como o plano contratado. O frontend anteriormente publicado no Cloudflare Pages permanece como endereço complementar.

## 4. Configuração

GitHub Settings > Secrets and variables > Actions: secrets SONAR_TOKEN, SONAR_HOST_URL (https://labens.dct.ufrn.br/sonarqube/), RENDER_API_KEY e RENDER_SERVICE_ID; variável APP_URL com URL HTTPS do serviço sem barra final. O projeto Sonar usa a chave comercializa; confirmar com o docente a edição e suporte à análise de branches/PR. Se indisponível, alinhar estratégia com LABENS sem desativar o gate. PRs de forks não recebem secrets; usar branch do repositório autorizado, nunca expor tokens a código não confiável.

Render Environment: DEBUG=False, SECRET_KEY aleatória, DATABASE_URL PostgreSQL Neon com TLS, INITIAL_ADMIN_USERNAME e INITIAL_ADMIN_PASSWORD (mínimo 12 caracteres), INITIAL_ADMIN_EMAIL opcional. RENDER_GIT_COMMIT é fornecido pelo Render. Não versionar credenciais. A conta inicial é criada apenas se ainda não houver superusuário.

Execução local (modo desenvolvimento, apenas loopback):

```bash
docker compose up -d --build
docker compose ps
python scripts/smoke.py http://127.0.0.1:8000 --attempts 30 --delay 2
docker compose logs app
docker compose down
```

A base local permanece em volume nomeado; `down -v` apaga dados e só deve ser usado em ambientes descartáveis. O Compose não é configuração pública de produção. O endpoint /health retorna 200 com {"status":"ok"} se a consulta ao banco funcionar; retorna 503 se ocorrer erro de banco. Os aliases /health/ e /api/health/ foram preservados.

## 5. Links de acesso

- Repositório: https://github.com/arthurazvd/comercializa
- Workflow: https://github.com/arthurazvd/comercializa/blob/main/.github/workflows/ci.yml
- Execução aprovada: https://github.com/arthurazvd/comercializa/actions/runs/48049689476
- Aplicação Docker publicada: https://comercializa-api.onrender.com
- Endpoint de saúde: https://comercializa-api.onrender.com/health
- Frontend complementar: https://comercializa.pages.dev/
- SonarQube LABENS: https://labens.dct.ufrn.br/sonarqube/dashboard?id=comercializa&codeScope=new
- Issue da disciplina: https://github.com/tacianosilva/bsi-tasks/issues/631
- Issue do projeto: https://github.com/arthurazvd/comercializa/issues/16
- Pull Request integrado: https://github.com/arthurazvd/comercializa/pull/17

## 6. Evidências e resultados

Execução #5, ID 48049689476, branch main, commit e2d490c, reexecutada em 08/12/2026. O GitHub registra status **Success** e artefato `smoke-production`. Os tempos abaixo correspondem aos jobs exibidos no gráfico, não devem ser somados como duração da execução.

| Job | Resultado | Duração exibida |
|---|---|---:|
| Frontend: testes e build | Sucesso | 9 s |
| Backend: testes e cobertura mínima de 70% | Sucesso | 28 s |
| Sistema: Playwright | Sucesso | 1 min 40 s |
| SonarQube: análise e gate obrigatório | Sucesso | 57 s |
| Docker: build e smoke local | Sucesso | 42 s |
| Quality Gate agregado | Sucesso | 4 s |
| CD: Render e smoke público | Sucesso | 1 min 22 s |

![Esteira aprovada](evidencias-ci-cd/pipeline-aprovada.webp)

Na execução inicial do CD, a variável APP_URL estava vazia: a publicação foi concluída, mas o smoke público não iniciou. Após correção da configuração e reexecução, todos os jobs ficaram verdes. O workflow exige HTTP 200, resposta de saúde válida e revisão correspondente ao commit publicado; o artefato smoke-production foi produzido. A URL e o painel Sonar foram fornecidos pela equipe; a leitura independente do corpo do endpoint e das métricas do painel não foi possível nesta revisão. A aprovação Sonar é comprovada pelo job obrigatório que aguarda o Quality Gate. O percentual exato de cobertura, contagens remotas de testes e conteúdo do artefato devem ser extraídos dos logs autenticados; não se atribuem números não observados. A execução local anterior de Node registrou 98 testes aprovados (evidencias-ci-cd/frontend-local.log).

O bloqueio de CD é implementado pelas dependências entre jobs e condição de push na main. Não se afirma que um experimento de falha deliberada foi realizado. O GitHub também exibiu um aviso não bloqueante de depreciação do runtime Node 20 em actions utilizadas pelo CD; recomenda-se atualizar as actions em mudança futura validada.

## 6.1. Consolidação dos testes funcionais e não funcionais

| Categoria | Implementação e critério | Resultado disponível |
|---|---|---|
| Unidade | pytest com mocks; testes Node | CI aprovada |
| Integração | pytest com SQLite; cobertura de core >= 70% | CI aprovada; valor exato não extraído |
| Sistema | Playwright: produto, entrada de lote, venda PDV e atualização SAD | Job E2E aprovado |
| Usabilidade | seis rotas, ausência de overflow horizontal, foco por teclado; tema se controle visível | Job E2E aprovado; não equivale a auditoria humana completa |
| Acessibilidade | axe-core, WCAG 2.1 A/AA, bloqueio de violações sérias/críticas; contraste em tema quando aplicável | Job E2E aprovado; não certifica WCAG 2.2 |
| Desempenho básico | carregamento com networkidle inferior a 3 s nas rotas testadas | Job E2E aprovado; sem ensaio de carga ou percentis |
| Instrumentação | telemetria DOM e oráculo estrutural determinístico sem chave Gemini na CI | Job E2E aprovado; não comprova chamada de IA externa |
| Disponibilidade | smoke local PostgreSQL e smoke público com revisão | CI/CD aprovado |
| Mutação | Mutmut 2.5.1, services.py e stock_lots.py, workflow separado | 361/366 mortos; 98,63%; gate interno de 95% satisfeito |

A mutação avalia a eficácia das asserções, não apenas cobertura de linhas. Consultar [plano de mutação](27-testes-de-mutacao.md) e [workflow](../.github/workflows/mutation.yml). A execução final válida registrou 361 mortos, cinco sobreviventes, zero timeouts, suspeitos ou ignorados; score de 98,63%. A versão 3.x anterior tinha problema de instrumentação. Para a apresentação, mostrar os relatórios de cobertura, Playwright, Sonar e mutação quando disponível. Os testes não funcionais existentes são verificações automatizadas limitadas ao ambiente e aos cenários selecionados; não demonstram capacidade sob carga, segurança integral ou conformidade total de acessibilidade.

## 7. Referências

- Enunciado: https://github.com/tacianosilva/bsi-tasks/blob/main/softwaretesting/20262/tarefas/P5.md
- SILVA, Taciano de Morais. Testes de Unidade, Testes de Integração, Testes de Sistema. DCT2304, UFRN (materiais de aula fornecidos).
- GitHub Actions: https://docs.github.com/actions
- Render: https://render.com/docs/deploys
- Docker: https://docs.docker.com/
- SonarQube: https://docs.sonarsource.com/

## 8. Resultado final de mutação

### Resultados finais — 08/12/2026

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

# Relatório técnico — Implantação de DevOps, CI e CD

**UFRN / CERES — DCT2304 Teste de Software — 2026.2**  
**Grupo G5 — Comercializa**  
**Arthur José dos Santos Azevedo — @arthurazvd** (conforme cadastro público da disciplina).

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

Opção B: Render (serviço Docker) e Neon (PostgreSQL gerenciado), reaproveitando a infraestrutura prevista no projeto. Essa escolha dispensa acesso SSH ao DCT. O Render deve estar associado à main com Auto-Deploy Off, para não contornar o gate. A URL do banco deve exigir TLS. O plano e disponibilidade precisam ser confirmados na conta; instâncias gratuitas podem adormecer. Não foi provisionado serviço nesta sessão. O Compose local usa PostgreSQL 18; a versão do Neon deve ser confirmada no painel.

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
- Actions: https://github.com/arthurazvd/comercializa/actions
- Workflow após merge: https://github.com/arthurazvd/comercializa/blob/main/.github/workflows/ci.yml (validar após publicação)
- Execução aprovada: PENDENTE — inserir URL /actions/runs/ID.
- Aplicação e /health: PENDENTE — inserir URL efetivamente publicada.
- SonarQube: https://labens.dct.ufrn.br/sonarqube/ — inserir link específico do projeto e confirmar gate aprovado.
- Issues e PR: PENDENTE — inserir links reais.

## 6. Evidências e resultados

Nesta preparação local, a suíte Node retornou 98 testes aprovados e nenhuma falha (docs/evidencias-ci-cd/frontend-local.log). A execução não prova aprovação da esteira remota. Backend, Playwright, Docker, Sonar e deploy precisam ser executados e confirmados no ambiente autorizado. Não há credenciais nem daemon Docker disponíveis nesta preparação.

Após execução, anexar neste diretório evidências reais: jobs verdes, relatório de cobertura, relatório Playwright, Quality Gate Sonar aprovado, Render Live com SHA, smoke público 200 com mesmo SHA. Para demonstrar bloqueio, adicionar teste Node propositalmente falso em branch de desenvolvimento, observar gate falho e CD não executado; remover teste e repetir. Não publicar a falha na main. Registrar que PRs nunca executam CD por regra, independentemente do resultado. A confirmação do bloqueio em main decorre da dependência explícita do gate; não introduzir defeitos na main para demonstrá-la.

## 7. Referências

- Enunciado: https://github.com/tacianosilva/bsi-tasks/blob/main/softwaretesting/20262/tarefas/P5.md
- SILVA, Taciano de Morais. Testes de Unidade, Testes de Integração, Testes de Sistema. DCT2304, UFRN (materiais de aula fornecidos).
- GitHub Actions: https://docs.github.com/actions
- Render: https://render.com/docs/deploys
- Docker: https://docs.docker.com/
- SonarQube: https://docs.sonarsource.com/

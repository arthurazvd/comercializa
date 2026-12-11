# Comercializa 1.7.1 — Histórico comercial e previsão

## Instalação local para análise

No PowerShell, a partir da pasta principal:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Remove-Item Env:DATABASE_URL -ErrorAction SilentlyContinue
Remove-Item Env:RENDER -ErrorAction SilentlyContinue
Remove-Item Env:RENDER_EXTERNAL_HOSTNAME -ErrorAction SilentlyContinue
$env:DEBUG='True'
.\.venv\Scripts\python.exe manage.py migrate --settings=config.analysis_settings
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000 --settings=config.analysis_settings
```

Em outro terminal na pasta principal:

```powershell
cd frontend
Remove-Item Env:VITE_API_URL -ErrorAction SilentlyContinue
npm ci
npm run dev
```

Acesse http://localhost:5173, abra **Movimentações**, role até o final e expanda **Importar XML**, selecione `demo/historico_comercial.xml`, clique em Validar e visualizar e confirme a gravação. Esta base contém dados sintéticos (01/10/2025–09/12/2026), não transações comprovadas. Ela é armazenada em `backend/comercializa_analise.sqlite3`, separada de qualquer base real e da versão anterior. Não é necessário reimportar ao reiniciar. Os SKUs são códigos internos, não EAN/GTIN certificados.

Alternativamente, no backend: `python manage.py importar_historico ../demo/historico_comercial.xml --settings=config.analysis_settings` (prévia); acrescente `--apply` para gravar.

## Importação de registros efetivos

A mesma tela funciona com o banco regular (`config.settings`), com migração 0012 aplicada. Em produção, somente usuário administrador (`is_staff`) pode importar. Antes de executar, faça backup e teste em uma cópia do banco. O XML deve conter registros efetivos conferidos pelo responsável, no formato `comercializa_history` versão 1 e `origin="recorded"`. **Não altere a origem do XML sintético para recorded.** A origem não é uma autenticação fiscal ou confirmação de pagamento. Não é NF-e nem importador de XML fiscal.

Estrutura: raiz `comercializa_history` com atributos `version`, `origin`, `batch_id` (identificador único), `start`, `end` (ISO YYYY-MM-DD); elementos `products/product` com `sku`, `name`, `category`, `purchase_price`, `sale_price`, `minimum_stock`, `introduced` e `expiration_date` opcional. `events/receipt` com `at` (ISO 8601 com fuso), `sku`, `quantity`, `unit_cost`; `events/sale` com `at`, `channel` (varejo/atacado), `discount` e filhos `item` com `sku`, `quantity`, `unit_price`; `events/expense` com `date`, `category`, `description`, `amount`. Valores decimais usam ponto; quantidades são inteiras. Categorias de despesa: aluguel, pessoal, tributos, frete, contas, marketing, manutencao, equipamentos, outros.

A importação registra lote e SHA-256 e usa transação atômica, revalida na confirmação, grava datas históricas, preços, custos por lote e despesas. Esta versão só importa produtos novos; SKUs ou nomes já existentes são recusados, sem mesclar ou substituir cadastros. A base sintética exige uma base isolada vazia. Duplicatas de um lote/arquivo são bloqueadas, mas arquivos diferentes com despesas duplicadas exigem conferência de origem. Não há conciliação de estoque real já existente nem integração fiscal. A prévia faz as mesmas operações em transação revertida; em arquivos grandes pode demorar, especialmente via banco remoto.

## Previsão

O painel mostra histórico mensal de unidades, mês atual parcial e previsão para o mês seguinte, com seleção por SKU e ranking de vendas do mesmo mês de anos anteriores. MM e SES são comparados em janelas cronológicas comuns por MAE e RMSE; a projeção é feita em dois passos, pois o treinamento exclui o mês parcial. Quando há pelo menos duas observações sazonais anteriores, uma média sazonal recebe peso de 50% na previsão (heurística, não validada separadamente). Um único ano anterior é mostrado como referência, não prova de sazonalidade. Copa e eleições não são repetidas automaticamente. Produtos com menos de seis unidades vendidas nos três últimos meses completos usam reserva zero no planejamento; no XML, SKUs com até 20 unidades no período total também recebem mínimo zero. Sugestões consideram estoque utilizável e margem antes de descontos, não lucro líquido garantido. Não geram pedido automaticamente.

`gerar_base_v160.py` é o gerador histórico anterior mantido para rastreabilidade; não execute para substituir o XML v1.7. `validar_xml.py` valida a base distribuída independentemente do Django.

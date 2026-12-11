<script setup>
import AppIcon from './AppIcon.vue'
import { APP_VERSION } from '../version'
defineProps({ page: { type: String, required: true }, demoMode: { type: Boolean, default: false } })
const emit = defineEmits(['navigate'])
const steps = [
  { title: 'Visão geral', text: 'Consulte os indicadores de receita, vendas, estoque crítico e os gráficos. Use os filtros de período para comparar o desempenho.', tab: 'dashboard' },
  { title: 'Produtos', text: 'Cadastre categorias e produtos, informe preço de venda, custo, estoque mínimo e validade quando aplicável. O código interno é opcional.', tab: 'products' },
  { title: 'Vendas', text: 'Selecione os produtos, informe as quantidades, confira o total e confirme a venda. O estoque é baixado automaticamente.', tab: 'sales' },
  { title: 'Estoque', text: 'Confira os saldos, os lotes, os custos, a validade e os itens que precisam de reposição.', tab: 'inventory' },
  { title: 'Movimentações', text: 'Registre recebimentos, perdas e ajustes com justificativa. Consulte o histórico de entradas e saídas.', tab: 'movements' },
  { title: 'Planejamento de compras', text: 'Na Visão geral, abra a previsão de demanda. Filtre por categoria ou produto, compare o histórico e a projeção e analise a quantidade sugerida e o custo de reposição.', tab: 'dashboard' },
]
</script>
<template>
  <section class="help-page" v-if="page === 'instructions'">
    <header class="page-header"><div><span class="eyebrow">GUIA DE UTILIZAÇÃO</span><h1>Instruções<span class="title-accent">.</span></h1><p>Aprenda a utilizar o Comercializa para acompanhar sua loja e planejar compras.</p></div></header>
    <div class="help-grid">
      <article v-for="(step, index) in steps" :key="step.title" class="panel help-step">
        <span class="eyebrow">ETAPA {{ String(index + 1).padStart(2, '0') }}</span><h2>{{ step.title }}</h2><p>{{ step.text }}</p>
        <button type="button" class="btn secondary" @click="emit('navigate', step.tab)">Abrir seção <AppIcon name="arrow" :size="16" /></button>
      </article>
    </div>
    <article class="panel help-method"><span class="eyebrow">SISTEMAS DE APOIO À DECISÃO</span><h2>Como interpretar a previsão</h2>
      <p>O sistema estima a demanda mensal por produto a partir de séries temporais e sugere reposições com base na demanda prevista e no estoque disponível.</p>
      <dl><dt>Histórico e previsão</dt><dd>As barras do gráfico distinguem meses completos, mês atual parcial e previsão do próximo mês. Os meses aparecem abreviados em português.</dd>
      <dt>Modelos estatísticos</dt><dd>Médias móveis simples e ponderadas, suavização exponencial, regressão linear, método de Holt e modelos sazonais quando existe histórico suficiente.</dd>
      <dt>Critérios de comparação</dt><dd>MAE (erro absoluto médio) menor indica menor erro em unidades; RMSE desempata e penaliza erros grandes. WAPE expressa o erro absoluto em relação ao volume observado, quando calculável.</dd>
      <dt>Sazonalidade</dt><dd>Com pelo menos 14 meses completos, modelos sazonais podem usar o mesmo mês do ano anterior. Os modelos são comparados nos mesmos períodos de validação. Um único ciclo anual não comprova sazonalidade; poucas observações reduzem a confiança.</dd>
      <dt>Decisão de compra</dt><dd>A recomendação cobre o restante do mês atual e o próximo mês. Confira quantidade, estoque e investimento estimado antes de comprar. O simulador permite avaliar cenários alternativos sem registrar pedidos.</dd></dl>
      <p class="help-text">As estimativas apoiam, mas não substituem, a avaliação do gestor. As previsões não garantem resultados nem executam compras automaticamente.</p>
    </article>
  </section>
  <section v-else class="help-page">
    <header class="page-header"><div><span class="eyebrow">APRESENTAÇÃO / CONTATO</span><h1>Sobre o Comercializa<span class="title-accent">.</span></h1><p>Gestão comercial e apoio à decisão para pequenos negócios.</p></div></header>
    <article class="panel help-method"><span class="eyebrow">O PROJETO</span><h2>Informação para decidir melhor</h2><p>O Comercializa integra vendas, estoque, custos e relatórios para auxiliar gestores de lojas de variedades no planejamento de compras. O objetivo é reduzir decisões baseadas apenas na intuição, identificar necessidades de reposição e avaliar o investimento necessário.</p><p>O módulo de previsão compara métodos estatísticos de séries temporais e oferece análise de cenários para apoiar a decisão humana.</p><button type="button" class="btn secondary" @click="emit('navigate', 'instructions')">Instruções de uso <AppIcon name="arrow" :size="16" /></button></article>
    <article class="panel help-method" id="origem-dos-dados"><span class="eyebrow">TRANSPARÊNCIA</span><h2>Origem dos dados</h2><p v-if="demoMode">A base de demonstração contém histórico comercial gerado sinteticamente para avaliação e testes do sistema. Esses registros não representam transações comerciais reais.</p><p v-else>O sistema utiliza os registros cadastrados ou importados na base conectada. A origem e a qualidade desses registros devem ser verificadas antes de utilizar as previsões em decisões reais.</p></article>
    <article class="panel help-method"><span class="eyebrow">DESENVOLVIMENTO E CONTATO</span><h2>Arthur Azevêdo</h2><p>Desenvolvedor do Comercializa. Projeto acadêmico voltado à aplicação de Sistemas de Apoio à Decisão na gestão comercial.</p><div class="help-links"><a href="https://github.com/arthurazvd" target="_blank" rel="noopener noreferrer">GitHub · @arthurazvd</a><a href="https://github.com/arthurazvd/comercializa" target="_blank" rel="noopener noreferrer">Repositório e contato via GitHub</a></div><small>Comercializa · Versão {{ APP_VERSION }}</small></article>
  </section>
</template>
<style scoped>
.help-page { display: grid; gap: 16px; }
.help-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 260px), 1fr)); gap: 16px; }
.help-step, .help-method { display: grid; gap: 10px; align-content: start; }
.help-step .btn, .help-method .btn { justify-self: start; }
.help-page h2, .help-page p { margin: 0; }
.help-page p, .help-page dd { line-height: 1.6; }
.help-page dl { display: grid; gap: 6px; margin: 0; }
.help-page dt { font-weight: 700; margin-top: 8px; }
.help-page dd { margin: 0; color: var(--muted); }
.help-links { display: flex; flex-wrap: wrap; gap: 12px 20px; }
.help-links a { color: var(--accent); text-decoration: underline; overflow-wrap: anywhere; }
</style>

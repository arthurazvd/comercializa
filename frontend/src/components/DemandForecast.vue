<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { api } from '../api'
import { filterForecastRows, forecastTotals, keepForecastSelection, formatForecastMonth, purchaseScenario } from '../forecastFilters.js'
const props = defineProps({
  revision: { type: Object, default: null },
  products: { type: Array, default: () => [] },
  categories: { type: Array, default: () => [] },
})
const data = ref(null), busy = ref(false), error = ref(false), expanded = ref(false)
const category = ref(''), search = ref(''), onlyBuy = ref(false)
const graphId = ref(null), detailId = ref(null)
let requestId = 0
const rows = computed(() => filterForecastRows(data.value?.products || [], props.products, {
  category: category.value, search: search.value, onlyBuy: onlyBuy.value,
}))
const totals = computed(() => forecastTotals(rows.value))
const visible = computed(() => expanded.value ? rows.value : rows.value.slice(0, 6))
const seasonal = computed(() => rows.value.filter(p => p.last_year_same_month > 0).sort((a,b) => b.last_year_same_month - a.last_year_same_month).slice(0,5))
const selected = computed(() => rows.value.find(p => p.id === detailId.value) || null)
const graphProduct = computed(() => rows.value.find(p => p.id === graphId.value) || rows.value[0])
watch(rows, list => {
  graphId.value = keepForecastSelection(list, graphId.value)
  if (!list.some(p => p.id === detailId.value)) detailId.value = null
}, { immediate: true })
function chooseProduct(id) {
  graphId.value = id
  detailId.value = id
}
function toggleDetails(id) {
  graphId.value = id
  detailId.value = detailId.value === id ? null : id
}
const graphRows = computed(()=>{const p=graphProduct.value;if(!p)return [];return [...p.series.map(x=>({...x,kind:'historical'})), {month:p.current_month,units:p.current_sold,kind:'partial'}, {month:data.value.target_month,units:p.forecast,kind:'forecast'}]})
const graphMax = computed(()=>Math.max(1,...graphRows.value.map(x=>x.units)))
const currency = value => Number(value || 0).toLocaleString('pt-BR', {style:'currency',currency:'BRL'})
const decimal = value => value == null ? '—' : Number(value).toLocaleString('pt-BR',{maximumFractionDigits:2})
const month = formatForecastMonth
const scenarioModel = ref('auto'), variation = ref(0), scenarioReserve = ref(0)
watch(() => graphProduct.value?.id, () => {
  scenarioModel.value = 'auto'; variation.value = 0; scenarioReserve.value = graphProduct.value?.minimum ?? 0
}, { immediate: true })
const scenario = computed(() => {
  const p = graphProduct.value
  if (!p) return null
  const model = p.candidates.find(c => c.method === scenarioModel.value)
  return purchaseScenario(model?.prediction ?? p.current_prediction, model?.next_prediction ?? p.forecast,
    p.current_sold, p.usable_stock, Math.max(0, Number(scenarioReserve.value) || 0), Number(variation.value) || 0,
    Number(p.unit_purchase_cost || 0))
})
async function load() {
  if (busy.value) return
  const id = ++requestId; busy.value = true; error.value = false
  try { const response = await api.get('forecast/'); if(id===requestId) data.value=response.data }
  catch { if(id===requestId) error.value=true }
  finally { if(id===requestId) busy.value=false }
}
onMounted(load)
onUnmounted(() => { ++requestId })
watch(() => props.revision, (value, old) => { if(value && old && value !== old) load() })
</script>
<template>
  <article class="panel forecast-panel">
    <div class="panel-heading"><div><span class="eyebrow">PREVISÃO DE DEMANDA</span><h2>Planejamento de compras</h2><p>Previsão de unidades vendidas por produto, comparando métodos de séries temporais.</p></div><button type="button" class="btn secondary" :disabled="busy" @click="load">{{ busy ? 'Calculando…' : 'Atualizar previsão' }}</button></div>
    <p v-if="error" role="status">Não foi possível atualizar a previsão. Tente novamente.</p>
    <p v-if="busy && !data" role="status">Calculando a partir do histórico de vendas…</p>
    <template v-if="data">
      <div class="forecast-filters">
        <label>Categoria<select v-model="category"><option value="">Todas as categorias</option><option v-for="c in categories" :key="c.id" :value="String(c.id)">{{ c.name }}</option><option value="uncategorized">Sem categoria</option></select></label>
        <label>Pesquisar produto<input v-model="search" type="search" placeholder="Nome do produto ou categoria" /></label>
        <label class="check-label"><input v-model="onlyBuy" type="checkbox" /> Apenas reposições</label>
      </div>
      <div class="forecast-summary"><div><small>Próximo mês</small><strong>{{ month(data.target_month) }}</strong></div><div><small>Produtos a repor</small><strong>{{ totals.recommendedCount }}</strong></div><div><small>Investimento estimado</small><strong>{{ currency(totals.purchaseCost) }}</strong></div><div><small>Último mês treinado</small><strong>{{ month(data.training_end) }}</strong></div></div>
      <p v-if="data.limited_history" class="forecast-note">{{ data.limited_history }} produto(s) do catálogo sem histórico suficiente para previsão.</p>
      <p class="forecast-note">Modelos de séries temporais comparados pelo MAE (erro absoluto médio) em meses completos, com RMSE como desempate. Quando há pelo menos 14 meses completos, os modelos sazonais usam o mesmo mês do ano anterior e todos são comparados nos mesmos meses de validação. Um único ciclo anual não comprova sazonalidade; poucos meses de validação reduzem a confiança. Compras cobrem o restante do mês atual e o próximo mês. Estimativas não garantem lucro nem executam pedidos.</p>
      <div class="forecast-visual-grid">
        <section class="forecast-visual"><div class="panel-heading"><div><h3>Vendas e previsão</h3><p>{{graphProduct?.name || 'Sem histórico'}}</p></div><select aria-label="Produto do gráfico" :value="graphProduct?.id" @change="chooseProduct(Number($event.target.value))" :disabled="!rows.length"><option v-for="p in rows" :key="p.id" :value="p.id">{{p.name}}</option></select></div>
        <div v-if="graphRows.length" class="forecast-series" role="img" :aria-label="graphRows.map(v=>month(v.month)+': '+decimal(v.units)+' '+v.kind).join(', ')"><div v-for="v in graphRows" :key="v.month" class="forecast-bar-col"><span>{{decimal(v.units)}}</span><div class="forecast-bar-track"><i :class="v.kind" :style="{height:`${v.units/graphMax*100}%`}"></i></div><small>{{month(v.month)}}</small></div></div>
        <div class="forecast-legend"><span><i class="historical"></i> Histórico completo</span><span><i class="partial"></i> Mês atual parcial</span><span><i class="forecast"></i> Previsão próximo mês</span></div>
        <p v-if="graphProduct">Projeção: <strong>{{decimal(graphProduct.forecast)}} un.</strong> · Mesmo mês do ano anterior: <strong>{{decimal(graphProduct.last_year_same_month)}}</strong> · Comprar: <strong>{{graphProduct.purchase}} un.</strong></p></section>
        <section class="forecast-visual"><h3>O que vendeu nesta época?</h3><p>Referência do mês alvo em anos anteriores.</p><div v-for="p in seasonal" :key="p.id" class="seasonal-row"><button class="forecast-detail" @click="chooseProduct(p.id)">{{p.name}}</button><strong>{{p.last_year_same_month}} un.</strong><small>{{p.purchase>0?`Comprar ${p.purchase} un.`:p.action}}</small><div class="seasonal-track"><i :style="{width:`${p.last_year_same_month/Math.max(1,seasonal[0]?.last_year_same_month||1)*100}%`}"></i></div></div><p v-if="!seasonal.length">Ainda não há observações anteriores para o mês alvo.</p></section>
      </div>

      <section v-if="graphProduct && scenario" class="forecast-visual">
        <h3>Simulação de decisão (What-if)</h3><p>{{ graphProduct.name }} · cenário hipotético, sem alteração de estoque ou compra automática.</p>
        <div class="forecast-filters"><label>Modelo<select v-model="scenarioModel"><option value="auto">Automático — {{ graphProduct.method }}</option><option v-for="c in graphProduct.candidates" :key="c.method" :value="c.method">{{ c.method }}</option></select></label>
        <label>Variação da demanda futura (%)<input v-model.number="variation" type="range" min="-50" max="100" step="5" />{{ variation }}%</label>
        <label>Estoque de segurança<input v-model.number="scenarioReserve" type="number" min="0" step="1" /></label></div>
        <div class="forecast-summary"><div><small>Demanda ajustada</small><strong>{{ decimal(scenario.adjusted) }} un.</strong></div><div><small>Compra no cenário</small><strong>{{ scenario.quantity }} un.</strong></div><div><small>Investimento no cenário</small><strong>{{ currency(scenario.cost) }}</strong></div></div>
        <p class="forecast-note">A simulação é aritmética e não substitui as restrições comerciais da recomendação automática (margem e giro recente).</p>
        <button type="button" class="btn secondary" @click="scenarioModel='auto'; variation=0; scenarioReserve=graphProduct.minimum">Restaurar cenário</button>
      </section>
      <p v-if="!visible.length" class="empty">Nenhum produto atende aos filtros selecionados.</p>
      <div class="forecast-table-wrap" v-else><table class="forecast-table"><thead><tr><th>Produto / método</th><th>Último mês</th><th>Previsão</th><th>Mesmo mês do ano anterior</th><th>Saldo</th><th>Comprar</th><th>Custo</th><th>MAE</th></tr></thead><tbody><tr v-for="p in visible" :key="p.id"><td><button type="button" class="forecast-detail" @click="toggleDetails(p.id)">{{ p.name }}</button><small>{{ p.method }}</small></td><td>{{ p.last_month }}</td><td>{{ decimal(p.forecast) }}</td><td>{{ decimal(p.last_year_same_month) }}</td><td>{{ p.usable_stock }}</td><td><strong>{{ p.purchase }}</strong></td><td>{{ currency(p.purchase_cost) }}</td><td>{{ decimal(p.mae) }}</td></tr></tbody></table></div>
      <button v-if="rows.length>6" type="button" class="btn secondary" @click="expanded=!expanded">{{ expanded ? 'Mostrar menos' : `Ver todos (${rows.length})` }}</button>
      <div v-if="selected" class="forecast-details"><div class="panel-heading"><div><h3>{{ selected.name }}</h3><p>{{ selected.action }} · {{ selected.months }} meses completos · {{ selected.folds }} previsões de validação</p></div><button class="btn secondary" @click="detailId=null">Fechar</button></div>
        
        <p>Estoque utilizável: {{ selected.usable_stock }} · reserva de planejamento: {{ selected.minimum }} · vendido no mês em andamento: {{ selected.current_sold }} · margem unitária estimada antes de descontos: {{ currency(selected.unit_margin_before_discounts) }}.</p>
        <div v-if="selected.candidates.length" class="forecast-table-wrap"><table class="forecast-table"><thead><tr><th>Modelo</th><th>Previsão próximo mês</th><th>MAE</th><th>RMSE</th><th>WAPE %</th></tr></thead><tbody><tr v-for="c in selected.candidates" :key="c.method"><td>{{ c.method }}{{ c.method===selected.method?' (selecionado)':'' }}</td><td>{{ decimal(c.next_prediction ?? c.prediction) }}</td><td>{{ decimal(c.mae) }}</td><td>{{ decimal(c.rmse) }}</td><td>{{ decimal(c.wape) }}</td></tr></tbody></table></div>
        <p v-else>Histórico curto: média simples, ainda sem validação comparável.</p><p v-if="selected.folds > 0 && selected.folds < 3" class="forecast-note">Atenção: comparação baseada em apenas {{ selected.folds }} meses; evidência limitada.</p>
      </div>
    </template>
  </article>
</template>
<style scoped>
.forecast-panel{margin: 1rem 0}.forecast-summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:.7rem;margin:1rem 0}.forecast-summary>div{border:1px solid var(--border,#b5c4c9);border-radius:10px;padding:.8rem;display:grid;gap:.35rem}.forecast-summary strong{font-size:1.25rem}.forecast-note{font-size:.85rem;line-height:1.5}.forecast-filters{display:flex;align-items:end;gap:1rem;flex-wrap:wrap;margin:1rem 0}.forecast-table-wrap{overflow-x:auto;max-width:100%;margin-bottom:.8rem}.forecast-table{width:100%;border-collapse:collapse;text-align:right;font-size:.85rem;white-space:nowrap}.forecast-table th,.forecast-table td{border-bottom:1px solid var(--border,#b5c4c9);padding:.7rem .5rem}.forecast-table th:first-child,.forecast-table td:first-child{text-align:left;white-space:normal;min-width:145px}.forecast-table td small{display:block;font-size:.75rem}.forecast-detail{font:inherit;font-weight:700;text-align:left;border:0;background:none;color:inherit;cursor:pointer;padding:0;text-decoration:underline;text-underline-offset:3px}.forecast-details{margin-top:1rem;border:1px solid var(--border,#b5c4c9);border-radius:10px;padding:1rem}.forecast-series{display:flex;gap:.4rem;overflow-x:auto;margin:1rem 0}.forecast-bar-col{min-width:35px;flex:1;display:grid;gap:.25rem;text-align:center;font-size:.75rem}.forecast-bar-track{height:75px;display:flex;align-items:end;justify-content:center;background:rgba(125,125,125,.08)}.forecast-bar-track i{display:block;background:#087f73;width:65%;border-radius:4px 4px 0 0}.forecast-bar-col small{font-size:.7rem}
.forecast-visual-grid{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:1rem;margin:1rem 0}.forecast-visual{border:1px solid var(--border,#b5c4c9);border-radius:10px;padding:1rem;min-width:0}.forecast-visual h3{margin:0 0 .35rem}.forecast-visual select{max-width:100%;min-width:0}.forecast-visual .panel-heading{flex-wrap:wrap}.forecast-visual .forecast-bar-track{height:150px}.forecast-bar-track i.partial,.forecast-legend i.partial{background:#c28a39}.forecast-bar-track i.forecast,.forecast-legend i.forecast{background:#5679be}.forecast-legend{display:flex;flex-wrap:wrap;gap:.8rem;font-size:.75rem}.forecast-legend span{display:flex;align-items:center;gap:.35rem}.forecast-legend i{display:inline-block;width:10px;height:10px;border-radius:2px;background:#087f73}.seasonal-row{display:grid;grid-template-columns:1fr auto;gap:.25rem;margin:.8rem 0;font-size:.8rem}.seasonal-row small,.seasonal-track{grid-column:1/-1}.seasonal-track{height:5px;background:rgba(125,125,125,.15);border-radius:3px;overflow:hidden}.seasonal-track i{display:block;height:100%;background:#087f73}@media(max-width:900px){.forecast-visual-grid{grid-template-columns:1fr}}
</style>

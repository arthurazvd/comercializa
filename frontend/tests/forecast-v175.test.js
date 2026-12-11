import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { filterForecastRows, forecastTotals, keepForecastSelection } from '../src/forecastFilters.js'
const products = [{id:1,category:7},{id:2,category:8},{id:3,category:null},{id:4,category:7}]
const forecasts = [
  {id:1,name:'Havaiana azul',sku:'H1',purchase:3,purchase_cost:60},
  {id:2,name:'Brinquedo',sku:'B2',purchase:1,purchase_cost:25},
  {id:3,name:'Avulso',purchase:0,purchase_cost:0},
  {id:4,name:'Havaiana verde',purchase:0,purchase_cost:0},
  {id:5,name:'Não carregado',purchase:2,purchase_cost:10},
]
test('categoria usa IDs do catálogo, inclusive categoria ausente e tipos distintos', () => {
  assert.deepEqual(filterForecastRows(forecasts,products,{category:'7'}).map(p=>p.id),[1,4])
  assert.deepEqual(filterForecastRows(forecasts,products,{category:8}).map(p=>p.id),[2])
  assert.deepEqual(filterForecastRows(forecasts,products,{category:'uncategorized'}).map(p=>p.id),[3])
  assert.equal(filterForecastRows(forecasts,products).length,5)
  assert.equal(filterForecastRows(forecasts,products,{category:'99'}).length,0)
})
test('categoria combina com busca, reposição e totais do recorte', () => {
  const rows=filterForecastRows(forecasts,products,{category:'7',search:' Havaiana azul ',onlyBuy:true})
  assert.deepEqual(rows.map(p=>p.id),[1])
  assert.deepEqual(forecastTotals(rows),{recommendedCount:1,purchaseCost:60})
  assert.deepEqual(forecastTotals([]),{recommendedCount:0,purchaseCost:0})
  assert.equal(filterForecastRows(forecasts,products,{category:'7',onlyBuy:true}).length,1)
})
test('atualização preserva a seleção pelo ID mesmo com nova ordem e novos objetos', () => {
  assert.equal(keepForecastSelection(forecasts,2),2)
  assert.equal(keepForecastSelection([...forecasts].reverse().map(p=>({...p})),2),2)
  assert.equal(keepForecastSelection(forecasts.filter(p=>p.id!==2),2),1)
  assert.equal(keepForecastSelection([],2),null)
})
test('previsão recebe categorias e atualiza gráfico, totais e seleção a partir do mesmo filtro', () => {
  const app=readFileSync(new URL('../src/App.vue',import.meta.url),'utf8')
  const vue=readFileSync(new URL('../src/components/DemandForecast.vue',import.meta.url),'utf8')
  assert.match(app, /<DemandForecast :revision="dashboard" :products="products" :categories="categories"/)
  assert.match(vue, /v-model="category"/)
  assert.match(vue, /v-for="p in rows"/)
  assert.match(vue, /forecastTotals\(rows.value\)/)
  assert.doesNotMatch(vue, /selected.value\s*=\s*null/)
  assert.match(app, /dashboard\?\.demo_mode[^\n]*Dados de demonstração/)
  assert.doesNotMatch(app, /<strong>Base de análise<\/strong>/)
})

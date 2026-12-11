import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { formatForecastMonth, purchaseScenario, filterForecastRows } from '../src/forecastFilters.js'
test('meses em português mantêm o ano e não dependem de fuso horário', () => {
  assert.deepEqual(Array.from({length:12},(_,i)=>formatForecastMonth(`2026-${String(i+1).padStart(2,'0')}`)), ['JAN/26','FEV/26','MAR/26','ABR/26','MAI/26','JUN/26','JUL/26','AGO/26','SET/26','OUT/26','NOV/26','DEZ/26'])
  assert.equal(formatForecastMonth('2025-12'),'DEZ/25')
  assert.equal(formatForecastMonth('2026-13'),'—')
  assert.equal(formatForecastMonth(null),'—')
})
test('SKU não aparece nos templates exceto cadastro e edição', () => {
  const app=readFileSync(new URL('../src/App.vue',import.meta.url),'utf8')
  const vue=readFileSync(new URL('../src/components/DemandForecast.vue',import.meta.url),'utf8')
  const template=app.slice(app.indexOf('<template>'))
  assert.match(template,/v-model="productForm.sku"/)
  assert.doesNotMatch(template.replace(/<label>SKU<input[^>]*><\/label>/g,''), /\bsku\b/i)
  assert.doesNotMatch(vue,/\bsku\b/i)
  assert.deepEqual(filterForecastRows([{id:1,name:'Havaiana',sku:'XYZ'}],[],{search:'XYZ'}),[])
  assert.match(vue,/\{\{month\(v.month\)\}\}/)
})
test('simulação de compra cobre mês atual, próximo mês e reserva', () => {
  assert.deepEqual(purchaseScenario(10,20,8,5,3,50,2), {adjusted:30,quantity:30,cost:60})
  assert.deepEqual(purchaseScenario(0,0,0,0,5,0,2), {adjusted:0,quantity:0,cost:0})
})

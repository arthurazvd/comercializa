import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { tabFromPath, pathForTab } from '../src/navigation.js'
const read = path => readFileSync(new URL(path, import.meta.url), 'utf8')
test('instruções e sobre possuem rotas e navegação', () => {
  assert.equal(tabFromPath('/instrucoes'), 'instructions')
  assert.equal(pathForTab('about'), '/sobre')
  assert.match(read('../src/App.vue'), /<HelpPages/)
  const help = read('../src/components/HelpPages.vue')
  assert.match(help, /github\.com\/arthurazvd/)
  assert.match(help, /sinteticamente/)
  assert.match(help, /Critérios de comparação/)
  assert.match(read('../src/components/DemandForecast.vue'), /Como funciona/)
})
